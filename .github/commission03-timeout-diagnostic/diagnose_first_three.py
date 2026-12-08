#!/usr/bin/env python3
"""One first-three-control diagnostic; never product qualification or a retry loop."""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime
import difflib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import types
import unittest

sys.dont_write_bytecode = True
SOURCE = None  # Set once from the explicit hosted --source argument.
PROPOSAL = Path(__file__).absolute().parent
BASE_HEAD = "e412a60b59ce3d1ebdece4c59c7fba9d8f0e4490"
BASE_TREE = "2a07d6563ce9b436860ddba9bd3684cafb95d439"
PARENT_HEAD = "d0255a3ec57d56edc94ed5b9194000f5320c356b"
PARENT_TREE = "a2d2b0e1f7ee75e5ad0d986e2533497a0091bde9"
PREVIOUS_HEAD = "7b06a06f501fd8eaddb7653f504e2c5a7e0e36e8"
PREVIOUS_TREE = "41b309872c407f4d79773fba0120f1132f659dc9"
EARLIER_HEAD = "c9ff2aad66a82373a84207ac811c4be64fb853ac"
EARLIER_TREE = "c9e1fe540ca18eb24b0fd61862e4c4c9ef0d52d0"
PUBLIC_LAUNCHER_SHA256 = "bd4e6a9c5f2eda56e970406de1cf8afadd54e1604fa486aeef749783d3084042"
OWNER_SHA256 = "04185eafee254da62cf4372b2d29420ec2dfa29374c5301ef6dd4c49031442fd"
READER_SHA256 = "733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c"
PINS_SHA256 = "7223ca655b4713715d427d1a8c394cda51b2ca549c587c72e37f2a862cca3c33"
VALIDATOR_SHA256 = "fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f"
ORIGINAL_RUN_SHA256 = "26c434a50f2cfd2c42c7a8b2b464efbf0bede308b063eb4ad8744f8db4e04c32"
EXPECTED_CASES = [
    ("selected-matching-direct", True),
    ("wrong-shadow-direct", False),
    ("selected-matching-actual-terminal", True),
]
FIXTURE_MODULE = "tests/closure-deferral-canonical-cases.py"
RUNTIME_PREFIX = "skills/implementaudit/"
SCOPE = ("Disposable first-three-control diagnostic with four explicitly modified copied source files. "
         "Not an unchanged-source qualification, an uninstrumented historical reproduction, an authentic native occurrence, "
         "an authority grant, or an acceptance/closure act.")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def put_json(path, value):
    raw = (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode("ascii")
    with path.open("xb") as handle:
        handle.write(raw)
    return {"path": str(path), "bytes": len(raw), "sha256": sha(raw)}


def identity(path, *, content=True):
    before = path.lstat()
    result = {"path": str(path), "device": before.st_dev, "inode": before.st_ino,
              "mode": stat.S_IMODE(before.st_mode), "nlink": before.st_nlink,
              "size": before.st_size, "mtime_ns": before.st_mtime_ns,
              "ctime_ns": before.st_ctime_ns}
    if stat.S_ISREG(before.st_mode):
        require(before.st_nlink == 1, "multiply linked file: " + str(path))
        result["type"] = "regular"
        if content:
            raw = path.read_bytes()
            after = path.lstat()
            require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                    == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                    "file changed during observation: " + str(path))
            result.update(bytes=len(raw), sha256=sha(raw))
    elif stat.S_ISDIR(before.st_mode):
        result["type"] = "directory"
    else:
        raise RuntimeError("aliased or special artifact: " + str(path))
    return result


def ordinary_ancestry(path):
    for node in reversed((path, *path.parents)):
        if not node.exists():
            continue
        st = node.lstat()
        require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode),
                "nonordinary directory ancestry: " + str(node))


def population(root):
    """Physical identities and content, never environment or Git configuration."""
    result = {"": identity(root, content=False)}
    for path in sorted(root.rglob("*")):
        result[path.relative_to(root).as_posix()] = identity(path)
    return result


def git(*arguments):
    result = subprocess.run(["git", "-C", str(SOURCE), *arguments],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    require(result.returncode == 0, "read-only source Git observation failed: " + arguments[0])
    return result.stdout


def source_cut(pins):
    head = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    expected = os.environ.get("GITHUB_SHA", "")
    require(re.fullmatch(r"[0-9a-f]{40}", expected) is not None and head == expected,
            "checkout HEAD is not the selected hosted diagnostic commit")
    require(git("rev-parse", BASE_HEAD + "^{tree}").decode().strip() == BASE_TREE,
            "received e412 baseline object is unavailable or differs")
    require(git("show", "-s", "--format=%P", head).decode().strip() == PARENT_HEAD,
            "diagnostic04 HEAD must have the received diagnostic03 commit as its sole parent")
    require(git("rev-parse", PARENT_HEAD + "^{tree}").decode().strip() == PARENT_TREE
            and git("show", "-s", "--format=%P", PARENT_HEAD).decode().strip() == PREVIOUS_HEAD
            and git("rev-parse", PREVIOUS_HEAD + "^{tree}").decode().strip() == PREVIOUS_TREE
            and git("show", "-s", "--format=%P", PREVIOUS_HEAD).decode().strip() == EARLIER_HEAD
            and git("rev-parse", EARLIER_HEAD + "^{tree}").decode().strip() == EARLIER_TREE
            and git("show", "-s", "--format=%P", EARLIER_HEAD).decode().strip() == BASE_HEAD,
            "received diagnostic03/diagnostic02/diagnostic01/base chain is unavailable or differs")
    relative_proposal = PROPOSAL.relative_to(SOURCE)
    require(relative_proposal.parts and str(relative_proposal) != ".",
            "diagnostic tooling must have its own repository directory")
    manifest = json.loads((PROPOSAL / "Proposal-Manifest.json").read_bytes())
    allowed_tooling = {(relative_proposal / row["path"]).as_posix() for row in manifest["files"]}
    allowed_tooling.add((relative_proposal / "Proposal-Manifest.json").as_posix())
    changes_raw = git("diff", "--name-status", "-z", "--no-renames", BASE_HEAD, head, "--")
    fields = changes_raw.split(b"\0")
    require(fields[-1] == b"" and len(fields[:-1]) % 2 == 0, "malformed diagnostic source diff")
    changes = []
    workflows = []
    actual_tooling = set()
    for offset in range(0, len(fields) - 1, 2):
        status, name = fields[offset].decode(), fields[offset + 1].decode()
        require(status == "A", "diagnostic commit changed an existing path: " + name)
        if name in allowed_tooling:
            actual_tooling.add(name)
        else:
            path = Path(name)
            require(path.parent.as_posix() == ".github/workflows" and path.suffix in {".yml", ".yaml"},
                    "diagnostic commit includes an out-of-scope path: " + name)
            workflows.append(name)
        changes.append({"status": status, "path": name})
    require(actual_tooling == allowed_tooling and len(workflows) == 1,
            "diagnostic diff must be exactly the frozen tooling plus one added workflow")
    status = git("status", "--porcelain=v1")
    require(status == b"", "source checkout is not clean; no diagnostic setup")
    selected = {}
    for row in pins["files"]:
        rel = row["path"]
        path = SOURCE / rel
        current = identity(path)
        raw = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(current["bytes"] == row["bytes"] and current["sha256"] == row["sha256"]
                and blob == row["git_blob_sha1"] and current["mode"] == row["materialized_mode"],
                "selected source differs from frozen pin: " + rel)
        selected[rel] = current
    return {"head": head, "tree": tree, "base_head": BASE_HEAD, "base_tree": BASE_TREE,
            "parent_head": PARENT_HEAD, "parent_tree": PARENT_TREE,
            "previous_head": PREVIOUS_HEAD, "previous_tree": PREVIOUS_TREE,
            "earlier_head": EARLIER_HEAD, "earlier_tree": EARLIER_TREE,
            "diagnostic_diff": changes, "status_porcelain": "", "selected_inputs": selected}


def diagnostic_target(node):
    if isinstance(node, ast.Name):
        return node.id.startswith("_diag_")
    if isinstance(node, (ast.Subscript, ast.Attribute)):
        return diagnostic_target(node.value)
    return False


class EraseObservers(ast.NodeTransformer):
    """Prove the instrumented run retains the original executable control flow."""
    def visit_Assign(self, node):
        if node.targets and all(diagnostic_target(x) for x in node.targets):
            # Baseline discards the after-kill communicate result. Capturing its
            # return must normalize back to the original call, not remove it.
            if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "_diag_drained"):
                return ast.Expr(value=node.value)
            return None
        return self.generic_visit(node)

    def visit_Expr(self, node):
        if (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                and node.value.func.id.startswith("_diag_")):
            return None
        return self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.name and node.name.startswith("_diag_"):
            node.name = None
        return self.generic_visit(node)


def equivalent_run(original, replacement):
    old = ast.parse(original)
    new = ast.parse(replacement)
    old_run = [node for node in old.body if isinstance(node, ast.FunctionDef) and node.name == "run"]
    new_run = [node for node in new.body if isinstance(node, ast.FunctionDef) and node.name == "run"]
    require(len(old_run) == len(new_run) == 1, "expected exactly one original and diagnostic run function")
    reduced = EraseObservers().visit(new_run[0])
    require(ast.dump(old_run[0], include_attributes=False) == ast.dump(reduced, include_attributes=False),
            "diagnostic run changes original non-observer control flow")
    return True



def equivalent_reader(original, replacement):
    """Original reader AST after removing only the named added observers."""
    old = ast.parse(original)
    new = ast.parse(replacement)
    kept = []
    decorated = []
    for node in new.body:
        if isinstance(node, ast.Import) and all(
                item.asname in {"_diag_reader_resource", "_diag_reader_time"} for item in node.names):
            continue
        if isinstance(node, ast.Assign) and all(
                isinstance(target, ast.Name) and target.id.startswith("_diag_reader_") for target in node.targets):
            continue
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_diag_reader_"):
            continue
        if isinstance(node, ast.FunctionDef) and node.name in {"call", "materialize_pair"}:
            require(len(node.decorator_list) == 1
                    and isinstance(node.decorator_list[0], ast.Name)
                    and node.decorator_list[0].id == "_diag_reader_boundary",
                    "reader boundary decorator differs")
            node.decorator_list = []
            decorated.append(node.name)
        kept.append(node)
    new.body = kept
    require(decorated == ["call", "materialize_pair"],
            "reader observation must wrap exactly call and materialize_pair")
    require(ast.dump(old, include_attributes=False) == ast.dump(new, include_attributes=False),
            "reader instrumentation changed original non-observer source")
    return True



def equivalent_owner(original, replacement):
    """Remove only the new installer definition/call; all original owner AST stays exact."""
    old, new = ast.parse(original), ast.parse(replacement)
    kept, removed = [], 0
    for node in new.body:
        installer = isinstance(node, ast.FunctionDef) and node.name == "_diag_owner_install"
        invocation = (isinstance(node, ast.If) and len(node.body)==1
            and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Call)
            and isinstance(node.body[0].value.func, ast.Name)
            and node.body[0].value.func.id=="_diag_owner_install")
        if installer or invocation:
            removed += 1
        else:
            kept.append(node)
    new.body = kept
    require(removed==2 and ast.dump(old, include_attributes=False)==ast.dump(new, include_attributes=False),
            "owner observer changed original non-observer source")
    return True


def instrument(case, output, pins):
    copied = case.repo / RUNTIME_PREFIX
    copied_before = population(copied)
    expected = {row["path"][len(RUNTIME_PREFIX):]: row for row in pins["files"]
                if row["path"].startswith(RUNTIME_PREFIX)}
    actual_files = {name: value for name, value in copied_before.items() if value["type"] == "regular"}
    require(set(actual_files) == set(expected), "copied source population differs before instrumentation")
    for name, value in actual_files.items():
        pin = expected[name]
        require(value["bytes"] == pin["bytes"] and value["sha256"] == pin["sha256"],
                "copied source bytes differ before instrumentation: " + name)
    path = case.scripts / "validate-run-root.sh"
    before = path.read_bytes()
    require(sha(before) == VALIDATOR_SHA256, "copied validator is not the exact baseline")
    original = (PROPOSAL / "run-original.txt").read_bytes()
    require(sha(original) == ORIGINAL_RUN_SHA256, "original run block differs from frozen proposal")
    old = original.decode("utf-8")
    text = before.decode("utf-8")
    require(text.count(old) == 1, "original run block is not uniquely present")
    template = (PROPOSAL / "run-diagnostic-template.txt").read_text()
    require(template.count("@@TRACE_ROOT@@") == 1, "trace path marker is not unique")
    replacement = template.replace("@@TRACE_ROOT@@", repr(str(output / "trace")))
    equivalent_run(old, replacement)
    after = text.replace(old, replacement, 1).encode("utf-8")
    reader_path = case.scripts / "read-canonical-pair.py"
    reader_before = reader_path.read_bytes()
    require(sha(reader_before) == READER_SHA256, "copied reader is not the exact baseline")
    reader_text = reader_before.decode("utf-8")
    reader_template = (PROPOSAL / "reader-boundary-template.txt").read_text()
    require(reader_template.count("@@TRACE_ROOT@@") == 1, "reader trace marker is not unique")
    reader_block = reader_template.replace("@@TRACE_ROOT@@", repr(str(output / "trace")))
    call_signature = "def call(cwd, argv):\n"
    pair_signature = "def materialize_pair(run_arg, output_arg, *, native_guards=False, verify_current=False):\n"
    require(reader_text.count(call_signature) == reader_text.count(pair_signature) == 1,
            "original reader boundaries are not uniquely present")
    reader_after_text = reader_text.replace(call_signature,
        reader_block + "\n@_diag_reader_boundary\n" + call_signature, 1).replace(
        pair_signature, "@_diag_reader_boundary\n" + pair_signature, 1)
    equivalent_reader(reader_text, reader_after_text)
    reader_after = reader_after_text.encode("utf-8")
    owner_path = case.scripts / "claim-run-rotation.py"
    owner_before = owner_path.read_bytes()
    require(sha(owner_before)==OWNER_SHA256, "copied owner is not the exact baseline")
    owner_text = owner_before.decode("utf-8")
    owner_template = (PROPOSAL / "owner-boundary-template.txt").read_text()
    require(owner_template.count("@@TRACE_ROOT@@")==1, "owner trace marker is not unique")
    owner_block = owner_template.replace("@@TRACE_ROOT@@", repr(str(output / "trace")))
    owner_guard = '\nif __name__ == "__main__":\n'
    require(owner_text.count(owner_guard)==1, "original owner main guard is not unique")
    owner_after_text = owner_text.replace(owner_guard, "\n"+owner_block+owner_guard, 1)
    equivalent_owner(owner_text, owner_after_text)
    owner_after = owner_after_text.encode("utf-8")
    require(len(owner_after)<=512*1024, "diagnostic owner exceeds its unchanged original physical-load bound")
    public_launcher_path = case.scripts / "claim-run.sh"
    public_launcher_before = public_launcher_path.read_bytes()
    require(sha(public_launcher_before)==PUBLIC_LAUNCHER_SHA256,
            "copied public launcher is not the exact baseline")
    require(len(owner_before)==292218, "baseline companion byte count differs")
    old_size_pin = b"\nexpected_bytes = 292218\n"
    old_hash_pin = b'\nexpected_sha256 = "' + OWNER_SHA256.encode("ascii") + b'"\n'
    new_size_pin = ("\nexpected_bytes = " + str(len(owner_after)) + "\n").encode("ascii")
    new_hash_pin = b'\nexpected_sha256 = "' + sha(owner_after).encode("ascii") + b'"\n'
    require(public_launcher_before.count(old_size_pin)==1
            and public_launcher_before.count(old_hash_pin)==1,
            "original public companion pin literals are not unique")
    public_launcher_after = public_launcher_before.replace(old_size_pin, new_size_pin, 1).replace(
        old_hash_pin, new_hash_pin, 1)
    require(public_launcher_after.count(new_size_pin)==1
            and public_launcher_after.count(new_hash_pin)==1
            and public_launcher_after.replace(new_size_pin, old_size_pin, 1).replace(
                new_hash_pin, old_hash_pin, 1)==public_launcher_before,
            "public launcher differs beyond the two derived companion pin literals")
    # Exactly four copied source writes; all public-loader guards remain original.
    path.write_bytes(after)
    reader_path.write_bytes(reader_after)
    owner_path.write_bytes(owner_after)
    public_launcher_path.write_bytes(public_launcher_after)
    copied_after = population(copied)
    differences = [name for name in copied_before
                   if copied_before[name] != copied_after.get(name)]
    require(set(copied_before) == set(copied_after), "instrumentation changed source population")
    require(differences == ["scripts/claim-run-rotation.py", "scripts/claim-run.sh", "scripts/read-canonical-pair.py", "scripts/validate-run-root.sh"],
            "instrumentation must change exactly the four declared copied files")
    derivation = output / "source-derivation"
    derivation.mkdir()
    (derivation / "validate-run-root.original.sh").write_bytes(before)
    (derivation / "validate-run-root.diagnostic.sh").write_bytes(after)
    (derivation / "read-canonical-pair.original.py").write_bytes(reader_before)
    (derivation / "read-canonical-pair.diagnostic.py").write_bytes(reader_after)
    (derivation / "claim-run-rotation.original.py").write_bytes(owner_before)
    (derivation / "claim-run-rotation.diagnostic.py").write_bytes(owner_after)
    (derivation / "claim-run.original.sh").write_bytes(public_launcher_before)
    (derivation / "claim-run.diagnostic.sh").write_bytes(public_launcher_after)
    (derivation / "public-launcher-pin-binding.diff").write_text("".join(difflib.unified_diff(
        public_launcher_before.decode("utf-8").splitlines(True),
        public_launcher_after.decode("utf-8").splitlines(True),
        fromfile="exact public launcher copy", tofile="diagnostic companion pin binding only")))
    (derivation / "owner-instrumentation.diff").write_text("".join(difflib.unified_diff(
        owner_text.splitlines(True), owner_after_text.splitlines(True),
        fromfile="exact owner copy before instrumentation", tofile="diagnostic selected standalone owner copy")))
    (derivation / "reader-instrumentation.diff").write_text("".join(difflib.unified_diff(
        reader_text.splitlines(True), reader_after_text.splitlines(True),
        fromfile="exact reader copy before instrumentation", tofile="diagnostic reader copy")))
    (derivation / "instrumentation.diff").write_text("".join(difflib.unified_diff(
        text.splitlines(True), after.decode().splitlines(True),
        fromfile="exact fixture copy before instrumentation", tofile="diagnostic fixture copy")))
    value = {"at": now(), "scope": SCOPE, "fixture_repository": str(case.repo),
             "instrumented_before_prepare": True,
             "runtime_relative_paths": ["scripts/claim-run-rotation.py", "scripts/claim-run.sh", "scripts/read-canonical-pair.py", "scripts/validate-run-root.sh"],
             "public_launcher": {
                 "original":{"bytes":len(public_launcher_before), "sha256":sha(public_launcher_before)},
                 "diagnostic":{"bytes":len(public_launcher_after), "sha256":sha(public_launcher_after)},
                 "original_expected_companion":{"bytes":292218, "sha256":OWNER_SHA256},
                 "derived_expected_companion":{"bytes":len(owner_after), "sha256":sha(owner_after)},
                 "two_unique_pin_literals_only":True, "reverse_pin_replacement_byte_identical":True,
                 "all_other_public_loader_bytes_and_guards_unchanged":True},
             "owner": {"original":{"bytes":len(owner_before), "sha256":sha(owner_before)},
                       "diagnostic":{"bytes":len(owner_after), "sha256":sha(owner_after)},
                       "observer_block_sha256":sha(owner_block.encode()),
                       "non_observer_full_owner_AST_identical":True,
                       "selected_standalone_commands":["resolve", "read-role"],
                       "original_physical_load_bound_bytes":512*1024,
                       "packaged_or_source_budget_qualification":False},
             "reader": {"original": {"bytes":len(reader_before), "sha256":sha(reader_before)},
                        "diagnostic": {"bytes":len(reader_after), "sha256":sha(reader_after)},
                        "observer_block_sha256":sha(reader_block.encode()),
                        "original_function_bodies_unchanged":True,
                        "non_observer_full_reader_AST_identical":True},
             "original": {"bytes": len(before), "sha256": sha(before)},
             "diagnostic": {"bytes": len(after), "sha256": sha(after)},
             "original_run_block_sha256": sha(original),
             "replacement_block_sha256": sha(replacement.encode()),
             "trace_outside_repository": not (output / "trace").is_relative_to(case.repo),
             "non_observer_run_AST_identical": True, "copied_before": copied_before,
             "copied_after": copied_after, "changed_members": differences}
    put_json(output / "Instrumentation.json", value)
    return value


def current_subject(case):
    return {"inputs": population(case.run), "selected": population(case.output),
            "copied_source": population(case.scripts.parent),
            "authority_refs": case.git("for-each-ref", "--format=%(refname) %(objectname)",
                                      "refs/implementaudit")}


def receive_trace(output):
    path = output / "trace/events.jsonl"
    require(path.is_file(), "no child trace was produced")
    raw = path.read_bytes()
    require(raw.endswith(b"\n"), "child trace has an incomplete final row")
    rows = [json.loads(line) for line in raw.splitlines()]
    starts = [row for row in rows if row.get("event") == "call-start"]
    ends = [row for row in rows if row.get("event") == "call-finished"]
    require(starts and len(starts) == len(ends), "child trace lacks a matching finish")
    require([row["id"] for row in starts] == [row["id"] for row in ends],
            "child trace order or pairing differs")
    require([row["index"] for row in starts] == list(range(1, len(starts) + 1)),
            "child stage indices are not consecutive")
    measurements = []
    for beginning, end in zip(starts, ends):
        require(not end["observer_errors"], "diagnostic observer could not preserve complete evidence")
        require(beginning["argv"] == end["argv"] and end["communicate_timeout_seconds"] == 10
                and end["post_kill_drain_timeout_seconds"] == 2,
                "child command or unchanged bound is inconsistent")
        require(end["call_finished_monotonic"] >= beginning["call_started_monotonic"],
                "child monotonic time went backwards")
        for snapshot in end["stream_snapshots"]:
            for stream in snapshot["streams"].values():
                if stream.get("available"):
                    recorded = Path(stream["path"])
                    require(recorded.is_relative_to(output / "trace"), "trace stream escaped owned output")
                    current = identity(recorded)
                    require(current["bytes"] == stream["bytes"] and current["sha256"] == stream["sha256"],
                            "trace stream changed after capture")
        if end["status"] == "owner-timeout":
            require("poll_immediately_before_kill" in end and "killpg_outcome" in end
                    and "drain_outcome" in end, "timeout trace omitted its required actual boundary")
        require(not end["private_temporary_exists_after_original_cleanup"],
                "original owner cleanup retained its temporary directory")
        measurements.append({key: end.get(key) for key in
            ("index", "id", "argv", "status", "child_pid", "child_returncode",
             "call_started_monotonic", "call_finished_monotonic", "elapsed_seconds",
             "communicate_started_monotonic", "communicate_finished_monotonic",
             "timeout_observed_monotonic", "poll_immediately_before_kill",
             "killpg_outcome", "drain_outcome", "poll_after_original_drain",
             "poll_after_original_cleanup", "active_exception_type",
             "private_temporary_exists_after_original_cleanup")})
    return {"event_count": len(rows), "child_count": len(starts),
            "events_bytes": len(raw), "events_sha256": sha(raw),
            "measurements": measurements,
            "scope": "Observed local instrumented child calls; no historical hosted child attribution by inference.",
            "stream_scope": "Independent API snapshots. Text-mode output is labelled and never claimed as untouched pipe bytes."}



def receive_reader_trace(output, outer):
    """Retain incomplete killed-reader stages without completing or inventing them."""
    files = sorted((output / "trace").glob("reader-*.jsonl"))
    require(files, "no reader boundary trace was produced")
    events, raw_files, errors = [], [], []
    for path in files:
        raw = path.read_bytes()
        raw_files.append({"path":str(path), "bytes":len(raw), "sha256":sha(raw),
                          "complete_final_line":raw.endswith(b"\n")})
        lines = raw.splitlines(keepends=True)
        if lines and not lines[-1].endswith(b"\n"):
            errors.append({"path":str(path), "kind":"partial-final-row", "bytes":len(lines[-1])})
            lines = lines[:-1]
        local = []
        for number, line in enumerate(lines, 1):
            try:
                row = json.loads(line)
                require(row.get("event") in {"reader-start", "reader-finished"},
                        "unknown reader event")
                local.append(row)
                events.append(row)
            except Exception as exc:
                errors.append({"path":str(path), "line":number,
                               "kind":type(exc).__name__, "message":str(exc)})
        indices = [row["index"] for row in local if row["event"]=="reader-start"]
        if indices != list(range(1, len(indices)+1)):
            errors.append({"path":str(path), "kind":"nonconsecutive-reader-starts", "indices":indices})
    starts, finishes = {}, {}
    for row in events:
        target = starts if row["event"]=="reader-start" else finishes
        if row["id"] in target:
            errors.append({"kind":"duplicate-reader-event", "id":row["id"], "event":row["event"]})
        target[row["id"]] = row
        if row.get("observer_errors"):
            errors.append({"kind":"reader-observer-error", "id":row["id"],
                           "errors":row["observer_errors"]})
    for identifier in sorted(set(finishes)-set(starts)):
        errors.append({"kind":"finish-without-start", "id":identifier})
    measurements = outer["measurements"] if outer else []
    timeouts = [row for row in measurements if row["status"]=="owner-timeout"]
    boundaries, unpaired = [], []
    for beginning in sorted(starts.values(), key=lambda row:row["started_monotonic"]):
        ending = finishes.get(beginning["id"])
        matches = [row for row in measurements if row["child_pid"]==beginning["pgid"]
                   and row["call_started_monotonic"] <= beginning["started_monotonic"]
                   <= row["call_finished_monotonic"]]
        if len(matches)>1:
            errors.append({"kind":"ambiguous-outer-group-time-join", "id":beginning["id"]})
        joined = matches[0] if len(matches)==1 else None
        boundary = {"start":beginning, "finish":ending, "outer_call":joined,
                    "join_scope":"Observed process-group equality and actual monotonic interval; no unobserved child PID or finish inferred."}
        if ending is not None:
            stable = ("id", "index", "function", "pid", "ppid", "pgid", "parent_id",
                      "argv", "cwd", "output", "verify_current", "native_guards", "started_monotonic")
            if (any(beginning.get(key)!=ending.get(key) for key in stable)
                    or ending["finished_monotonic"] < beginning["started_monotonic"]):
                errors.append({"kind":"inconsistent-reader-boundary", "id":beginning["id"]})
        else:
            boundary["partial_stage"] = True
            boundary["actual_outer_kill_join"] = bool(joined and joined["status"]=="owner-timeout"
                and joined.get("killpg_outcome")=="signal sent to original owned process group"
                and joined["timeout_observed_monotonic"]>=beginning["started_monotonic"])
            unpaired.append(boundary)
        boundaries.append(boundary)
    return {"files":raw_files, "event_count":len(events), "boundaries":boundaries,
            "unpaired_starts":unpaired, "errors":errors, "outer_timeouts":timeouts,
            "complete":not errors and not unpaired and not timeouts,
            "capture_status":"PARTIAL_AT_OWNER_TIMEOUT" if timeouts else
                             ("INCOMPLETE_READER_CAPTURE" if errors or unpaired else "COMPLETE_RECORDED_BOUNDARIES"),
            "scope":"Preparation readers may be outside run() groups. Every raw record is retained. An unpaired start has no duration, result, after-usage or invented completion.",
            "rusage_scope":"Actual per-reader-process RUSAGE_CHILDREN deltas for reaped children. Materialize spans contain call spans; do not add them together. ru_maxrss is intentionally not differenced."}



def receive_owner_trace(output):
    """Compact accounting only; causal joins are derived independently from retained raw records."""
    files = sorted((output / "trace").glob("owner-*.jsonl"))
    require(files, "no selected standalone owner trace was produced")
    identities, errors, unpaired, groups, totals = [], [], [], {}, {}
    event_count = 0
    commands = set()
    for path in files:
        raw = path.read_bytes()
        starts, ends, installs = {}, {}, []
        lines = raw.splitlines(keepends=True)
        if lines and not lines[-1].endswith(b"\n"):
            errors.append({"file":path.name, "kind":"partial-final-row", "bytes":len(lines[-1])})
            lines = lines[:-1]
        for number, line in enumerate(lines, 1):
            try:
                row = json.loads(line)
                require(row["selected_command"] in {"resolve", "read-role"}, "unselected owner command")
                commands.add(row["selected_command"])
                event_count += 1
                if row.get("observer_errors"):
                    errors.append({"file":path.name, "kind":"observer-errors", "errors":row["observer_errors"]})
                if row["event"]=="owner-installed":
                    installs.append(row)
                    continue
                require(row["event"] in {"owner-start", "owner-finished"}, "unknown owner event")
                target = starts if row["event"]=="owner-start" else ends
                require(row["id"] not in target, "duplicate owner boundary ID")
                target[row["id"]] = row
            except Exception as exc:
                errors.append({"file":path.name, "line":number, "kind":type(exc).__name__, "message":str(exc)})
        if len(installs)!=1:
            errors.append({"file":path.name, "kind":"installation-count", "count":len(installs)})
        main_starts = sum(row["operation"]=="main" for row in starts.values())
        if main_starts!=1:
            errors.append({"file":path.name, "kind":"main-start-count", "count":main_starts})
        for identifier in sorted(set(ends)-set(starts)):
            errors.append({"file":path.name, "kind":"finish-without-start", "id":identifier})
        for identifier, beginning in starts.items():
            ending = ends.get(identifier)
            if ending is None:
                unpaired.append({"file":path.name, "id":identifier, "parent_id":beginning.get("parent_id"),
                                 "operation":beginning["operation"]})
                continue
            if (any(beginning.get(key)!=ending.get(key) for key in
                    ("pid","pgid","id","parent_id","operation","argv","started_monotonic","cpu_measured"))
                    or ending["finished_monotonic"]<beginning["started_monotonic"]):
                errors.append({"file":path.name, "kind":"inconsistent-boundary", "id":identifier})
                continue
            key = json.dumps({name:beginning.get(name) for name in
                ("pid","selected_command","owner_argv","operation","caller_filename","caller_function","argv","exchange_command")}, sort_keys=True)
            for target, group_key in ((groups,key), (totals,beginning["operation"])):
                bucket = target.setdefault(group_key, {"count":0,"wall_seconds":0.0,
                    "cpu_measured":beginning["cpu_measured"]})
                bucket["count"] += 1
                bucket["wall_seconds"] += ending["elapsed_seconds"]
                if beginning["cpu_measured"]:
                    for field in ("self_user","self_system","child_user","child_system"):
                        bucket[field+"_seconds"] = bucket.get(field+"_seconds", 0.0) + ending["usage_delta"][field]
        identities.append({"path":str(path), "bytes":len(raw), "sha256":sha(raw),
                           "start_count":len(starts), "finish_count":len(ends),
                           "complete_final_line":raw.endswith(b"\n")})
    aggregates = put_json(output / "Owner-Trace-Aggregates.json", {
        "groups":[dict(json.loads(key), **value) for key,value in sorted(groups.items())],
        "scope":"Per-process/method/caller/argv totals over paired spans only; nested CPU/wall levels are not additive."})
    return {"files":identities, "observed_process_count":len(files), "event_count":event_count,
            "selected_commands_observed":sorted(commands), "method_totals":totals,
            "aggregate_receipt":aggregates, "unpaired":unpaired, "errors":errors,
            "complete":not errors and not unpaired,
            "capture_status":"INCOMPLETE_OWNER_PREFIX" if errors or unpaired else "COMPLETE_RECORDED_OWNER_BOUNDARIES",
            "scope":"Only observed standalone resolve/read-role processes. Raw records retain exact caller, argv, parent IDs and process/time data for independent joins. Unpaired spans have no invented finish or CPU total. id(instance) is a transient diagnostic hint, never persistent identity.",
            "cpu_scope":"Main/run/object lifetime CPU; start/exchange/close_process have wall times only. Reaped Git CPU belongs to object lifetime, not a claim that close/reaping consumed that CPU. Main and nested totals must not be summed."}


def execute(source, output):
    global SOURCE
    SOURCE = source
    require(os.name == "posix" and sys.platform.startswith("linux"), "this proposed occurrence is Linux/POSIX only")
    require(SOURCE.is_absolute() and output.is_absolute(), "--source and --output must be absolute")
    require(SOURCE == SOURCE.resolve() and output == output.resolve(), "host paths must be ordinary canonical paths")
    runner_temp = Path(os.environ.get("RUNNER_TEMP", ""))
    require(runner_temp.is_absolute() and runner_temp.is_dir(), "actual RUNNER_TEMP is unavailable")
    require(output != runner_temp and output.is_relative_to(runner_temp)
            and not output.is_relative_to(SOURCE) and not SOURCE.is_relative_to(output),
            "all diagnostic output must be under RUNNER_TEMP and outside source")
    require(PROPOSAL.is_relative_to(SOURCE), "hosted tooling is outside the selected source checkout")
    ordinary_ancestry(SOURCE)
    ordinary_ancestry(output.parent)
    require(not os.path.lexists(output), "existing occurrence must be received; this harness never retries or overwrites")
    pins_raw = (PROPOSAL / "Source-Pins.json").read_bytes()
    require(sha(pins_raw) == PINS_SHA256, "source pin manifest changed")
    pins = json.loads(pins_raw)
    require(pins["head"] == BASE_HEAD and pins["tree"] == BASE_TREE,
            "received baseline source pin context differs")
    # The reviewer/root binds the complete proposal, including this executable.
    proposal_manifest = json.loads((PROPOSAL / "Proposal-Manifest.json").read_bytes())
    for row in proposal_manifest["files"]:
        data = (PROPOSAL / row["path"]).read_bytes()
        require(len(data) == row["bytes"] and sha(data) == row["sha256"],
                "frozen proposal member changed: " + row["path"])
    before = source_cut(pins)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(mode=0o700)
    for name in ("trace", "capsules", "owned-fixtures", "source-inputs", "temporary"):
        (output / name).mkdir()
    for row in pins["files"]:
        target = output / "source-inputs" / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((SOURCE / row["path"]).read_bytes())
    put_json(output / "STARTED.json", {
        "started_at": now(), "argv": sys.argv, "scope": SCOPE,
        "source": before, "source_pins_sha256": PINS_SHA256,
        "proposal_manifest_sha256": sha((PROPOSAL / "Proposal-Manifest.json").read_bytes()),
        "runtime": {"executable": sys.executable, "python_version": sys.version,
                    "platform": sys.platform, "os_name": os.name, "cpu_count": os.cpu_count()},
        "selected_controls": [{"case": name, "expected_admission": want} for name, want in EXPECTED_CASES],
        "maximum_fixture_setups": 1, "maximum_terminal_control_calls": 1,
        "changes": "Fixture placement plus four copied files: retained outer/reader/selected owner observers and public launcher pins bound to the derived companion; no product source write.",
    })
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    for name in ("TMPDIR", "TMP", "TEMP"):
        os.environ[name] = str(output / "temporary")
    module_spec = importlib.util.spec_from_file_location("pr349_exact_deferral_canonical", SOURCE / FIXTURE_MODULE)
    require(module_spec is not None and module_spec.loader is not None, "exact fixture module cannot load")
    module = importlib.util.module_from_spec(module_spec)
    loaded = False
    fixture_paths = []
    actual_temporary = tempfile.TemporaryDirectory
    result = None
    test_case = None
    setup_exception = None
    source_after = None
    trace_receipt = None
    reader_trace_receipt = None
    owner_trace_receipt = None
    receiving_errors = []
    started_monotonic = time.monotonic()

    def owned_temporary(*args, **kwargs):
        require(not args and kwargs == {"prefix": "reader-", "dir": SOURCE / "fixtures/canonical-state-rotation"},
                "fixture temporary placement differs from its exact known call")
        require(not fixture_paths, "second fixture setup is prohibited")
        temporary = actual_temporary(prefix="reader-", dir=output / "owned-fixtures")
        fixture_paths.append(Path(temporary.name))
        return temporary

    with (output / "fixture-stdout.utf8").open("w", encoding="utf-8") as stdout, \
            (output / "fixture-stderr.utf8").open("w", encoding="utf-8") as stderr, \
            contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            module_spec.loader.exec_module(module)
            loaded = True
            require(module.ROOT == SOURCE and module.reader.ROOT == SOURCE and module.records.HEAD == before["head"],
                    "loaded source module has a foreign root or HEAD")
            require(not module.CONTROLS and module.EVIDENCE_DIR is None,
                    "fixture module arrived with prior execution state")
            module.EVIDENCE_DIR = output / "capsules"
            # Configure only this fixture module's temporary factory. Do not
            # patch the process-global tempfile module or change source ROOTs.
            original_tempfile = module.reader.tempfile
            module.reader.tempfile = types.SimpleNamespace(TemporaryDirectory=owned_temporary)
            try:
                class FirstThreeDiagnostic(module.DeferralCanonicalTests):
                    def setUp(self):
                        super().setUp()
                        require(self.repo.parent == output / "owned-fixtures",
                                "fixture setup escaped the owned diagnostic directory")
                        instrument(self, output, pins)

                    def test_first_three_diagnostic(self):
                        self.prepare()
                        prepared = current_subject(self)
                        put_json(output / "Prepared-Subject.json", prepared)
                        try:
                            self.control("selected-matching-direct", True)
                            self.control("wrong-shadow-direct", False, shadow=True, diagnostic="owner/policy")
                            self.control("selected-matching-actual-terminal", True, terminal=True)
                        finally:
                            after_controls = current_subject(self)
                            put_json(output / "After-Controls-Subject.json", after_controls)
                            put_json(output / "Subject-Preservation.json", {
                                "at": now(), "physical_subject_unchanged": prepared == after_controls,
                                "scope": "After prepare through the selected controls; instrumentation preceded this population.",
                            })
                            self.assertEqual(prepared, after_controls, "diagnostic controls changed their physical subject")

                test_case = FirstThreeDiagnostic("test_first_three_diagnostic")
                result = unittest.TextTestRunner(stream=stderr, verbosity=2, failfast=True).run(
                    unittest.TestSuite([test_case]))
            finally:
                module.reader.tempfile = original_tempfile
        except BaseException as exc:
            setup_exception = {"type": type(exc).__name__, "message": str(exc)}
            traceback.print_exc()
        finally:
            # unittest owns normal cleanup. If infrastructure failed before
            # entering its runner, the registered original cleanups still run.
            if test_case is not None and result is None:
                try:
                    test_case.doCleanups()
                except BaseException:
                    traceback.print_exc()

    try:
        source_after = source_cut(pins)
        require(source_after == before, "product source physical identity changed during diagnostic")
    except BaseException as exc:
        receiving_errors.append({"check": "source-preservation", "type": type(exc).__name__, "message": str(exc)})
    try:
        trace_receipt = receive_trace(output)
        put_json(output / "Child-Trace-Receiving.json", trace_receipt)
    except BaseException as exc:
        receiving_errors.append({"check": "trace-completeness", "type": type(exc).__name__, "message": str(exc)})
    try:
        reader_trace_receipt = receive_reader_trace(output, trace_receipt)
        put_json(output / "Reader-Trace-Receiving.json", reader_trace_receipt)
    except BaseException as exc:
        receiving_errors.append({"check":"reader-trace", "type":type(exc).__name__, "message":str(exc)})
    try:
        owner_trace_receipt = receive_owner_trace(output)
        put_json(output / "Owner-Trace-Receiving.json", owner_trace_receipt)
    except BaseException as exc:
        receiving_errors.append({"check":"owner-trace", "type":type(exc).__name__, "message":str(exc)})
    observations = list(getattr(test_case, "observations", [])) if test_case is not None else []
    expected_prefix = EXPECTED_CASES[:len(observations)]
    if [(row["case"], row["expected_admission"]) for row in observations] != expected_prefix or len(observations) > 3:
        receiving_errors.append({"check": "exact-first-three-prefix", "message": "foreign, reordered or repeated control"})
    if any(not row["unchanged"] for row in observations):
        receiving_errors.append({"check": "original-input-ref-guards", "message": "an original control observed mutation"})
    cleanup = {"owned_fixture_count": len(fixture_paths),
               "fixture_paths": [{"path": str(path), "exists_after_original_cleanup": os.path.lexists(path)}
                                 for path in fixture_paths],
               "owned_fixture_directory_empty": not any((output / "owned-fixtures").iterdir())}
    cleanup["temporary_population_after_original_cleanup"] = population(output / "temporary")
    cleanup["owned_temporary_directory_empty"] = len(cleanup["temporary_population_after_original_cleanup"]) == 1
    if not cleanup["owned_fixture_directory_empty"]:
        receiving_errors.append({"check": "fixture-cleanup", "message": "owned fixture residue remains; preserved without a new cleanup policy"})
    if not cleanup["owned_temporary_directory_empty"]:
        receiving_errors.append({"check": "temporary-cleanup", "message": "owned temporary residue remains; preserved without a new cleanup policy"})
    test_ok = result is not None and result.wasSuccessful()
    if test_ok and len(observations) != 3:
        receiving_errors.append({"check": "three-completed-controls", "message": "test success lacks exactly three controls"})
    if not list((output / "capsules").glob("*.zip")):
        receiving_errors.append({"check": "original-capsule", "message": "original evidence capsule absent"})
    captured_files = []
    for path in sorted(output.rglob("*")):
        if path.is_file() and not path.is_symlink():
            info = identity(path)
            captured_files.append({"path": path.relative_to(output).as_posix(),
                                   "bytes": info["bytes"], "sha256": info["sha256"]})
    final = {
        "finished_at": now(), "elapsed_seconds": time.monotonic() - started_monotonic,
        "scope": SCOPE, "module_loaded": loaded, "setup_exception": setup_exception,
        "unittest_success": test_ok, "unittest_tests_run": result.testsRun if result else None,
        "unittest_failures": len(result.failures) if result else None,
        "unittest_errors": len(result.errors) if result else None,
        "actual_control_count": len(observations),
        "actual_controls": [{key: row[key] for key in ("case", "expected_admission", "exit", "stdout", "stderr", "unchanged")}
                            for row in observations],
        "original_successful_control_names": list(module.CONTROLS) if loaded else [],
        "child_trace": trace_receipt, "reader_trace": reader_trace_receipt,
        "owner_trace": owner_trace_receipt, "source_after": source_after,
        "source_unchanged": source_after == before, "cleanup": cleanup,
        "receiving_errors": receiving_errors, "captured_files": captured_files,
        "diagnostic_capture_complete": bool(not receiving_errors and setup_exception is None
                                            and reader_trace_receipt and reader_trace_receipt["complete"]
                                            and owner_trace_receipt and owner_trace_receipt["complete"]),
        "reader_capture_status": reader_trace_receipt["capture_status"] if reader_trace_receipt else "UNAVAILABLE",
        "qualification_claim": False, "historical_timed_child_identified": False,
        "next_step": "Independently receive this actual diagnostic; no automatic retry or correction is selected.",
    }
    receipt = put_json(output / "RESULT.json", final)
    print(json.dumps({"result": receipt, "unittest_success": test_ok,
                      "actual_control_count": len(observations),
                      "diagnostic_capture_complete": final["diagnostic_capture_complete"],
                      "receiving_errors": receiving_errors, "scope": SCOPE}, indent=2))
    return 0 if test_ok and final["diagnostic_capture_complete"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="Run one reviewed diagnostic occurrence.")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(args.execute, "proposal only; an explicit --execute invocation is required")
    return execute(args.source, args.output)


if __name__ == "__main__":
    raise SystemExit(main())

