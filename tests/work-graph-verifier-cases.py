"""Verifier graph/transport controls; optional --retain-fixtures preserves evidence."""
import argparse
import copy
import gzip
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import shlex
import select
import signal
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("work_graph", ROOT / "skills/implementaudit/scripts/compile-work-graph.py")
wg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wg)
RETAIN = None


def run_command(command, **kwargs):
    """Retain the real tiny-fixture command, source objects, streams and exit."""
    source_root = kwargs.pop("source_root", None)
    if RETAIN is None:
        return subprocess.run(command, **kwargs)
    directory = RETAIN / "commands" / ("%04d" % len(list((RETAIN / "commands").iterdir())))
    directory.mkdir()
    environment = kwargs.get("env", os.environ)
    safe = ("PATH", "LANG", "LC_ALL", "TZ", "PYTHONDONTWRITEBYTECODE", "GITHUB_BASE_REF", "GITHUB_ACTIONS")
    record = dict(argv=[str(x) for x in command], cwd=str(kwargs.get("cwd", Path.cwd())),
                  selected_environment={k: environment.get(k) for k in safe},
                  environment_sha256=hashlib.sha256(b"\0".join(
                      os.fsencode(k) + b"=" + os.fsencode(v) for k, v in sorted(environment.items()))).hexdigest())
    candidate = Path(record["cwd"] if source_root is None else source_root)
    record["observed_source_root"] = str(candidate)
    objects = {}
    if ((candidate / "tests/sample.test.sh").is_file() or
            (candidate / "tests/reproducible-release-asset.test.sh").is_file()):
        for parent, dirs, names in os.walk(candidate, followlinks=False):
            dirs[:] = [d for d in dirs if d != ".git" and not (Path(parent) / d).is_symlink()]
            for name in names:
                path = Path(parent) / name
                if path.is_symlink() or not path.is_file():
                    continue
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                obj = RETAIN / "objects" / digest
                if not obj.exists():
                    obj.write_bytes(data)
                objects[path.relative_to(candidate).as_posix()] = dict(
                    sha256=digest, mode=path.stat().st_mode & 0o7777, bytes=len(data))
    record["source_objects"] = objects
    if "input" in kwargs:
        (directory / "stdin.bin").write_bytes(kwargs["input"])
    (directory / "command.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    options = dict(kwargs)
    check = options.pop("check", False)
    options.setdefault("capture_output", True)
    try:
        result = subprocess.run(command, **options)
    except (OSError, subprocess.TimeoutExpired) as exc:
        (directory / "observer-error.json").write_text(json.dumps(
            dict(type=type(exc).__name__, exit="UNOBSERVED"), sort_keys=True) + "\n")
        raise
    (directory / "stdout.log").write_bytes(result.stdout or b"")
    (directory / "stderr.log").write_bytes(result.stderr or b"")
    (directory / "exit-code.txt").write_text(str(result.returncode) + "\n")
    if check:
        result.check_returncode()
    return result


@contextmanager
def fixture_directory():
    if RETAIN is None:
        with tempfile.TemporaryDirectory(prefix="r0035-verifier-") as directory:
            yield directory
    else:
        directory = RETAIN / "fixture"
        directory.mkdir()
        yield str(directory)


def capture(root, output, mode="dag", environment=None):
    options = dict(cwd=root, capture_output=True)
    if environment is not None:
        options["env"] = environment
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                           mode, str(output)], **options)
    return process, json.loads((output / "result.json").read_bytes())


def canonical_task_interruption_case(root, output):
    # V04: the product entry must issue before the actual verifier launch.
    for name in ("work-graph-verifier-task.py", "work-graph-completion.py"):
        shutil.copy2(ROOT / "scripts" / name, root / "scripts" / name)
    spec = importlib.util.spec_from_file_location("verifier_task", root / "scripts/work-graph-verifier-task.py")
    owner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner)
    (root / "scripts/verify-package.sh").write_bytes(
        b"set -euo pipefail\nprintf 'interrupted\\n'\nkill -TERM \"$$\"\n"
        b"bash scripts/generate-readme-diagrams.sh --check\nbash tests/sample.test.sh\n"
        b"git diff --check\nprintf 'verify-package: ok\\n'\n"
    )
    tools = output.parent / "tools"
    tools.mkdir()
    (tools / "python").symlink_to(Path(sys.executable).resolve())
    with mock.patch.dict(os.environ, {"PATH": str(tools) + os.pathsep + os.environ["PATH"]}):
        record = owner.run_task("dag", output)
        legacy_dir = output.parent / "observed-legacy"
        legacy = owner.run_task("legacy", legacy_dir)
        compared = output.parent / "compared-task"
        assert owner.compare_tasks(legacy_dir, output, compared) == 0
    relation = json.loads((compared / "raw-comparison.json").read_bytes())
    assert relation["raw_observables_equal"] and relation["authority"] == "NONE"
    assert legacy["result"]["exit_code"] == -15
    assert legacy["join"]["status"] == "NONVERDICT"
    assert all(row["status"] == "UNSETTLED" for row in legacy["nodes"])
    for name in ("stdout.log", "stderr.log", "exit-code.txt"):
        assert (output / "capture" / name).read_bytes() == (output.parent / "observed-legacy/capture" / name).read_bytes()
    assert record["result"]["status"] == "INTERRUPTED"
    assert record["result"]["exit_code"] == -15
    assert record["result"]["dispatch_id"] == record["issue"]["dispatch_id"]
    assert record["join"]["all_required_settled"] and record["join"]["status"] == "NONVERDICT"
    assert record["successor"] == "BLOCKED"
    assert record["nodes"][0]["status"] == "INTERRUPTED"
    assert all(row["status"] == "UNSETTLED" for row in record["nodes"][1:])
    retained = output / "task-result.json"
    exact = retained.read_bytes()
    try:
        corrupted = json.loads(exact)
        corrupted["result"]["status"] = "PASS"
        retained.write_text(json.dumps(corrupted) + "\n")
        try:
            owner.compare_tasks(legacy_dir, output, output.parent / "corrupt-task")
        except ValueError as error:
            assert "retained capture does not match" in str(error)
        else:
            raise AssertionError("accepted PASS for the signed interrupted exit")
    finally:
        retained.write_bytes(exact)
    try:
        corrupted = json.loads(exact)
        corrupted["nodes"][0]["terminal"] = 1
        retained.write_text(json.dumps(corrupted) + "\n")
        comparison = output.parent / "numeric-terminal"
        with unittest.TestCase().assertRaisesRegex(ValueError, "retained capture does not match"):
            owner.compare_tasks(legacy_dir, output, comparison)
        assert not comparison.exists()
    finally:
        retained.write_bytes(exact)
    issue_path = output / "issue.json"
    exact_issue = issue_path.read_bytes()
    stale_issue = dict(record["issue"], dispatch_id="a" * 64)
    stale_result = dict(record["result"], dispatch_id=stale_issue["dispatch_id"],
                        independence_key=stale_issue["dispatch_id"] + "-VERIFY")
    comparison = output.parent / "stale-dispatch"
    try:
        issue_path.write_text(json.dumps(stale_issue) + "\n")
        retained.write_text(json.dumps(dict(record, issue=stale_issue, result=stale_result)) + "\n")
        try:
            owner.compare_tasks(legacy_dir, output, comparison)
        except ValueError as error:
            assert "retained capture does not match" in str(error)
        else:
            raise AssertionError("accepted a stale dispatch absent from the completion journal")
        assert not comparison.exists()
    finally:
        issue_path.write_bytes(exact_issue)
        retained.write_bytes(exact)
    return owner


def canonical_task_late_writer_case(root, output, owner):
    # V04 W2: a foreground node child that outlives its SIGTERMed registry
    # shell must not append to a capture stream after its digest is sealed.
    registry = root / "scripts/verify-package.sh"
    original = registry.read_bytes()
    registry.write_bytes(
        b"set -euo pipefail\nprintf 'interrupted\\n'\n(sleep 0.3; kill -TERM \"$$\") &\n"
        b"bash -c 'sleep 1.5; printf \"late\\n\"'\n"
        b"bash scripts/generate-readme-diagrams.sh --check\nbash tests/sample.test.sh\n"
        b"git diff --check\nprintf 'verify-package: ok\\n'\n"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    tools = output.parent / "late-tools"
    tools.mkdir()
    (tools / "python").symlink_to(Path(sys.executable).resolve())
    try:
        with mock.patch.dict(os.environ, {"PATH": str(tools) + os.pathsep + os.environ["PATH"]}):
            record = owner.run_task("dag", output)
            legacy_dir = output.parent / "late-writer-legacy"
            legacy = owner.run_task("legacy", legacy_dir)
            sealed = {}
            for directory in (output, legacy_dir):
                for name in ("result.json", "stdout.log", "stderr.log", "exit-code.txt", "nodes.tsv"):
                    path = directory / "capture" / name
                    sealed[path] = path.read_bytes() if path.exists() else None
            # Outlast the orphan's write time before rechecking sealed digests.
            time.sleep(2.5)
            for path, data in sealed.items():
                assert (path.read_bytes() if path.exists() else None) == data, f"sealed capture changed: {path}"
            qualifier = owner.load_owner("qualify-work-graph-verifier")
            for directory in (output, legacy_dir):
                observed = qualifier.verified_record(directory / "capture")
                for stream in ("stdout", "stderr"):
                    assert observed[stream + "_sha256"] == hashlib.sha256(
                        (directory / "capture" / (stream + ".log")).read_bytes()).hexdigest()
                assert b"late" not in (directory / "capture/stdout.log").read_bytes()
            compared = output.parent / "late-writer-compared"
            assert owner.compare_tasks(legacy_dir, output, compared) == 0
    finally:
        registry.write_bytes(original)
    relation = json.loads((compared / "raw-comparison.json").read_bytes())
    assert relation["raw_observables_equal"] and relation["authority"] == "NONE"
    assert legacy["result"]["exit_code"] == -15 and legacy["join"]["status"] == "NONVERDICT"
    assert all(row["status"] == "UNSETTLED" for row in legacy["nodes"])
    assert record["result"]["status"] == "INTERRUPTED" and record["result"]["exit_code"] == -15
    assert record["join"]["status"] == "NONVERDICT" and record["successor"] == "BLOCKED"
    assert record["nodes"][0]["status"] == "INTERRUPTED"
    assert all(row["status"] == "UNSETTLED" for row in record["nodes"][1:])
    print("work-graph-verifier: late-writer interruption sealed a stable record")


def version_prelude_acceptance(owner):
    paths = (
        "scripts/verify-package.sh", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
        "skills/implementaudit/SKILL.md", "README.md", "docs/portal/site.json",
    )
    members = {}
    for path in paths:
        member = ROOT / path
        raw = member.read_bytes()
        members[path] = dict(kind="FILE", bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                             mode=member.stat().st_mode & 0o7777)
    source = {"members": members}
    if members[paths[0]]["sha256"] not in owner.PRELUDE_REGISTRIES:
        with unittest.TestCase().assertRaisesRegex(ValueError, "exact supported registry"):
            owner.version_prelude_inputs(source)
        return
    registry = (ROOT / paths[0]).read_bytes()
    graph = wg.compile_verifier_graph_v1(registry, wg.verifier_registered_tests_v1(registry), {})
    expected = [
        "skill-frontmatter", "skill-version-present", "skill-plugin-version-equal",
        "plugin-name", "plugin-source-skills-path", "plugin-version-present", "plugin-family-version",
        "marketplace-list-nonempty", "marketplace-source-root", "marketplace-path-absent",
        "milestone-shape", "milestone-family", "readme-claim-present", "each-readme-claim-matches",
    ]
    issued = {"dispatch_id": "a" * 64}
    inputs = owner.version_prelude_inputs(source)
    for status, outcome in (("PASS", "PASS"), ("FAIL", "UNVERIFIED"), ("UNSETTLED", "UNVERIFIED"),
                            ("INTERRUPTED", "UNVERIFIED")):
        observed = {"nodes": [{"node": "PRELUDE", "status": status}]}
        rows = owner.version_prelude_rows(inputs, graph, observed, issued)
        assert [row["id"] for row in rows] == expected
        assert all(row["node"] == "PRELUDE" and row["dispatch_id"] == issued["dispatch_id"]
                   and row["outcome"] == outcome for row in rows)
        assert rows[0]["inputs"]["skills/implementaudit/SKILL.md"]["sha256"] == members[paths[3]]["sha256"]
    drift = copy.deepcopy(graph)
    drift["nodes"][0]["source"] += "\n"
    with unittest.TestCase().assertRaisesRegex(ValueError, "version prelude"):
        owner.version_prelude_rows(inputs, drift, observed, issued)
    observed = {"nodes": [{"node": "PRELUDE", "status": "PASS"}]}
    rows = owner.required_file_rows(source, graph, observed, issued)
    assert len(rows) == len({row["id"] for row in rows}) == 380
    assert rows[0]["id"] == "required-file:AGENTS.md" and rows[0]["outcome"] == "UNVERIFIED"
    readme = next(row for row in rows if row["id"] == "required-file:README.md")
    assert readme["outcome"] == "PASS" and readme["inputs"]["README.md"]["sha256"] == members["README.md"]["sha256"]
    installer = next(row for row in rows if row["id"] == "required-file:scripts/install-plugin-from-release.sh")
    assert len(installer["source_lines"]) == 2
    assert sum(len(row["source_lines"]) for row in rows) == 381



def all_obligation_acceptance(owner, population_fixture):
    # V02: v4 maps every registry obligation exactly once, preserves non-PASS node results,
    # binds the inputs guards actually read, and reports completeness apart from settlement.
    registry = (ROOT / "scripts/verify-package.sh").read_bytes()
    graph = wg.compile_verifier_graph_v1(registry, wg.verifier_registered_tests_v1(registry), {})
    members = {}
    for directory, subdirectories, files in os.walk(ROOT):
        subdirectories[:] = [name for name in subdirectories if name != ".git"]
        for name in files:
            path = Path(directory) / name
            if path.is_symlink() or not path.is_file():
                continue
            raw = path.read_bytes()
            members[path.relative_to(ROOT).as_posix()] = dict(
                kind="FILE", bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), mode=path.stat().st_mode & 0o7777)
    source = {"members": members}
    issued = {"dispatch_id": "b" * 64, "input_digest": "c" * 64, "graph_digest": "d" * 64}
    names = [row["id"] for row in graph["nodes"]]
    checker_id = "COMMAND:scripts/check-validation-registry.sh:0"
    dag, legacy = ["bash", "scripts/run-work-graph-verifier.sh"], ["bash", "scripts/verify-package.sh"]
    settled = {"all_required_settled": True, "missing": [], "status": "SATISFIED_AT_DECLARED_RESULT_CONTRACT",
               "required": ["VERIFY"]}
    failed = dict(settled, status="FAIL")
    test = unittest.TestCase()
    if graph["registry_sha256"] != owner.ALL_OBLIGATION_REGISTRY:
        observed = {"command": dag, "nodes": [{"node": name, "status": "PASS"} for name in names]}
        with test.assertRaisesRegex(ValueError, "exact supported registry"):
            owner.all_obligation_rows(source, graph, observed, issued, [], {})
        return
    checker = {"inputs": {path: members[path] for path in
                          ("scripts/check-validation-registry.sh", "scripts/verify-package.sh",
                           ".github/workflows/validate.yml")},
               "registered_roster": {"entries": {}}, "fixed_image_rule_applies": True}
    passed = ["PASS"] * len(names)

    interpreter = Path(sys.executable).resolve()
    environment = {"child_python_resolution": {"external_fallback_argv": ["python3"]},
                   "executables": {"python3": {"available": True, "resolved_path": str(interpreter), "mode": 0o755,
                                               "bytes": interpreter.stat().st_size, "sha256": "a" * 64}}}

    def derive(statuses, status, join, successor, command=dag, mapping=graph, existing=None, source=source,
               populations=None, environment=environment):
        observed = {"command": command, "nodes": [{"node": n, "status": s} for n, s in zip(names, statuses)],
                    "environment": environment}
        if existing is None:
            existing = (owner.required_file_rows(source, mapping, observed, issued)
                        + owner.version_prelude_rows(owner.version_prelude_inputs(source), mapping, observed, issued)
                        + owner.property_rows(checker, mapping, observed, issued))
        result = {"status": status, "exit_code": {"PASS": 0, "FAIL": 1}.get(status, -15), "evidence_digest": "f" * 64}
        rows = owner.all_obligation_rows(source, mapping, observed, issued, existing,
                                         {"join": join, "result": result, "successor": successor}, populations)
        return existing, rows

    def count(rows, key):
        tally = {}
        for row in rows:
            tally[row[key]] = tally.get(row[key], 0) + 1
        return tally

    fields = {"id", "outcome", "dispatch_id", "node", "inputs", "requires", "environment_digest",
              "writer_resource_constraint", "normalization", "evidence", "invalidators", "observation",
              "observed_node_status", "source_lines"}
    existing, rows = derive(passed, "PASS", settled, "READY")
    every = existing + rows
    by_id = {row["id"]: row for row in every}
    assert len(existing) == 399 and len(rows) == 300 and len(by_id) == len(every) == 699
    assert {row["node"] for row in every} == set(names) | {"SETTLE"} and len(names) == 119
    assert all(fields <= set(row) and row["dispatch_id"] == issued["dispatch_id"] for row in rows)
    assert count(rows, "obligation_kind") == {
        "LOOP_EXPANDED_GUARD": 126, "INLINE_GUARD": 41, "ABSENCE_SCAN": 2, "INLINE_PYTHON_GUARD": 1,
        "SET_E_COMMAND": 4, "INTERPRETER_SELECTION": 2, "ARGUMENT_GUARD": 1, "ARGUMENT_MODE": 2,
        "CONDITIONAL_COMMANDS": 1, "TEST_NODE_EXIT": 91, "CHECK_NODE_EXIT": 24, "FINAL_CHECK_EXIT": 1,
        "TERMINAL_REPORT": 1, "COMPOSITE_NODE_EXIT": 2, "JOIN_SEMANTICS": 1}
    exits = [row for row in rows if row["id"].startswith("node-exit:")]
    assert len(exits) == 117 and not {row["node"] for row in exits} & {"PRELUDE", checker_id}
    assert all(row["outcome"] in ("PASS", "INAPPLICABLE_NO_ARGUMENTS_SUPPLIED") for row in every)
    assert by_id["terminal:settle-join"]["outcome"] == "PASS"
    # Composite resolvability: every member row names its composite observation and observed exit.
    for node in ("PRELUDE", checker_id):
        observation = by_id["composite-observation:" + node]
        assert observation["outcome"] == "PASS" and observation["obligation_kind"] == "COMPOSITE_NODE_EXIT"
        assert set(observation["members"]) == {row["id"] for row in every if row["node"] == node} - {observation["id"]}
        assert all(row["composite"] == {"observation": observation["id"], "observed_exit": "PASS"}
                   for row in rows if row["node"] == node and row is not observation)
    # Inputs actually read: single-file greps bind the file; recursive directory scans carry an explicit unbound scope.
    matrix = "skills/implementaudit/references/audit-category-matrix.md"
    assert by_id["documented-claim:L663"]["inputs"][matrix] == members[matrix]
    assert by_id["documented-claim:L663"]["read_scope"]["status"] == "UNVERIFIED_READ_POPULATION_MISSING_READ_POPULATION"
    assert by_id["child-report-section:fixtures/child-agents/read-only-contract-auditor.md:Verdict:"][
        "read_scope"]["status"] == "BOUND_FILES"
    assert by_id["documented-claim:L592"]["read_scope"]["paths"] == ["skills", "README.md", "AGENTS.md"]
    assert by_id["documented-claim:L592"]["inputs"]["README.md"] == members["README.md"]
    for ident in ("absent-root-behavior-source-direction", "absent-nonstandard-child-agent-filename"):
        assert by_id[ident]["read_scope"]["status"] == "UNVERIFIED_READ_POPULATION_MISSING_READ_POPULATION"
        assert by_id[ident]["read_scope"]["paths"] == ["."]
    report = "fixtures/child-agents/read-only-contract-auditor.md"
    assert by_id[f"child-report-section:{report}:Verdict:"]["inputs"][report] == members[report]
    unbound = [row for row in rows if row.get("read_scope", {}).get("status", "").startswith("UNVERIFIED")]
    completeness = owner.property_completeness(every)
    assert completeness["verdict"] == "INCOMPLETE_UNVERIFIED_READ_SCOPE" and completeness["not_accepted_rows"] == 0
    assert completeness["unverified_read_scope_rows"] == len(unbound) > 0 and completeness["inapplicable_rows"] == 3
    bound_only = [row for row in every if row not in unbound]
    assert owner.property_completeness(bound_only)["verdict"] == "COMPLETE"
    # Missing read input: the row is UNVERIFIED, settlement is unchanged, completeness is not COMPLETE.
    absent = {"members": {path: member for path, member in members.items() if path != "AGENTS.md"}}
    existing, rows = derive(passed, "PASS", settled, "READY", source=absent)
    gaps = {row["id"]: row for row in existing + rows if row["outcome"] == "UNVERIFIED"}
    assert "required-file:AGENTS.md" in gaps and gaps["documented-claim:L602"]["missing_inputs"] == ["AGENTS.md"]
    assert all("AGENTS.md" in row.get("missing_inputs", ["AGENTS.md"]) for row in gaps.values())
    assert rows[-1]["outcome"] == "PASS"
    assert owner.property_completeness(existing + rows)["verdict"] == "INCOMPLETE_UNVERIFIED_ROWS"

    # Read populations observed in the checkout before and after the occurrence establish every
    # required scope: recursive greps, the existence test and the Git index query.
    scopes = owner.required_read_scopes(graph["nodes"][0]["source"])
    assert {descriptor["kind"] for descriptor in scopes.values()} == {"GREP_TREE", "EXISTENCE", "GIT_INDEX_QUERY"}

    def populations(before, after, scopes=scopes):
        raw = wg.canonical_json_v1(owner.read_population_evidence(scopes, before, after)) + b"\n"
        evidence = json.loads(raw)
        return {"summary": owner.summarize_read_populations(evidence, hashlib.sha256(raw).hexdigest()),
                "evidence": evidence}

    population_root = ROOT
    observed_before = owner.observe_read_populations(ROOT, scopes)
    observed_after = owner.observe_read_populations(ROOT, scopes)
    established = populations(observed_before, observed_after)
    checkout_status = {scope: item["status"] for scope, item in established["summary"]["scopes"].items()}
    assert set(checkout_status.values()) <= {"ESTABLISHED", "EXCEEDED_BOUND"}, checkout_status
    checkout_excess = sorted(scope for scope, status in checkout_status.items() if status == "EXCEEDED_BOUND")
    if checkout_excess:
        assert all(observed_before[scope]["status"] == observed_after[scope]["status"] == "EXCEEDED_BOUND"
                   for scope in checkout_excess)
        existing, rows = derive(passed, "PASS", settled, "READY", populations=established)
        verdict = owner.property_completeness(existing + rows, established["summary"])
        assert verdict["verdict"] == "INCOMPLETE_UNVERIFIED_READ_SCOPE", verdict
        assert verdict["unestablished_scopes"] == checkout_excess, verdict
        print("verifier obligation read populations: actual checkout EXCEEDED_BOUND "
              + ", ".join(checkout_excess) + "; completeness INCOMPLETE_UNVERIFIED_READ_SCOPE")

        # Prove the conditional COMPLETE result in a physical, bounded Git
        # fixture. Keep every named grep operand and the actual shell index
        # entries; only the whole-tree populations intentionally differ.
        population_root = population_fixture
        run_command(["git", "init", "-q", str(population_root)], check=True)
        shell_entries = run_command(["git", "ls-files", "--stage", "-z", "--", "*.sh"],
                                    cwd=ROOT, capture_output=True, check=True).stdout
        shell_paths = [os.fsdecode(entry.split(b"\t", 1)[1]) for entry in shell_entries.split(b"\0") if entry]
        scoped_paths = {path for descriptor in scopes.values() if descriptor["kind"] == "GREP_TREE"
                        for path in descriptor["paths"] if path != "."}
        for name in sorted(scoped_paths | set(shell_paths) | {".gitattributes"}):
            source_path, target_path = ROOT / name, population_root / name
            if target_path.exists() or target_path.is_symlink():
                continue
            target_path.parent.mkdir(parents=True, exist_ok=True)
            if source_path.is_dir() and not source_path.is_symlink():
                shutil.copytree(source_path, target_path, symlinks=True)
            else:
                shutil.copy2(source_path, target_path, follow_symlinks=False)
        run_command(["git", "add", "-f", "--", *shell_paths], cwd=population_root, check=True)
        run_command(["git", "update-index", "-z", "--index-info"], cwd=population_root,
                    input=shell_entries, check=True)
        fixture_before = owner.observe_read_populations(population_root, scopes)
        for scope, descriptor in scopes.items():
            if descriptor.get("paths") != ["."]:
                assert fixture_before[scope] == observed_before[scope], scope
        observed_before = fixture_before
        established = populations(observed_before, owner.observe_read_populations(population_root, scopes))

    assert {item["status"] for item in established["summary"]["scopes"].values()} == {"ESTABLISHED"}
    existing, rows = derive(passed, "PASS", settled, "READY", populations=established)
    by_id = {row["id"]: row for row in existing + rows}
    assert by_id["documented-claim:L663"]["read_scope"]["status"] == "ESTABLISHED_BOUNDED_POPULATION"
    assert by_id["absent-root-behavior-source-direction"]["read_scope"]["population_digest"] == \
        established["summary"]["scopes"][by_id["absent-root-behavior-source-direction"]["read_scope"]["scope"]]["digest"]
    assert by_id["root-implementaudit-md-absent"]["inputs"]["IMPLEMENTAUDIT.md"]["kind"] == "ABSENT"
    assert by_id["python-interpreter-available"]["read_scope"]["selected_argv"] == ["python3"]
    verdict = owner.property_completeness(existing + rows, established["summary"])
    assert verdict["verdict"] == "COMPLETE" and verdict["unestablished_scopes"] == [], verdict
    # Missing or unrecognized required scopes, and an unresolved interpreter, fail completeness.
    dropped = sorted(scopes)[0]
    partial = copy.deepcopy(established)
    del partial["summary"]["scopes"][dropped]
    existing, rows = derive(passed, "PASS", settled, "READY", populations=partial)
    verdict = owner.property_completeness(existing + rows, partial["summary"])
    assert verdict["verdict"] == "INCOMPLETE_UNVERIFIED_READ_SCOPE" and verdict["unestablished_scopes"] == [dropped]
    foreign = copy.deepcopy(established)
    foreign["summary"]["scopes"]["grep-tree:" + "0" * 16] = {"status": "ESTABLISHED", "digest": "0" * 64,
                                                            "entry_count": 0}
    existing, rows = derive(passed, "PASS", settled, "READY", populations=foreign)
    verdict = owner.property_completeness(existing + rows, foreign["summary"])
    assert verdict["verdict"] == "INCOMPLETE_UNRECOGNIZED_READ_SCOPE"
    assert verdict["unrecognized_scopes"] == ["grep-tree:" + "0" * 16]
    tampered = copy.deepcopy(established["evidence"])
    tampered["scopes"][dropped]["descriptor"]["paths"] = ["elsewhere"]
    assert owner.summarize_read_populations(tampered, "0" * 64)["scopes"][dropped]["status"] == "UNRECOGNIZED_SCOPE"
    existing, rows = derive(passed, "PASS", settled, "READY", populations=established, environment={})
    interpreter_row = next(row for row in rows if row["id"] == "python-interpreter-available")
    assert interpreter_row["outcome"] == "UNVERIFIED" and interpreter_row["read_scope"]["status"].startswith("UNVERIFIED")
    # Git-declared members alone miss AGENTS.md; the observed population supplies the actually read file.
    existing, rows = derive(passed, "PASS", settled, "READY", source=absent, populations=established)
    by_id = {row["id"]: row for row in existing + rows}
    assert by_id["documented-claim:L602"]["outcome"] == "PASS"
    assert by_id["documented-claim:L602"]["inputs"]["AGENTS.md"]["acquired_by"] == "READ_POPULATION"
    assert by_id["documented-claim:L602"]["inputs"]["AGENTS.md"]["sha256"] == members["AGENTS.md"]["sha256"]
    assert by_id["required-file:AGENTS.md"]["outcome"] == "UNVERIFIED"  # the v3 rule is unchanged
    # Bound exceeded and drift across the occurrence leave the affected scopes incomplete.
    exceeded = populations(owner.observe_read_populations(population_root, scopes, max_entries=4), observed_before)
    over = sorted(scope for scope, item in exceeded["summary"]["scopes"].items() if item["status"] == "EXCEEDED_BOUND")
    assert over and all(observed_before[scope]["entry_count"] > 4 for scope in over)
    existing, rows = derive(passed, "PASS", settled, "READY", populations=exceeded)
    verdict = owner.property_completeness(existing + rows, exceeded["summary"])
    assert verdict["verdict"] == "INCOMPLETE_UNVERIFIED_READ_SCOPE" and verdict["unestablished_scopes"] == over
    # Drift is a consistent after-bookend whose rederived population differs from the before-bookend.
    hashed = next(scope for scope in sorted(scopes)
                  if any("sha256" in item for item in observed_before[scope]["entries"]))
    drifted_after = copy.deepcopy(observed_before)
    changed = next(item for item in drifted_after[hashed]["entries"] if "sha256" in item)
    changed["sha256"] = "0" * 64
    drifted_after[hashed]["digest"] = owner._digest([scopes[hashed], drifted_after[hashed]["entries"]])
    drift = populations(observed_before, drifted_after)
    assert drift["summary"]["scopes"][hashed]["status"] == "DRIFT_DURING_OCCURRENCE"
    existing, rows = derive(passed, "PASS", settled, "READY", populations=drift)
    assert owner.property_completeness(existing + rows, drift["summary"])["unestablished_scopes"] == [hashed]
    # Each bounded bookend is accepted only when its structure, digest, count and byte accounting
    # rederive from its own entries; a stale inner digest or count never reaches ESTABLISHED.
    def bookend_status(side, edit):
        evidence = copy.deepcopy(established["evidence"])
        edit(evidence["scopes"][hashed][side])
        raw = wg.canonical_json_v1(evidence) + b"\n"
        return owner.summarize_read_populations(json.loads(raw), hashlib.sha256(raw).hexdigest())

    def stale_entry(bookend):
        next(item for item in bookend["entries"] if "sha256" in item)["sha256"] = "0" * 64

    def stale_both(evidence_scope):
        for side in ("before", "after"):
            stale_entry(evidence_scope[side])

    def entry_count(bookend):
        bookend["entry_count"] += 1

    def byte_total(bookend):
        bookend["bytes"] += 1

    def dropped_entry(bookend):
        bookend["entries"].pop()

    def malformed_entry(bookend):
        bookend["entries"][0] = {"path": bookend["entries"][0]["path"]}

    def unbounded_with_entries(bookend):
        bookend["status"] = "EXCEEDED_BOUND"

    def array_status(bookend):
        bookend["status"] = ["BOUNDED"]

    def object_status(bookend):
        bookend["status"] = {"status": "BOUNDED"}

    for side in ("before", "after"):
        for edit in (stale_entry, entry_count, byte_total, dropped_entry, malformed_entry, unbounded_with_entries,
                     array_status, object_status):
            summary = bookend_status(side, edit)
            assert summary["scopes"][hashed] == {"status": "INCONSISTENT_BOOKEND", "digest": None,
                                                 "entry_count": None}, (side, edit.__name__, summary["scopes"][hashed])
            assert {item["status"] for scope, item in summary["scopes"].items() if scope != hashed} == {"ESTABLISHED"}
            existing, rows = derive(passed, "PASS", settled, "READY",
                                    populations={"summary": summary, "evidence": established["evidence"]})
            verdict = owner.property_completeness(existing + rows, summary)
            assert verdict["verdict"] != "COMPLETE" and verdict["unestablished_scopes"] == [hashed], verdict
    # A supported stop on both bookends keeps its own status; the same stop with a JSON array or object
    # status is an inconsistent bookend, never a TypeError.
    def stopped(evidence_scope, status):
        for side in ("before", "after"):
            evidence_scope[side] = {"status": status, "entries": [], "entry_count": None, "bytes": None, "digest": None}

    supported = copy.deepcopy(established["evidence"])
    stopped(supported["scopes"][hashed], "EXCEEDED_BOUND")
    assert owner.summarize_read_populations(supported, "0" * 64)["scopes"][hashed]["status"] == "EXCEEDED_BOUND"
    for status in (["EXCEEDED_BOUND"], {"status": "EXCEEDED_BOUND"}):
        malformed = copy.deepcopy(established["evidence"])
        stopped(malformed["scopes"][hashed], status)
        assert owner.summarize_read_populations(malformed, "0" * 64)["scopes"][hashed]["status"] == \
            "INCONSISTENT_BOOKEND", status
    # Malformed scope items and descriptors are classified, never raised; a malformed top level is refused.
    for shape, expected in ((lambda item: ["not", "an", "object"], "INCONSISTENT_BOOKEND"),
                            (lambda item: {k: v for k, v in item.items() if k != "after"}, "INCONSISTENT_BOOKEND"),
                            (lambda item: dict(item, descriptor=[item["descriptor"]]), "UNRECOGNIZED_SCOPE"),
                            (lambda item: dict(item, descriptor=dict(item["descriptor"], kind=7)), "UNRECOGNIZED_SCOPE")):
        malformed = copy.deepcopy(established["evidence"])
        malformed["scopes"][hashed] = shape(malformed["scopes"][hashed])
        summary = owner.summarize_read_populations(malformed, "0" * 64)
        assert summary["scopes"][hashed] == {"status": expected, "digest": None, "entry_count": None}, expected
        assert {item["status"] for scope, item in summary["scopes"].items() if scope != hashed} == {"ESTABLISHED"}
    for top in ([established["evidence"]], dict(established["evidence"], scopes=[])):
        with unittest.TestCase().assertRaisesRegex(ValueError, "read-population evidence"):
            owner.summarize_read_populations(top, "0" * 64)
    stale = copy.deepcopy(established["evidence"])
    stale_both(stale["scopes"][hashed])
    assert owner.summarize_read_populations(stale, "0" * 64)["scopes"][hashed]["status"] == "INCONSISTENT_BOOKEND"
    limits = copy.deepcopy(established["evidence"])
    limits["limits"]["max_entries"] += 1
    assert {item["status"] for item in owner.summarize_read_populations(limits, "0" * 64)["scopes"].values()} == {
        "INCONSISTENT_BOOKEND"}
    clean = copy.deepcopy(established["evidence"])
    assert owner.summarize_read_populations(clean, "0" * 64)["scopes"] == established["summary"]["scopes"]
    # Population semantics on a small checkout: ignored and untracked files the grep reads are included,
    # -R follows links inside the checkout, links resolving outside are refused, drift is observed.
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temporary:
        checkout = Path(temporary) / "checkout"
        (checkout / "skills/ignored").mkdir(parents=True)
        (checkout / "skills/a.md").write_text("tracked\n")
        (checkout / "skills/ignored/b.md").write_text("ignored\n")
        (checkout / "skills/untracked.md").write_text("untracked\n")
        (checkout / ".gitignore").write_text("skills/ignored/\n")
        (checkout / "top.sh").write_text("exit 0\n")
        (checkout / "skills/link.md").symlink_to("../top.sh")
        run_command(["git", "init", "-q", str(checkout)], check=True)
        run_command(["git", "add", ".gitignore", "skills/a.md", "top.sh"], cwd=checkout, check=True)
        tracked = run_command(["git", "ls-files"], cwd=checkout, capture_output=True, check=True).stdout.decode()
        assert "skills/ignored/b.md" not in tracked and "skills/untracked.md" not in tracked
        tree = owner._grep_reads('grep -R "x" -n skills >/dev/null || fail "y"')
        observed = owner.observe_read_population(checkout, tree)
        paths = {item["path"]: item["kind"] for item in observed["entries"]}
        assert observed["status"] == "BOUNDED" and paths == {
            "skills/a.md": "FILE", "skills/ignored/b.md": "FILE", "skills/untracked.md": "FILE",
            "skills/link.md": "SYMLINK_FILE"}
        unfollowed = dict(tree, dereference=False)
        assert "skills/link.md" not in {item["path"] for item in owner.observe_read_population(checkout, unfollowed)["entries"]}
        excluded = owner._grep_reads('grep -R "x" --exclude-dir=ignored --exclude=a.md -n skills || fail "y"')
        assert {item["path"] for item in owner.observe_read_population(checkout, excluded)["entries"]} == {
            "skills/untracked.md", "skills/link.md"}
        index = owner.observe_read_population(checkout, {"kind": "GIT_INDEX_QUERY", "argv": ["git", "ls-files", "*.sh"],
                                                         "worktree_read": "IS_FILE_THEN_READ_BYTES_FOLLOWING_SYMLINKS"})
        assert [item["path"] for item in index["entries"]] == ["top.sh"] and index["entries"][0]["blob"]
        missing = owner.observe_read_population(checkout, dict(tree, paths=["skills", "absent.md"]))
        assert missing["entries"][-1] == {"path": "absent.md", "kind": "MISSING"}
        (checkout / "skills/untracked.md").write_text("changed\n")
        assert owner.observe_read_population(checkout, tree)["digest"] != observed["digest"]
        (checkout / "skills/escape.md").symlink_to(Path(temporary) / "outside.md")
        (Path(temporary) / "outside.md").write_text("outside\n")
        assert owner.observe_read_population(checkout, tree)["status"] == "OUTSIDE_CHECKOUT"
        assert owner.observe_read_population(checkout, {"kind": "UNKNOWN"})["status"] == "UNRECOGNIZED_SCOPE"

    # Namespace-style failure: prelude PASS, node 27 FAIL, every later node UNSETTLED.
    statuses = ["PASS"] * 27 + ["FAIL"] + ["UNSETTLED"] * (len(names) - 28)
    existing, rows = derive(statuses, "FAIL", failed, "BLOCKED")
    by_id = {row["id"]: row for row in rows}
    exits = {row["node"]: row for row in rows if row["id"].startswith("node-exit:")}
    assert exits[names[27]]["outcome"] == "FAIL" and exits[names[27]]["observed_node_status"] == "FAIL"
    assert all(exits[name]["outcome"] == "UNVERIFIED" and exits[name]["observed_node_status"] == "UNSETTLED"
               for name in names[28:] if name in exits)
    assert all(exits[name]["outcome"] == "PASS" for name in names[1:27] if name in exits)
    assert not [row for row in rows if row["outcome"] == "PASS" and row["observed_node_status"] != "PASS"]
    join = by_id["terminal:settle-join"]
    assert join["outcome"] == "FAIL" and join["task_exit_code"] == 1 and join["successor"] == "BLOCKED"
    assert owner.property_completeness(existing + rows)["verdict"] == "INCOMPLETE_FAILED_ROWS"
    # A failed or interrupted composite keeps its own exit; unobserved members stay UNVERIFIED.
    for status in ("FAIL", "INTERRUPTED"):
        _, rows = derive([status] + ["UNSETTLED"] * (len(names) - 1), status, failed, "BLOCKED")
        by_id = {row["id"]: row for row in rows}
        assert by_id["composite-observation:PRELUDE"]["outcome"] == status
        assert by_id["terminal:settle-join"]["outcome"] == status
        assert all(row["outcome"] in ("UNVERIFIED", "INAPPLICABLE_NO_ARGUMENTS_SUPPLIED")
                   and row["composite"]["observed_exit"] == status
                   for row in rows if row["node"] == "PRELUDE" and "composite" in row)
        assert "PASS" not in {row["outcome"] for row in rows}
    # Legacy records settle no node: no row may pass, even for a passing process.
    existing, rows = derive(["UNSETTLED"] * len(names), "PASS", settled, "READY", command=legacy)
    assert "PASS" not in {row["outcome"] for row in existing + rows}
    assert {row["outcome"] for row in rows if row["id"].startswith(("node-exit:", "composite-observation:"))} == {"UNVERIFIED"}

    # Duplicates, incomplete classification and unsupported inputs are refused, not partially emitted.
    base, _ = derive(passed, "PASS", settled, "READY")
    with test.assertRaisesRegex(ValueError, "duplicated"):
        derive(passed, "PASS", settled, "READY", existing=base + base[-1:])
    with test.assertRaisesRegex(ValueError, "duplicate an obligation"):
        derive(passed, "PASS", settled, "READY", existing=base + [dict(base[-1], id="node-exit:" + names[-1])])
    overlap = owner.PRELUDE_OBLIGATIONS + (("overlap", (42,), "INLINE_GUARD", "NODE", ()),)
    with mock.patch.object(owner, "PRELUDE_OBLIGATIONS", overlap), test.assertRaisesRegex(ValueError, "classified twice"):
        derive(passed, "PASS", settled, "READY")
    with mock.patch.object(owner, "PRELUDE_OBLIGATIONS", owner.PRELUDE_OBLIGATIONS[1:]), \
            test.assertRaisesRegex(ValueError, "every prelude line exactly once"):
        derive(passed, "PASS", settled, "READY")
    with test.assertRaisesRegex(ValueError, "canonical route without registry arguments"):
        derive(passed, "PASS", settled, "READY", command=legacy + ["--release-identity"])
    unsupported = copy.deepcopy(graph)
    unsupported["registry_sha256"] = "e" * 64
    with test.assertRaisesRegex(ValueError, "exact supported registry"):
        derive(passed, "PASS", settled, "READY", mapping=unsupported, existing=base)
    drifted = copy.deepcopy(graph)
    drifted["nodes"][0]["source"] = drifted["nodes"][0]["source"].replace("for marker in", "for  marker in")
    with test.assertRaisesRegex(ValueError, "version prelude"):
        derive(passed, "PASS", settled, "READY", mapping=drifted, existing=base)
    with test.assertRaisesRegex(ValueError, "cover the mapping nodes"):
        derive(passed[:-1], "PASS", settled, "READY", existing=base)
    with test.assertRaisesRegex(ValueError, "unsupported grep guard"):
        owner._grep_reads('grep -R "x" -n "$dir" >/dev/null || fail "x"')
    assert owner.TASK_RECORD_SCOPES[3] == (
        "implementaudit.canonical-verifier-task.v3", "REGISTRY_CHECKER_AND_PRELUDE_VERSION_AND_FILES")
    assert owner.TASK_RECORD_SCOPES[4] == (
        "implementaudit.canonical-verifier-task.v4", "REGISTRY_ALL_NODES_AND_PRELUDE_OBLIGATIONS")


def canonical_task_acceptance(directory):
    root = directory / "candidate"
    for name in ("scripts/qualify-work-graph-verifier.py", "scripts/run-work-graph-verifier.sh",
                 "skills/implementaudit/scripts/compile-work-graph.py"):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    (root / "tests").mkdir()
    (root / "tests/sample.test.sh").write_text("exit 0\n")
    (root / "scripts/generate-readme-diagrams.sh").write_text("exit 0\n")
    run_command(["git", "init", "-q", str(root)], check=True)
    (root / "README.md").write_text("Canonical verifier acceptance fixture\n")
    run_command(["git", "add", "."], cwd=root, check=True)
    run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "commit", "-qm", "test input"], cwd=root, check=True)
    owner = canonical_task_interruption_case(root, directory / "observed-task")
    canonical_task_late_writer_case(root, directory / "late-writer" / "observed-task", owner)
    version_prelude_acceptance(owner)
    all_obligation_acceptance(owner, directory / "obligation-read-population")
    refused = directory / "unsupported-version-prelude"
    with unittest.TestCase().assertRaisesRegex(ValueError, "version prelude"):
        owner.run_task("dag", refused, include_version_prelude=True)
    assert not refused.exists()
    with unittest.TestCase().assertRaisesRegex(ValueError, "requires version-prelude and required-file"):
        owner.run_task("dag", refused, include_all_obligations=True)
    with unittest.TestCase().assertRaisesRegex(ValueError, "version prelude"):
        owner.run_task("dag", refused, include_version_prelude=True, include_required_files=True,
                       include_all_obligations=True)
    assert not refused.exists()
    # V02: the actual passed canonical checker node owns its ordered property rows.
    shutil.copy2(ROOT / "scripts/check-validation-registry.sh", root / "scripts/check-validation-registry.sh")
    workflow = root / ".github/workflows/validate.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("jobs:\n  package:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: bash scripts/verify-package.sh\n")
    (root / "scripts/verify-package.sh").write_text(
        "set -euo pipefail\nbash scripts/generate-readme-diagrams.sh --check\n"
        "bash scripts/check-validation-registry.sh\nbash tests/sample.test.sh\n"
        "git diff --check\nprintf 'verify-package: ok\\n'\n"
    )
    with mock.patch.dict(os.environ, {"PATH": str(directory / "tools") + os.pathsep + os.environ["PATH"]}):
        record = owner.run_task("dag", directory / "observed-properties")
    assert record["result"]["status"] == "PASS"
    properties = record["properties"]
    assert [row["id"] for row in properties] == [
        "registry_nonempty", "fixed_python_runner_image", "registry_once",
        "canonical_route_exactly_once", "no_direct_ci_test_dispatch",
    ]
    assert properties[1]["outcome"] == "INAPPLICABLE"
    assert all(row["outcome"] == "PASS" for row in properties if row["id"] != "fixed_python_runner_image")
    assert all(row["dispatch_id"] == record["issue"]["dispatch_id"] for row in properties)

    legacy_dir = directory / "legacy-properties"
    dag_dir = directory / "observed-properties"
    with mock.patch.dict(os.environ, {"PATH": str(directory / "tools") + os.pathsep + os.environ["PATH"]}):
        owner.run_task("legacy", legacy_dir)
    retained = dag_dir / "task-result.json"
    exact = retained.read_bytes()
    invalid_properties = {
        "missing": properties[:-1],
        "duplicate": properties + properties[-1:],
        "unknown": properties[:-1] + [dict(properties[-1], id="unknown")],
        "reordered": list(reversed(properties)),
        "stale": [dict(properties[0], dispatch_id="stale")] + properties[1:],
        "falsely-settled": properties[:1] + [dict(properties[1], outcome="PASS")] + properties[2:],
    }
    try:
        for case, rows in invalid_properties.items():
            retained.write_text(json.dumps(dict(record, properties=rows)) + "\n")
            comparison = directory / (case + "-property")
            try:
                owner.compare_tasks(legacy_dir, dag_dir, comparison)
            except ValueError as error:
                assert "retained capture does not match" in str(error)
            else:
                raise AssertionError(f"accepted {case} canonical checker properties")
            assert not comparison.exists()
    finally:
        retained.write_bytes(exact)
    assert owner.compare_tasks(legacy_dir, dag_dir, directory / "exact-properties") == 0


    workflow.write_text(workflow.read_text() + "      - run: bash scripts/verify-package.sh\n")
    with mock.patch.dict(os.environ, {"PATH": str(directory / "tools") + os.pathsep + os.environ["PATH"]}):
        failed = owner.run_task("dag", directory / "refused-properties")
    assert failed["result"]["status"] == "FAIL" and failed["successor"] == "BLOCKED"
    assert all(row["outcome"] == "UNVERIFIED" for row in failed["properties"])


def portal_receiving_cases(directory, captured, *, disposable=False):
    """Reseal malformed declarations from an intact real portal capture.

    The producer's original helper bytes stay in the request and retained
    source. This exercises the current receiving implementation; it does not
    claim a fresh producer execution or authenticate a resealed issuer.
    """
    directory.mkdir()
    output = captured if disposable else directory / "capture"
    if not disposable:
        shutil.copytree(captured, output)
    helper = ROOT / "scripts/portal-event-capture.py"
    helper_source = helper.read_bytes()
    (directory / "receiving-helper.py").write_bytes(helper_source)
    spec = importlib.util.spec_from_file_location("portal_receiving_owner", helper)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    events = output / "portal-events"
    originals = {p: p.read_bytes() for p in output.rglob("*.json")}
    original = json.loads(originals[output / "result.json"])
    probe_source = """import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('portal_receiving_owner', sys.argv[1])
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
try:
    output = Path(sys.argv[2])
    declared = owner.load(output / 'result.json')
    received = owner.verify(output / 'portal-events', declared['portal_events']['request'],
                            require_complete=declared['exit'] == 0)
    if owner.encode(received) != owner.encode(declared['portal_events']):
        raise owner.CaptureError('portal handoff differs from the resealed declaration')
    print(json.dumps(dict(complete=received['complete'], coverage=received['coverage']), sort_keys=True))
except (OSError, ValueError, KeyError, TypeError) as error:
    print(type(error).__name__ + ': ' + str(error), file=sys.stderr)
    raise SystemExit(2)
"""
    def receive():
        return run_command([sys.executable, "-B", "-c", probe_source, str(helper), str(output)],
                           cwd=directory, capture_output=True, timeout=30)
    positive = receive()
    assert positive.returncode == 0, ("intact historical portal capture", positive.stdout, positive.stderr)
    assert json.loads(positive.stdout)["complete"] is True

    def reseal(index, mutate):
        event = events / ("event-%04d" % index)
        value = json.loads((event / "event.json").read_bytes())
        mutate(value)
        (event / "invocation.json").write_bytes(engine.encode(value["invocation"]))
        (event / "runtime.json").write_bytes(engine.encode(value["runtime"]))
        (event / "event.json").write_bytes(engine.encode(value))
        result, previous = copy.deepcopy(original), None
        for name in result["portal_events"]["events"]:
            path = events / name / "event.json"
            record = json.loads(path.read_bytes())
            record["previous_event_sha256"] = previous
            data = engine.encode(record)
            path.write_bytes(data)
            previous = hashlib.sha256(data).hexdigest()
            result["portal_events"]["events"][name] = previous
        (output / "result.json").write_bytes(engine.encode(result))

    def source_change(change):
        def mutate(event):
            change(event["invocation"]["source_context"])
            event["source_after"] = copy.deepcopy(event["invocation"]["source_context"])
        return mutate
    def omit_context(event):
        event["invocation"]["source_context"] = {"root": event["invocation"]["source_root"]}
        event["source_after"] = copy.deepcopy(event["invocation"]["source_context"])
    def omit_runtime(event):
        event["runtime"]["runtime"] = None
        event["runtime"]["actual_environment_sha256"] = "not-a-digest"
    def runtime_change(change):
        return lambda event: change(event["runtime"]["runtime"])
    def stamp_change(change):
        def mutate(event):
            change(event["input_stamps"])
            event["after_stamps"] = copy.deepcopy(event["input_stamps"])
        return mutate
    def declared_change(field, value):
        return source_change(lambda context: context["declared_files"]["package/implementaudit-package.json"].update({field: value}))
    def oversized_declared(context):
        for member in context["declared_files"].values():
            member["bytes"] = engine.LIMITS["file_bytes"]
    def wrong_portal_member(context):
        context["portal"]["."]["members"].remove("site.json")

    cases = [
        ("omitted declared source population", 0, omit_context),
        ("omitted runtime and invalid environment digest", 0, omit_runtime),
        ("zeroed identity stamps contradict artifact", 1,
         stamp_change(lambda stamps: stamps.update({name: [0] * 6 for name in stamps}))),
        ("missing source coverage", 0, source_change(lambda context: context.pop("coverage"))),
        ("foreign source observation field", 0, source_change(lambda context: context.update(foreign=True))),
        ("empty source portal population", 0, source_change(lambda context: context.update(portal={}))),
        ("empty declared-file population", 0, source_change(lambda context: context.update(declared_files={}))),
        ("missing required package source observation", 0,
         source_change(lambda context: context["declared_files"].pop("package/implementaudit-package.json"))),
        ("contradictory source directory membership", 0, source_change(wrong_portal_member)),
        ("unsupported source member kind", 0,
         source_change(lambda context: context["portal"]["site.json"].update(kind="SYMLINK"))),
        ("invalid declared source digest", 0, declared_change("sha256", "not-a-digest")),
        ("boolean declared source byte count", 0, declared_change("bytes", True)),
        ("negative declared source byte count", 0, declared_change("bytes", -1)),
        ("oversized declared source member", 0, declared_change("bytes", engine.LIMITS["file_bytes"] + 1)),
        ("oversized declared source aggregate", 0, source_change(oversized_declared)),
        ("foreign runtime observation field", 0, runtime_change(lambda runtime: runtime.update(foreign=True))),
        ("relative runtime executable", 0, runtime_change(lambda runtime: runtime.update(executable="python"))),
        ("missing runtime version", 0, runtime_change(lambda runtime: runtime.update(version=None))),
        ("missing runtime implementation", 0, runtime_change(lambda runtime: runtime.update(implementation=""))),
        ("invalid runtime flags", 0, runtime_change(lambda runtime: runtime.update(flags=[None]))),
        ("invalid runtime source environment digest", 0,
         runtime_change(lambda runtime: runtime.update(environment_sha256="not-a-digest"))),
        ("invalid actual child environment digest", 0,
         lambda event: event["runtime"].update(actual_environment_sha256="not-a-digest")),
        ("invalid runtime executable digest", 0,
         runtime_change(lambda runtime: runtime["observation"].update(sha256="not-a-digest"))),
        ("boolean runtime executable mode", 0,
         runtime_change(lambda runtime: runtime["observation"].update(mode=True))),
        ("oversized runtime executable observation", 0,
         runtime_change(lambda runtime: runtime["observation"].update(bytes=engine.LIMITS["runtime_bytes"] + 1))),
        ("checker stamp has unsupported kind", 1,
         stamp_change(lambda stamps: stamps["index.html"].__setitem__(2, 0o120644))),
        ("checker stamp disagrees with retained mode", 1,
         stamp_change(lambda stamps: stamps["index.html"].__setitem__(2, stamps["index.html"][2] ^ 0o100))),
        ("checker stamp disagrees with retained byte count", 1,
         stamp_change(lambda stamps: stamps["index.html"].__setitem__(3, stamps["index.html"][3] + 1))),
        ("checker stamp has negative inode", 1,
         stamp_change(lambda stamps: stamps["index.html"].__setitem__(1, -1))),
        ("checker stamp timestamp exceeds integer bound", 1,
         stamp_change(lambda stamps: stamps["index.html"].__setitem__(4, 2 ** 80))),
    ]
    results = []
    for label, index, mutate in cases:
        try:
            reseal(index, mutate)
            observed = receive()
            results.append(dict(control=label, exit=observed.returncode,
                                stdout=observed.stdout.decode(), stderr=observed.stderr.decode()))
        finally:
            for path, data in originals.items():
                path.write_bytes(data)
    restored = receive()
    assert restored.returncode == 0, ("restored receiving fixture", restored.stdout, restored.stderr)
    assert helper.read_bytes() == helper_source, "receiving owner changed during heldouts"
    report = dict(original_capture=str(captured), original_complete=True, fresh_execution=False,
                  producer_helper=original["portal_events"]["request"]["sources"]["scripts/portal-event-capture.py"],
                  receiving_helper_sha256=hashlib.sha256(helper_source).hexdigest(), controls=results,
                  restored_complete=True, authority="NONE")
    (directory / "receiving-controls.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    assert all(row["exit"] == 2 for row in results), [row for row in results if row["exit"] != 2]


def packed_portal_integrity_cases(first_event, changed_file, refused):
    event_path = first_event / "event.json"
    page = first_event / "artifact/index.html"
    packed = page.read_bytes()
    original = gzip.decompress(packed)
    changed = original.replace(b"</title>", b"</Title>", 1)
    assert len(changed) == len(original) and changed != original
    encoded = gzip.compress(changed, compresslevel=1, mtime=0)
    event = json.loads(event_path.read_bytes())
    event["stored_artifact_bytes"] += len(encoded) - len(packed)
    with changed_file(page, encoded), changed_file(event_path, json.dumps(event).encode()):
        refused("validly packed changed logical artifact", b"missing/extra/corrupt portal artifact bytes or modes")
    for variant in (b"", packed[:-1], packed + gzip.compress(b""), packed + b"\0"):
        with changed_file(page, variant):
            refused("malformed or extra packed artifact frame", b"invalid packed portal artifact member")


def portal_event_diagnostic_cases(first_event, changed_file, refused):
    event_path = first_event / "event.json"
    original = json.loads(event_path.read_bytes())
    for field, value, diagnostic in (
        ("ordinal", 1, b"inconsistent slot order or operation"),
        ("previous_event_sha256", "0" * 64, b"inconsistent event digest chain"),
        ("source_after", {}, b"source observations differ across the invocation"),
        ("capture_status", "RUNTIME_OBSERVATION_DRIFT", b"RUNTIME_OBSERVATION_DRIFT (original exit 0)"),
    ):
        candidate = json.dumps(dict(original, **{field: value})).encode()
        with changed_file(event_path, candidate):
            refused("event diagnostic for " + field, diagnostic)
    timed_out = dict(original, exit=-9, status="INTERRUPTED", capture_status="INVOCATION_TIMEOUT", timed_out=True)
    with changed_file(event_path, json.dumps(timed_out).encode()), changed_file(first_event / "exit-code.txt", b"-9\n"):
        refused("timeout retains original exit", b"child timeout or invalid timeout declaration (original exit -9)")
    with changed_file(first_event / "exit-code.txt", b"7\n"):
        refused("changed original exit diagnostic", b"inconsistent retained exit-code.txt")


def portal_capture_cases(directory):
    """Actual registered portal test, including its temporary copied sources.

    This is a finite registry, not a full-canonical equivalence run. Losing an
    earlier generation, accepting a mutated checker input, or flattening an
    expected checker failure must fail the actual retained-record consumer.
    """
    root = directory / "portal-root"
    root.mkdir()
    for raw in subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).split(b"\0"):
        if not raw:
            continue
        name = os.fsdecode(raw)
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    # The new repo-only helper can be untracked while this RED is developed.
    helper = ROOT / "scripts/portal-event-capture.py"
    if helper.exists():
        shutil.copy2(helper, root / "scripts" / helper.name)
    (root / "scripts/generate-readme-diagrams.sh").write_text("#!/bin/bash\nexit 0\n")
    (root / "scripts/verify-package.sh").write_text(
        "#!/bin/bash\nset -euo pipefail\n"
        "bash scripts/generate-readme-diagrams.sh --check\n"
        "bash tests/docs-portal.test.sh\n"
        "git diff --check\nprintf 'verify-package: ok\\n'\n")
    for argv in (["git", "init", "-q"], ["git", "add", "."],
                 ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                  "-c", "commit.gpgsign=false", "commit", "-qm", "finite actual portal invocation fixture"]):
        run_command(argv, cwd=root, check=True)
    output = directory / "portal-capture"
    environment = dict(os.environ)
    environment.pop("IMPLEMENTAUDIT_PORTAL_CAPTURE", None)
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                           "dag", str(output), "--capture-portal-events"], cwd=root,
                          capture_output=True, env=environment)
    assert process.returncode == 0, ("portal capture", process.stdout, process.stderr)
    record = json.loads((output / "result.json").read_bytes())
    assert record["schema"] == "implementaudit.verifier-run.v4"
    portal = record["portal_events"]
    assert portal["complete"] and portal["coverage"] == "FINITE_PORTAL_INVOCATIONS_COMPLETE"
    assert portal["request"]["profile"] == "DOCS_PORTAL_TEST_V12"
    assert len(portal["events"]) == 49
    events = [json.loads((output / "portal-events" / name / "event.json").read_bytes())
              for name in portal["events"]]
    packed_files = (path for name in portal["events"]
                    for path in (output / "portal-events" / name / "artifact").rglob("*") if path.is_file())
    stored = sum(path.stat().st_size for path in packed_files)
    assert stored == sum(e["stored_artifact_bytes"] for e in events)
    assert 0 < stored <= portal["request"]["limits"]["session_bytes"]
    assert sum(e["operation"] == "BUILD" for e in events) == 17
    assert sum(e["operation"] == "CHECK" and e["exit"] == 1 for e in events) == 25
    assert all(e["status"] == ("SUCCESS" if e["exit"] == 0 else "FAILURE") for e in events)
    repeated = [e for e in events if e["operation"] == "BUILD" and e["exit"] == 0
                and e["invocation"]["artifact_path"].endswith("/portal-custody")]
    assert len(repeated) == 2 and repeated[0]["generation"] != repeated[1]["generation"]
    assert repeated[0]["artifact"] != repeated[1]["artifact"]
    assert not Path(repeated[0]["invocation"]["artifact_path"]).exists()
    # The first producer's original result remains the same evidence through
    # all three altered consumer inputs; no producer is rerun between them.
    first_producer_result = {key: events[40][key] for key in ("stdout", "stderr", "exit")}
    assert first_producer_result["exit"] == 0
    checked = observer_probe(root, "q.verified_record(Path(sys.argv[2]))", output)
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    assert events[41]["consumed_generation"] == events[40]["generation"]
    assert events[46]["consumed_generation"] == events[45]["generation"]
    assert all(events[i]["consumed_generation"] is None for i in (42, 43, 44))
    assert [events[i]["exit"] for i in range(40, 47)] == [0, 0, 1, 1, 0, 0, 0]
    assert events[44]["artifact"] != events[40]["artifact"]
    assert events[39]["artifact"] is None  # Unsafe --out . never snapshots the repository.
    assert all(e["artifact"] is None for e in events if e["operation"] == "BUILD" and e["exit"] != 0)

    controls = []
    def refused(label, diagnostic=None):
        actual = observer_probe(root, "q.verified_record(Path(sys.argv[2]))", output)
        assert actual.returncode == 2, (label, actual.stdout, actual.stderr)
        if diagnostic is not None:
            assert diagnostic in actual.stderr, (label, actual.stderr)
        controls.append(dict(control=label, exit=actual.returncode, diagnostic=actual.stderr.decode()))

    @contextmanager
    def changed_file(path, data):
        before = path.read_bytes()
        path.write_bytes(data)
        try:
            yield
        finally:
            path.write_bytes(before)

    event_root = output / "portal-events"
    first_event = event_root / "event-0000"
    artifact = first_event / "artifact"
    page = artifact / "index.html"
    for label, relative in (("missing generation metadata", "docs-metadata.json"),
                            ("missing original generated page", "index.html")):
        original = artifact / relative
        backup = directory / "held-portal-member"
        original.rename(backup)
        try:
            refused(label)
        finally:
            backup.rename(original)
    packed_portal_integrity_cases(first_event, changed_file, refused)
    portal_event_diagnostic_cases(first_event, changed_file, refused)
    extra = artifact / "foreign.txt"
    extra.write_text("not part of this generation\n")
    try:
        refused("extra artifact member")
    finally:
        extra.unlink()
    mode = page.stat().st_mode & 0o7777
    page.chmod(mode ^ 0o100)
    try:
        refused("changed artifact mode")
    finally:
        page.chmod(mode)
    backup = directory / "held-portal-member"
    page.rename(backup)
    for kind in ("symlink", "fifo"):
        if kind == "symlink":
            page.symlink_to(backup)
        else:
            os.mkfifo(page)
        try:
            refused("unsupported artifact " + kind)
        finally:
            page.unlink()
    backup.rename(page)
    last = event_root / "event-0048"
    backup = directory / "held-portal-event"
    last.rename(backup)
    try:
        refused("missing final actual checker event")
        # Resealing the declared surviving set still cannot omit a required slot.
        modified = copy.deepcopy(record)
        modified["portal_events"]["events"].pop("event-0048")
        returned = json.loads((event_root / "node-return.json").read_bytes())
        returned["events"].pop()
        with changed_file(output / "result.json", json.dumps(modified).encode()):
            with changed_file(event_root / "node-return.json", json.dumps(returned).encode()):
                refused("omitted required event in resealed declared population")
    finally:
        backup.rename(last)
    duplicate = event_root / "event-0049"
    shutil.copytree(first_event, duplicate)
    try:
        refused("duplicate extra portal event")
    finally:
        shutil.rmtree(duplicate)
    first_event.rename(backup)
    (event_root / "event-0001").rename(first_event)
    backup.rename(event_root / "event-0001")
    try:
        refused("reordered portal events")
    finally:
        first_event.rename(backup)
        (event_root / "event-0001").rename(first_event)
        backup.rename(event_root / "event-0001")
    for label, mutate in (
        ("false successful checker status", lambda e: e.update(status="SUCCESS")),
        ("foreign run binding", lambda e: e["invocation"].update(run_id="0" * 32)),
        ("foreign source root", lambda e: e["invocation"].update(source_root="/foreign")),
        ("false generation link", lambda e: e.update(consumed_generation=events[40]["generation"])),
        ("changed checker input window", lambda e: e["after_stamps"].pop("index.html")),
    ):
        path = event_root / "event-0042/event.json"
        altered = json.loads(path.read_bytes())
        mutate(altered)
        with changed_file(path, json.dumps(altered).encode()):
            refused(label)
    with changed_file(first_event / "stdout.log", b"manufactured producer output\n"):
        refused("changed original raw producer result")
    with changed_file(first_event / "exit-code.txt", b"7\n"):
        refused("changed durable actual producer exit")
    with changed_file(event_root / "loaded/build-docs-portal.py", b"stale producer\n"):
        refused("stale retained producer source")
    for name in ("node.json", "fixture.json", "nested.json", "node-return.json"):
        path = event_root / name
        altered = json.loads(path.read_bytes())
        altered["foreign_field"] = "not part of the observed lifecycle"
        with changed_file(path, json.dumps(altered).encode()):
            refused("foreign lifecycle record field: " + name)
    with changed_file(event_root / "lock", b"foreign lock bytes\n"):
        refused("foreign retained lock bytes")
    result_path = output / "result.json"
    altered = copy.deepcopy(record)
    altered["portal_events"]["request"]["source_root"] = "/foreign"
    with changed_file(result_path, json.dumps(altered).encode()):
        refused("foreign qualifier source context")
    # Both genuine earlier same-path generations must remain independently bound.
    left = event_root / "event-0002/artifact"
    right = event_root / "event-0003/artifact"
    left.rename(backup)
    right.rename(left)
    backup.rename(right)
    try:
        refused("swapped earlier generation at the same path")
    finally:
        left.rename(backup)
        right.rename(left)
        backup.rename(right)
    (directory / "portal-integrity-controls.json").write_text(json.dumps(controls, indent=2) + "\n")
    checked = observer_probe(root, "q.verified_record(Path(sys.argv[2]))", output)
    assert checked.returncode == 0, ("restored complete capture", checked.stderr)
    portal_receiving_cases(directory / "portal-receiving", output, disposable=True)

    # With capture disabled, the actual registered test preserves its raw result.
    off = directory / "portal-capture-off"
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "dag", str(off)],
                          cwd=root, capture_output=True, env=environment)
    assert process.returncode == 0, (process.stdout, process.stderr)
    assert json.loads((off / "result.json").read_bytes())["schema"] == "implementaudit.verifier-run.v2"
    assert not (off / "portal-events").exists()
    for name in ("stdout.log", "stderr.log", "exit-code.txt"):
        assert (off / name).read_bytes() == (output / name).read_bytes(), ("capture-off raw compatibility", name)

    # Real concurrent input mutation, scheduled at the actual child's runtime
    # observation. An inert comment keeps the checker oracle successful, while
    # the original input custody must refuse the changed consumption window.
    drift = directory / "portal-input-drift"
    outcome = []
    def mutate_live_input():
        event = drift / "portal-events/event-0001"
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            if (event / "runtime.json").exists():
                inv = json.loads((event / "invocation.json").read_bytes())
                target = Path(inv["artifact_path"]) / "index.html"
                with target.open("ab") as stream:
                    stream.write(b"\n<!-- mutation during actual checker consumption -->\n")
                outcome.append("mutated")
                return
            time.sleep(0.001)
        outcome.append("not observed")
    worker = threading.Thread(target=mutate_live_input)
    worker.start()
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "dag", str(drift),
                           "--capture-portal-events"], cwd=root, capture_output=True, env=environment)
    worker.join()
    assert outcome == ["mutated"] and process.returncode == 2, (outcome, process.stdout, process.stderr)
    event = drift / "portal-events/event-0001"
    actual = json.loads((event / "event.json").read_bytes())
    assert actual["capture_status"] == "CHECKER_INPUT_DRIFT" and actual["exit"] == 0
    assert (event / "exit-code.txt").read_bytes() == b"0\n"
    assert b"check-docs-portal: ok" in (event / "stdout.log").read_bytes()
    assert not (drift / "result.json").exists()

    # Unsupported source and inherited capture requests refuse before dispatch.
    for relative in ("scripts/build-docs-portal.py", "scripts/check-docs-portal.py", "tests/docs-portal.test.sh",
                     "scripts/verify-docs-portal.sh", "scripts/check-public-claim-boundaries.sh",
                     "scripts/check-evolved-programme-docs.py", "tests/claim-boundary-source-license-cases.py"):
        producer = root / relative
        with changed_file(producer, producer.read_bytes() + b"\n# unreviewed source successor\n"):
            bad = directory / ("portal-stale-" + producer.name)
            process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "dag", str(bad),
                                   "--capture-portal-events"], cwd=root, capture_output=True, env=environment)
            assert process.returncode == 2 and not (bad / "exit-code.txt").exists()
            assert f"unsupported portal source contract: {relative}".encode() in process.stderr
    # The newly invoked helper must be acquired before the registered node runs.
    missing_helper = root / "tests/claim-boundary-source-license-cases.py"
    saved_helper = root / "claim-boundary-source-license-cases.py.unavailable"
    missing_helper.rename(saved_helper)
    try:
        bad = directory / "portal-missing-source-license-helper"
        process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "dag", str(bad),
                               "--capture-portal-events"], cwd=root, capture_output=True, env=environment)
        assert process.returncode == 2 and not (bad / "exit-code.txt").exists()
        assert missing_helper.name.encode() in process.stderr
    finally:
        saved_helper.rename(missing_helper)
    bad = directory / "portal-ambiguous-request"
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "dag", str(bad),
                           "--capture-portal-events"], cwd=root, capture_output=True,
                          env=dict(environment, IMPLEMENTAUDIT_PORTAL_CAPTURE=""))
    assert process.returncode == 2 and b"ambiguous inherited" in process.stderr

    oversized = directory / "portal-oversized-artifact"
    oversized.mkdir()
    with (oversized / "oversized.bin").open("wb") as stream:
        stream.truncate(16 * 1024 * 1024 + 1)
    process = observer_probe(root, "try:\n    q.portal_engine().tree(Path(sys.argv[2]))\nexcept ValueError as exc:\n    raise q.WG.WorkGraphError(str(exc))", oversized)
    assert process.returncode == 2 and b"byte limit" in process.stderr


def compare_capture(root, left, right, output):
    return run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "compare",
                        str(left), str(right), str(output)], cwd=root, capture_output=True)


def extended_capture_cases(directory):
    """Actual v3 input/output observation; early fixtures never run a builder.

    Removing a retained material file must make the real record consumer
    refuse while the original process streams and durable exit stay intact.
    The incomplete canary is written before the pinned producer, then exit 7
    prevents that producer from running. It is never a successful release.
    """
    root = directory / "extended-root"
    for name in ("scripts/qualify-work-graph-verifier.py", "scripts/run-work-graph-verifier.sh",
                 "skills/implementaudit/scripts/compile-work-graph.py",
                 "tests/reproducible-release-asset.test.sh"):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    (root / "scripts/generate-readme-diagrams.sh").write_text("#!/bin/bash\nexit 0\n")
    (root / "tests/sample.test.sh").write_text("#!/bin/bash\ncat\n")
    registry_path = root / "scripts/verify-package.sh"
    prelude = '#!/usr/bin/env bash\nset -euo pipefail\n'
    end = "git diff --check\n\nprintf 'verify-package: ok\\n'\n"
    producer_tail = ('bash scripts/generate-readme-diagrams.sh --check\n'
                     'bash tests/reproducible-release-asset.test.sh\n' + end)
    registry = (prelude + 'printf "partial fixture\\n"\n'
                'if [ -n "${REPRO_RETAINED_ASSET_A:-}" ]; then\n'
                '  printf "incomplete observer canary\\n" > "$REPRO_RETAINED_ASSET_A"\n'
                'fi\nexit 7\n' + producer_tail)
    registry_path.write_text(registry)
    run_command(["git", "init", "-q", str(root)], check=True)
    run_command(["git", "add", "."], cwd=root, check=True)
    run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "constructed extended capture"], cwd=root, check=True)

    def observed(output, mode, flags, expected, environment=None):
        process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                               mode, str(output), *flags], cwd=root, capture_output=True,
                              **({"env": environment} if environment is not None else {}))
        assert process.returncode == expected, ("extended capture outcome", process.stdout, process.stderr)
        record = json.loads((output / "result.json").read_bytes())
        assert record["exit"] == expected
        return record

    default = observed(directory / "extended-default-v2", "legacy", [], 7)
    assert default["schema"] == "implementaudit.verifier-run.v2"
    original_output = directory / "repro-original-capture"
    record = observed(original_output, "legacy", ["--retain-repro-assets"], 7)
    assert record["schema"] == "implementaudit.verifier-run.v3"
    artifact = record["repro_artifacts"]
    assert not artifact["complete"] and artifact["coverage"] == "UNQUALIFIED_INCOMPLETE_OR_FAILED_PROCESS"
    assert len(artifact["files"]) == 6
    assert artifact["files"]["ASSET_A"]["observation"]["kind"] == "FILE"
    assert all(v["observation"]["kind"] == "MISSING" for k, v in artifact["files"].items() if k != "ASSET_A")
    assert record["stdin"] is None
    original_env = record["child_environment"]
    assert original_env["actual_environment_sha256"] == record["environment"]["inherited_environment_sha256"]
    assert len(original_env["overrides"]) == 6
    legacy = directory / "repro-restored-legacy"
    original_output.rename(legacy)
    dag_record = observed(original_output, "dag", ["--retain-repro-assets"], 7)
    assert all(n["status"] == "UNSETTLED" for n in dag_record["nodes"][1:])
    compared = directory / "repro-partial-comparison.json"
    process = compare_capture(root, legacy, original_output, compared)
    assert process.returncode == 0, (process.stdout, process.stderr)
    comparison = json.loads(compared.read_bytes())
    assert comparison["checks"]["same_declared_repro_artifacts"]
    assert comparison["checks"]["same_child_environment"]
    assert comparison["repro_artifact_coverage"] == ["UNQUALIFIED_INCOMPLETE_OR_FAILED_PROCESS"] * 2

    for name in ("missing", "changed", "mode", "role", "producer", "source-commit", "environment",
                 "environment-file", "environment-path", "command", "downgrade"):
        bad = directory / ("bad-repro-" + name)
        shutil.copytree(original_output, bad)
        changed = json.loads((bad / "result.json").read_bytes())
        member = bad / changed["repro_artifacts"]["files"]["ASSET_A"]["relative_path"]
        if name == "missing":
            member.unlink()
        elif name == "changed":
            member.write_bytes(b"different material output\n")
        elif name == "mode":
            member.chmod((member.stat().st_mode & 0o7777) ^ 0o020)
        elif name == "role":
            files = changed["repro_artifacts"]["files"]
            files["ASSET_A"], files["ASSET_B"] = files["ASSET_B"], files["ASSET_A"]
        elif name == "producer":
            changed["repro_artifacts"]["producer"]["sha256"] = "0" * 64
        elif name == "source-commit":
            changed["repro_artifacts"]["producer"]["source_commit"] = "0" * 40
        elif name == "environment":
            changed["child_environment"]["actual_environment_sha256"] = "0" * 64
        elif name == "environment-file":
            (bad / "child-environment.json").unlink()
        elif name == "environment-path":
            changed["child_environment"]["overrides"]["REPRO_RETAINED_ASSET_A"] += ".foreign"
        elif name == "command":
            changed["actual_argv"].append("--foreign")
        else:
            changed["schema"] = "implementaudit.verifier-run.v2"
        (bad / "result.json").write_text(json.dumps(changed) + "\n")
        checked = compare_capture(root, legacy, bad, directory / ("repro-refusal-" + name + ".json"))
        assert checked.returncode == 2, (name, checked.stdout, checked.stderr)
        assert (bad / "exit-code.txt").read_bytes() == b"7\n"

    keys = ["REPRO_RETAINED_" + name for name in artifact["files"]] + ["REPRO_SOURCE_REF"]
    for index, key in enumerate(keys):
        output = directory / ("repro-override-" + str(index))
        process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                               "legacy", str(output), "--retain-repro-assets"], cwd=root, capture_output=True,
                              env=dict(os.environ, **{key: ""}))
        assert process.returncode == 2 and b"override" in process.stderr
        assert not (output / "exit-code.txt").exists()
    producer = root / "tests/reproducible-release-asset.test.sh"
    producer_bytes = producer.read_bytes()
    for name in ("producer", "arguments"):
        output = directory / ("repro-preflight-" + name)
        if name == "producer":
            producer.write_bytes(producer_bytes + b"\n# changed producer\n")
        else:
            registry_path.write_text(registry.replace('bash tests/reproducible-release-asset.test.sh\n',
                                                     'bash tests/reproducible-release-asset.test.sh --foreign\n'))
        try:
            process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                                   "legacy", str(output), "--retain-repro-assets"], cwd=root, capture_output=True)
            assert process.returncode == 2 and b"repro" in process.stderr
            assert not (output / "exit-code.txt").exists()
        finally:
            producer.write_bytes(producer_bytes)
            registry_path.write_text(registry)

    # A real Bash script receives the exact retained bytes through the runner.
    registry_path.write_text(prelude + 'bash scripts/generate-readme-diagrams.sh --check\n'
                             'bash tests/sample.test.sh\n' + end)
    payload = b"retained stdin\nNUL=\0 and final bytes\n"
    input_file = directory / "explicit-input.bin"
    input_file.write_bytes(payload)
    stdin_output = directory / "stdin-original-capture"
    file_record = observed(stdin_output, "legacy", ["--stdin-file", str(input_file)], 0)
    assert file_record["repro_artifacts"] is None
    assert (stdin_output / "stdin.bin").read_bytes() == payload
    assert (stdin_output / "stdout.log").read_bytes() == payload + b"verify-package: ok\n"
    stdin_legacy = directory / "stdin-restored-legacy"
    stdin_output.rename(stdin_legacy)
    observed(stdin_output, "dag", ["--stdin-file", str(input_file)], 0)
    process = compare_capture(root, stdin_legacy, stdin_output, directory / "stdin-comparison.json")
    assert process.returncode == 0, (process.stdout, process.stderr)
    for name in ("missing", "changed", "symlink", "declaration", "size-bool"):
        bad = directory / ("bad-stdin-" + name)
        shutil.copytree(stdin_output, bad)
        changed = json.loads((bad / "result.json").read_bytes())
        if name == "missing":
            (bad / "stdin.bin").unlink()
        elif name == "changed":
            (bad / "stdin.bin").write_bytes(b"changed retained input\n")
        elif name == "symlink":
            (bad / "stdin.bin").unlink()
            (bad / "stdin.bin").symlink_to(input_file)
        elif name == "declaration":
            changed["stdin"]["declared_path"] += ".foreign"
        else:
            changed["stdin"]["bytes"] = True
        (bad / "result.json").write_text(json.dumps(changed) + "\n")
        process = compare_capture(root, stdin_legacy, bad, directory / ("stdin-refusal-" + name + ".json"))
        assert process.returncode == 2, (name, process.stdout, process.stderr)
    empty_output = directory / "empty-stdin"
    empty = observed(empty_output, "dag", ["--empty-stdin"], 0)
    assert empty["stdin"]["mode"] == "EMPTY_PIPE" and (empty_output / "stdin.bin").read_bytes() == b""
    assert (empty_output / "stdout.log").read_bytes() == b"verify-package: ok\n"
    dist_capture_cases(root, directory)
    extended_boundary_cases(root, directory)
    dist_existing_consumer_cases(directory)
    print("work-graph-verifier: explicit v3 partial artifacts, child environment and retained stdin consumed")


def dist_capture_cases(root, directory):
    """A complete finite ignored namespace must affect the real consumer."""
    (root / ".gitignore").write_text("dist/\n")
    source_dist = root / "dist"
    source_dist.mkdir()
    (source_dist / "nested").mkdir()
    (source_dist / "probe.txt").write_bytes(b"current material\n")
    (source_dist / "nested/member.bin").write_bytes(b"nested\0bytes\n")
    original_output = directory / "dist-original-capture"

    def observe(mode, output):
        process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                               mode, str(output), "--capture-dist", "--empty-stdin"],
                              cwd=root, capture_output=True)
        assert process.returncode == 0, ("dist capture outcome", process.stdout, process.stderr)
        return json.loads((output / "result.json").read_bytes())

    record = observe("legacy", original_output)
    namespace = record["dist_namespace"]
    assert namespace["before"] == namespace["after"]
    assert set(namespace["before"]["entries"]) == {"dist", "dist/probe.txt", "dist/nested", "dist/nested/member.bin"}
    assert (original_output / "dist-before/dist/probe.txt").read_bytes() == b"current material\n"
    legacy = directory / "dist-restored-legacy"
    original_output.rename(legacy)
    observe("dag", original_output)
    compared = directory / "dist-comparison.json"
    process = compare_capture(root, legacy, original_output, compared)
    assert process.returncode == 0, (process.stdout, process.stderr)
    assert json.loads(compared.read_bytes())["checks"]["same_dist_namespace"]
    foreign = compare_capture(ROOT, legacy, original_output, directory / "dist-foreign-context.json")
    assert foreign.returncode == 2 and b"current source context" in foreign.stderr, (foreign.stdout, foreign.stderr)
    for name in ("missing", "added", "changed", "mode", "directory-mode", "type", "symlink",
                 "fifo", "foreign-root", "inventory", "sidecar", "scope"):
        bad = directory / ("bad-dist-" + name)
        shutil.copytree(original_output, bad)
        result = json.loads((bad / "result.json").read_bytes())
        member = bad / "dist-before/dist/probe.txt"
        if name == "missing":
            member.unlink()
        elif name == "added":
            (member.parent / "extra.txt").write_bytes(b"extra material\n")
        elif name == "changed":
            member.write_bytes(b"changed material\n")
        elif name == "mode":
            member.chmod((member.stat().st_mode & 0o7777) ^ 0o020)
        elif name == "directory-mode":
            member.parent.chmod((member.parent.stat().st_mode & 0o7777) ^ 0o020)
        elif name in {"type", "symlink", "fifo"}:
            member.unlink()
            if name == "type":
                member.mkdir()
            elif name == "symlink":
                member.symlink_to(source_dist / "probe.txt")
            else:
                os.mkfifo(member)
        elif name == "foreign-root":
            (bad / "dist-before/foreign").write_bytes(b"outside snapshot population\n")
        elif name == "inventory":
            result["dist_namespace"]["before"]["entries"].pop("dist/probe.txt")
        elif name == "sidecar":
            (bad / "dist-namespace.json").unlink()
        else:
            result["dist_namespace"]["source_path"] += ".foreign"
        (bad / "result.json").write_text(json.dumps(result) + "\n")
        process = compare_capture(root, legacy, bad, directory / ("dist-refusal-" + name + ".json"))
        assert process.returncode == 2, (name, process.stdout, process.stderr)
        assert (bad / "exit-code.txt").read_bytes() == b"0\n"
    # An ignored source change has identical shell streams/exit but a different
    # current namespace. Do not normalize its inventory out of correspondence.
    (source_dist / "probe.txt").write_bytes(b"different source material\n")
    changed_output = directory / "dist-source-changed"
    observe("dag", changed_output)
    process = compare_capture(root, legacy, changed_output, directory / "dist-source-comparison.json")
    assert process.returncode == 2 and b"current dist" in process.stderr
    assert (legacy / "stdout.log").read_bytes() == (changed_output / "stdout.log").read_bytes()
    assert (legacy / "exit-code.txt").read_bytes() == (changed_output / "exit-code.txt").read_bytes()
    source_dist.rename(directory / "original-dist-source")
    missing = observe("dag", directory / "dist-source-missing")
    assert missing["dist_namespace"]["before"]["entries"] == {"dist": {"kind": "MISSING"}}
    for name in ("dangling-link", "fifo", "file", "oversized"):
        if name == "dangling-link":
            source_dist.symlink_to(directory / "absent-dist")
        elif name == "fifo":
            os.mkfifo(source_dist)
        elif name == "file":
            source_dist.write_bytes(b"not a directory\n")
        else:
            source_dist.mkdir()
            with (source_dist / "large.bin").open("wb") as stream:
                stream.truncate(16 * 1024 * 1024 + 1)
        process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                               "dag", str(directory / ("dist-source-refusal-" + name)), "--capture-dist"],
                              cwd=root, capture_output=True, timeout=10)
        assert process.returncode == 2 and b"dist" in process.stderr
        if name == "oversized":
            source_dist.rename(directory / "oversized-dist-input")
        else:
            source_dist.unlink()


def extended_boundary_cases(root, directory):
    """Actual input delivery, explicit bounds and child-cwd resolution."""
    registry = root / "scripts/verify-package.sh"
    original = registry.read_text()
    qualifier = [sys.executable, "-B", "scripts/qualify-work-graph-verifier.py"]
    # Missing exports cannot turn a zero process exit into artifact coverage.
    registry.write_text(original.replace("set -euo pipefail\n", "set -euo pipefail\nexit 0\n").replace(
        "bash tests/sample.test.sh", "bash tests/reproducible-release-asset.test.sh"))
    output = directory / "repro-zero-missing"
    process = run_command([*qualifier, "legacy", str(output), "--retain-repro-assets"], cwd=root, capture_output=True)
    assert process.returncode == 2 and (output / "exit-code.txt").read_bytes() == b"0\n"
    assert not json.loads((output / "repro-artifacts.json").read_bytes())["complete"]
    assert not (output / "result.json").exists()
    registry.write_text(original)

    input_path = directory / "replace-after-acquisition.bin"
    payload = b"original pipe bytes\0\n"
    input_path.write_bytes(payload)
    registry.write_text(original.replace("set -euo pipefail\n", "set -euo pipefail\nprintf 'replacement\\n' > " +
                                        shlex.quote(str(input_path)) + "\n"))
    output = directory / "stdin-single-acquisition"
    process = run_command([*qualifier, "dag", str(output), "--stdin-file", str(input_path)], cwd=root, capture_output=True)
    assert process.returncode == 0, (process.stdout, process.stderr)
    assert input_path.read_bytes() == b"replacement\n"
    assert (output / "stdin.bin").read_bytes() == payload
    assert (output / "stdout.log").read_bytes() == payload + b"verify-package: ok\n"
    registry.write_text(original)
    for name in ("symlink", "fifo", "oversized"):
        path = directory / ("stdin-source-" + name)
        if name == "symlink":
            path.symlink_to(input_path)
        elif name == "fifo":
            os.mkfifo(path)
        else:
            with path.open("wb") as stream:
                stream.truncate(16 * 1024 * 1024 + 1)
        output = directory / ("stdin-source-refusal-" + name)
        process = run_command([*qualifier, "legacy", str(output), "--stdin-file", str(path)],
                              cwd=root, capture_output=True, timeout=10)
        assert process.returncode == 2 and not (output / "exit-code.txt").exists()
    process = run_command([*qualifier, "legacy", str(directory / "stdin-conflicting-options"),
                           "--stdin-file", str(input_path), "--empty-stdin"], cwd=root, capture_output=True)
    assert process.returncode == 2

    # The caller is outside ROOT. Actual Bash resolution must nevertheless use
    # the launched cwd for both relative and empty PATH entries. These explicit
    # fixture wrappers invoke a known interpreter; launcher closure is unclaimed.
    sample = root / "tests/sample.test.sh"
    sample_bytes = sample.read_bytes()
    sample.write_bytes(b"#!/bin/bash\npython -c 'print(17)'\ncat\n")
    wrapper = b'#!/bin/sh\nexec /usr/bin/python3 "$@"\n'
    bash_wrapper = (b'#!/bin/sh\nif [ "${1:-}" = "--version" ]; then\n'
                    b"  printf 'constructed bash version\\n'; exit 0\nfi\nexec /bin/bash \"$@\"\n")
    for label, path_entry in (("relative", "fixture-bin"), ("empty", "")):
        bindir = root / path_entry
        bindir.mkdir(exist_ok=True)
        for name in ("python", "python3", "py"):
            (bindir / name).write_bytes(wrapper)
            (bindir / name).chmod(0o755)
        (bindir / "bash").write_bytes(bash_wrapper)
        (bindir / "bash").chmod(0o755)
        environment = dict(os.environ, PATH=path_entry + os.pathsep + os.environ["PATH"])
        output = directory / ("python-resolution-" + label)
        command = [sys.executable, "-B", str(root / "scripts/qualify-work-graph-verifier.py")]
        process = run_command([*command, "legacy", str(output), "--empty-stdin"],
                              cwd=directory, source_root=root, env=environment, capture_output=True)
        assert process.returncode == 0, (process.stdout, process.stderr)
        result = json.loads((output / "result.json").read_bytes())
        for name in ("python", "python3", "py"):
            assert result["environment"]["executables"][name]["resolved_path"] == str(bindir / name)
            assert result["environment"]["executables"][name]["sha256"] == hashlib.sha256(wrapper).hexdigest()
        assert result["environment"]["child_python_resolution"]["launcher_interpreter"] == "UNQUALIFIED"
        assert result["environment"]["bash"] == "constructed bash version"
        assert result["environment"]["executables"]["bash"]["resolved_path"] == str(bindir / "bash")
        assert (output / "stdout.log").read_bytes() == b"17\nverify-package: ok\n"
        (bindir / "python").write_bytes(wrapper + b"# changed selected executable bytes\n")
        changed_output = directory / ("python-resolution-changed-" + label)
        process = run_command([*command, "dag", str(changed_output), "--empty-stdin"],
                              cwd=directory, source_root=root, env=environment, capture_output=True)
        assert process.returncode == 0, (process.stdout, process.stderr)
        compared = directory / ("python-resolution-comparison-" + label + ".json")
        process = compare_capture(root, output, changed_output, compared)
        assert process.returncode == 1
        checks = json.loads(compared.read_bytes())["checks"]
        assert checks["same_stdout"] and not checks["same_environment"]
        for name in ("python", "python3", "py", "bash"):
            (bindir / name).unlink()
    registry.write_text(original)
    sample.write_bytes(sample_bytes)

    # A postprocessing refusal still preserves the actual completed child exit.
    output = directory / "v3-postprocessing-failure"
    program = (
        "import importlib.util, pathlib\n"
        "s=importlib.util.spec_from_file_location('q', 'scripts/qualify-work-graph-verifier.py')\n"
        "q=importlib.util.module_from_spec(s); s.loader.exec_module(q)\n"
        "def refuse(*args): raise q.WG.WorkGraphError('constructed postprocessing refusal')\n"
        "q.verify_extended_record=refuse\n"
        "try: q.run('legacy', pathlib.Path(" + repr(str(output)) + "), empty_stdin=True)\n"
        "except q.WG.WorkGraphError: raise SystemExit(2)\n")
    process = run_command([sys.executable, "-B", "-c", program], cwd=root, capture_output=True)
    assert process.returncode == 2 and (output / "exit-code.txt").read_bytes() == b"0\n"
    assert not (output / "result.json").exists()


def dist_existing_consumer_cases(directory):
    """Exercise existing material predicates without invoking a build."""
    sources = directory / "dist-consumer-sources"
    sources.mkdir()
    binding = {}
    for name in ("scripts/build-release-asset.sh", "scripts/verify-package.sh"):
        data = (ROOT / name).read_bytes()
        shutil.copy2(ROOT / name, sources / Path(name).name)
        binding[name] = dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    (sources / "binding.json").write_text(json.dumps(binding, sort_keys=True, indent=2) + "\n")
    withdrawn = b"constructed withdrawn bytes\n"
    digest = hashlib.sha256(withdrawn).hexdigest()
    for role in ("current", "plugin", "skill"):
        case = directory / ("dist-stale-consumer-" + role)
        (case / "dist").mkdir(parents=True)
        (case / "CHANGELOG.md").write_text("# Constructed history\nsuperseded " + digest + "\n")
        for kind, name in (("plugin", "IMPLEMENTAUDIT.plugin.zip"), ("skill", "IMPLEMENTAUDIT.skill")):
            (case / "dist" / name).write_bytes(withdrawn if kind == role else b"constructed current bytes\n")
        process = run_command(["bash", str(ROOT / "scripts/build-release-asset.sh"), "--check-stale-release-set",
                               "package", str(case / "dist"), str(case / "CHANGELOG.md")], cwd=case, capture_output=True)
        assert process.returncode == (0 if role == "current" else 1), (role, process.stdout, process.stderr)
    # Recover the exact existing first guard's argv. Keeping its patterns in
    # the original registry also avoids turning this fixture into a guard hit.
    lines = (ROOT / "scripts/verify-package.sh").read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('require_absent_matches "'))
    end = next(i for i in range(start, len(lines)) if lines[i] == "  .")
    call = shlex.split(" ".join(line.rstrip("\\").strip() for line in lines[start:end + 1]))
    assert call[0] == "require_absent_matches"
    argv = ["grep", *call[2:]]
    assert argv[1:5] == ["-R", "-n", "-I", "--exclude-dir=.git"] and argv.count("-e") == 5 and argv[-1] == "."
    first_pattern = argv[argv.index("-e") + 1]
    for label, data, expected in (("benign", b"benign extra material\n", 1),
                                  ("forbidden", first_pattern.encode() + b"\n", 0)):
        case = directory / ("dist-grep-consumer-" + label)
        (case / "dist").mkdir(parents=True)
        (case / "dist/probe.txt").write_bytes(data)
        process = run_command(argv, cwd=case, capture_output=True)
        assert process.returncode == expected, (label, process.stdout, process.stderr)


def retained_repro_consumer_cases(root, capture, directory):
    """Consume an actual producer capture; never synthesize a route or build."""
    original = json.loads((capture / "result.json").read_bytes())
    assert original["schema"] == "implementaudit.verifier-run.v3" and original["exit"] == 0
    assert original["repro_artifacts"]["complete"] and len(original["repro_artifacts"]["files"]) == 6
    compared = directory / "same-actual-route.json"
    process = compare_capture(root, capture, capture, compared)
    assert process.returncode == 1, (process.stdout, process.stderr)
    checks = json.loads(compared.read_bytes())["checks"]
    assert not checks["route_pair"] and all(v for k, v in checks.items() if k != "route_pair")
    # Independent malformed copies preserve the actual producer's original
    # raw streams/exit. Every one must refuse at the actual evidence consumer.
    for name in ("missing", "bytes", "mode", "role", "producer", "stale", "environment", "command", "population", "sidecar"):
        bad = directory / ("actual-repro-refusal-" + name)
        shutil.copytree(capture, bad)
        record = json.loads((bad / "result.json").read_bytes())
        assets = record["repro_artifacts"]
        member = bad / assets["files"]["ASSET_A"]["relative_path"]
        if name == "missing":
            member.unlink()
        elif name == "bytes":
            member.write_bytes(b"changed actual export\n")
        elif name == "mode":
            member.chmod(0o640)
        elif name == "role":
            assets["files"]["ASSET_A"], assets["files"]["PLUGIN_A"] = assets["files"]["PLUGIN_A"], assets["files"]["ASSET_A"]
        elif name == "producer":
            assets["producer"]["sha256"] = "0" * 64
        elif name == "stale":
            assets["producer"]["source_commit"] = "0" * 40
        elif name == "environment":
            record["child_environment"]["overrides"]["REPRO_RETAINED_ASSET_A"] += ".foreign"
        elif name == "command":
            (bad / "commands.bin").write_bytes(b"changed command stream\0")
        elif name == "population":
            (member.parent / "foreign.txt").write_bytes(b"foreign\n")
        else:
            (bad / "repro-artifacts.json").unlink()
        (bad / "result.json").write_text(json.dumps(record) + "\n")
        process = compare_capture(root, capture, bad, directory / ("actual-repro-" + name + ".json"))
        assert process.returncode == 2, (name, process.stdout, process.stderr)
        assert (bad / "exit-code.txt").read_bytes() == b"0\n"
    changed = directory / "actual-repro-meaningful-output"
    shutil.copytree(capture, changed)
    data = (changed / "stdout.log").read_bytes() + b"different declared outcome\n"
    (changed / "stdout.log").write_bytes(data)
    record = json.loads((changed / "result.json").read_bytes())
    record["stdout_sha256"] = hashlib.sha256(data).hexdigest()
    (changed / "result.json").write_text(json.dumps(record) + "\n")
    compared = directory / "actual-repro-meaningful-output.json"
    process = compare_capture(root, capture, changed, compared)
    assert process.returncode == 1
    assert not json.loads(compared.read_bytes())["checks"]["same_stdout"]


def trace_integrity_cases(root, directory, captures):
    """Removing the original trace must break the actual retained-record consumer."""
    original = (captures[1] / "nodes.tsv").read_bytes()
    original_stream = (captures[1] / "commands.bin").read_bytes()
    events = original.splitlines(keepends=True)
    cases = ("missing", "changed", "digest", "size", "size-bool", "duplicate", "reordered",
             "foreign", "pass-without-start", "duplicate-pass", "unknown-state",
             "unterminated", "empty-success", "status", "terminal-type", "status-type",
             "node-extra", "command", "legacy-command", "schema-type", "mode-type",
             "authority", "top-extra", "downgrade", "stream-missing", "stream-changed",
             "stream-resealed", "actual-argv", "execution-context")
    for index, name in enumerate(cases):
        bad = directory / ("bad-node-evidence-" + name)
        shutil.copytree(captures[1], bad)
        result = json.loads((bad / "result.json").read_bytes())
        if name == "missing":
            (bad / "nodes.tsv").unlink()
        elif name == "changed":
            (bad / "nodes.tsv").write_bytes(original + b"CORRUPTED\n")
        elif name in {"digest", "size", "size-bool"}:
            key, value = {"digest": ("sha256", "0" * 64), "size": ("bytes", len(original) + 1),
                          "size-bool": ("bytes", True)}[name]
            result["node_trace"][key] = value
        elif name in {"duplicate", "reordered", "foreign", "pass-without-start", "duplicate-pass",
                      "unknown-state", "unterminated", "empty-success"}:
            changed = {
                "duplicate": events[0] + original,
                "reordered": b"".join(events[2:4] + events[:2] + events[4:]),
                "foreign": b"FOREIGN\tSTART\n" + original,
                "pass-without-start": b"".join(events[1:]),
                "duplicate-pass": b"".join(events[:2] + events[1:2] + events[2:]),
                "unknown-state": original.replace(b"\tSTART\n", b"\tOTHER\n", 1),
                "unterminated": original[:-1],
                "empty-success": b"",
            }[name]
            (bad / "nodes.tsv").write_bytes(changed)
            # Resealing invalid events must not bypass the semantic parser.
            result["node_trace"] = dict(sha256=hashlib.sha256(changed).hexdigest(), bytes=len(changed))
        elif name == "status":
            result["nodes"][0].update(status="UNSETTLED", terminal=False)
        elif name == "terminal-type":
            result["nodes"][0]["terminal"] = 1
        elif name == "status-type":
            result["nodes"][0]["status"] = True
        elif name == "node-extra":
            result["nodes"][0]["invented"] = "PASS"
        elif name == "command":
            result["command"] = ["bash", "scripts/verify-package.sh"]
        elif name == "legacy-command":
            result["mode"] = "legacy"
        elif name == "schema-type":
            result["schema"] = []
        elif name == "mode-type":
            result["mode"] = {}
        elif name == "authority":
            result["authority"] = "ACCEPT"
        elif name == "top-extra":
            result["invented"] = True
        elif name == "downgrade":
            result["schema"] = "implementaudit.verifier-run.v1"
        elif name == "stream-missing":
            (bad / "commands.bin").unlink()
        elif name in {"stream-changed", "stream-resealed"}:
            changed = original_stream + b"EXTRA"
            (bad / "commands.bin").write_bytes(changed)
            if name == "stream-resealed":
                digest = hashlib.sha256(changed).hexdigest()
                result["command_stream"] = dict(sha256=digest, bytes=len(changed))
                result["actual_argv"][-1] = digest
        elif name == "actual-argv":
            result["actual_argv"].append("--invented")
        else:
            result["execution_context"]["output"] += "/changed"
        (bad / "result.json").write_text(json.dumps(result) + "\n")
        checked = compare_capture(root, captures[0], bad, directory / ("trace-refusal-%02d.json" % index))
        assert checked.returncode == 2, (name, checked.stdout, checked.stderr)
    records = [json.loads((p / "result.json").read_bytes()) for p in captures]
    assert all(r["schema"] == "implementaudit.verifier-run.v2" for r in records)
    assert records[0]["node_trace"] is None
    assert records[1]["node_trace"] == dict(sha256=hashlib.sha256(original).hexdigest(), bytes=len(original))
    restored = []
    for index, source in enumerate(captures):
        target = directory / ("restored-v2-" + str(index))
        shutil.copytree(source, target)
        restored.append(target)
    checked = compare_capture(root, *restored, directory / "restored-v2-comparison.json")
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    assert all((source / "result.json").read_bytes() == (target / "result.json").read_bytes()
               for source, target in zip(captures, restored))
    # A constructed v1 compatibility record still requires its retained trace,
    # without pretending that the historical format originally bound its bytes.
    historical = []
    for index, source in enumerate(captures):
        target = directory / ("constructed-v1-" + str(index))
        shutil.copytree(source, target)
        record = json.loads((target / "result.json").read_bytes())
        record["schema"] = "implementaudit.verifier-run.v1"
        for key in ("node_trace", "environment_after", "engine_binding", "execution_context",
                    "actual_argv", "command_stream"):
            record.pop(key)
        (target / "commands.bin").unlink()
        (target / "result.json").write_text(json.dumps(record) + "\n")
        historical.append(target)
    before = (historical[1] / "result.json").read_bytes()
    output = directory / "constructed-v1-comparison.json"
    checked = compare_capture(root, *historical, output)
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    compared = json.loads(output.read_bytes())
    assert compared["record_coverage"] == ["HISTORICAL_V1_WHOLE_PROCESS_ONLY",
        "HISTORICAL_V1_RETAINED_TRACE_VALIDATED_NO_ORIGINAL_BINDING"]
    assert not {"same_engine", "same_execution_cwd", "same_compiled_stream"} & set(compared["checks"])
    assert (historical[1] / "result.json").read_bytes() == before
    for name in ("missing", "invalid", "status", "v2-field"):
        bad = directory / ("bad-v1-" + name)
        shutil.copytree(historical[1], bad)
        record = json.loads((bad / "result.json").read_bytes())
        if name == "missing":
            (bad / "nodes.tsv").unlink()
        elif name == "invalid":
            (bad / "nodes.tsv").write_bytes(events[0] + original)
        elif name == "status":
            record["nodes"][0].update(status="UNSETTLED", terminal=False)
        else:
            record["engine_binding"] = records[1]["engine_binding"]
        (bad / "result.json").write_text(json.dumps(record) + "\n")
        checked = compare_capture(root, historical[0], bad, directory / ("v1-refusal-" + name + ".json"))
        assert checked.returncode == 2, (name, checked.stdout, checked.stderr)


def capture_boundary_cases(root, directory, registry, prelude, tail):
    """Real small captures expose failed prefixes and available-input drift."""
    sample = root / "tests/sample.test.sh"
    sample.write_text("#!/bin/bash\nprintf 'sample\\n'\n")
    run_command(["git", "add", "."], cwd=root, check=True)
    run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "capture-boundary fixture"], cwd=root, check=True)
    runner = root / "scripts/run-work-graph-verifier.sh"
    runner_bytes = runner.read_bytes()
    runner.write_bytes(b"#!/usr/bin/env bash\nexit 4\n")
    process, record = capture(root, directory / "capture-prestart")
    assert process.returncode == record["exit"] == 4
    assert all(n == dict(node=n["node"], status="UNSETTLED", terminal=False) for n in record["nodes"])
    assert record["node_trace"] == dict(sha256=hashlib.sha256(b"").hexdigest(), bytes=0)
    runner.write_bytes(runner_bytes)
    # A genuine failed prelude is a legal trailing START, with no invented PASS.
    (root / "scripts/verify-package.sh").write_text(prelude + "exit 7\n" + tail)
    process, record = capture(root, directory / "capture-prelude-failure")
    assert process.returncode == record["exit"] == 7
    assert record["nodes"][0]["status"] == "FAIL" and all(
        n["status"] == "UNSETTLED" for n in record["nodes"][1:])
    # All nodes can pass before the shared shell's EXIT trap produces nonzero.
    (root / "scripts/verify-package.sh").write_text(
        prelude.replace('printf "cleanup\\n" >&2', 'printf "cleanup\\n" >&2; exit 14') + tail)
    late = []
    for mode in ("legacy", "dag"):
        output = directory / ("capture-late-" + mode)
        process, record = capture(root, output, mode)
        assert process.returncode == record["exit"] == 14, (process.stdout, process.stderr)
        if mode == "dag":
            assert all(n["status"] == "PASS" for n in record["nodes"])
        late.append(output)
    checked = compare_capture(root, *late, directory / "late-comparison.json")
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    (root / "scripts/verify-package.sh").write_bytes(registry)
    # A malformed real trace may fail postprocessing, but must retain exit 9.
    output = directory / "capture-trace-parser-failure"
    sample.write_text("#!/bin/bash\nprintf 'sample\\n'\nprintf 'FOREIGN\\tPASS\\n' >> " +
                      shlex.quote(str(output / "nodes.tsv")) + "\nexit 9\n")
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                           "dag", str(output)], cwd=root, capture_output=True)
    assert process.returncode == 2 and b"trace" in process.stderr
    assert (output / "exit-code.txt").read_bytes() == b"9\n"
    assert b"sample\n" in (output / "stdout.log").read_bytes()
    assert b"FOREIGN\tPASS\n" in (output / "nodes.tsv").read_bytes()
    assert not (output / "result.json").exists()
    output = directory / "capture-command-stream-failure"
    sample.write_text("#!/bin/bash\nprintf 'sample\\n'\nprintf 'changed retained stream\\n' >> " +
                      shlex.quote(str(output / "commands.bin")) + "\nexit 9\n")
    process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                           "dag", str(output)], cwd=root, capture_output=True)
    assert process.returncode == 2 and b"command stream differs" in process.stderr
    assert (output / "exit-code.txt").read_bytes() == b"9\n"
    assert b"sample\n" in (output / "stdout.log").read_bytes()
    assert (output / "commands.bin").read_bytes().endswith(b"changed retained stream\n")
    assert not (output / "result.json").exists()
    sample.write_text("#!/bin/bash\nprintf 'sample\\n'\n")
    run_command(["git", "add", "."], cwd=root, check=True)
    run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "drift fixture"], cwd=root, check=True)
    # A ref alone changes: old HEAD/tree/tracked/status identities stay equal.
    run_command(["git", "update-ref", "refs/remotes/origin/main", "HEAD^"], cwd=root, check=True)
    before_dir = directory / "ref-before"
    _, before = capture(root, before_dir, "legacy")
    run_command(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, check=True)
    after_dir = directory / "ref-after"
    _, after = capture(root, after_dir)
    for key in ("head", "tree", "tracked_source_digest", "status_digest"):
        assert before["before"][key] == after["before"][key], key
    assert before["before"]["git_refs"] != after["before"]["git_refs"]
    checked = compare_capture(root, before_dir, after_dir, directory / "ref-comparison.json")
    assert checked.returncode == 1, (checked.stdout, checked.stderr)
    comparison = json.loads((directory / "ref-comparison.json").read_bytes())
    assert not comparison["checks"]["same_source"] and comparison["checks"]["same_stdout"]
    # HEAD's symbolic relation can change with identical object and ref values.
    before_dir, after_dir = directory / "head-ref-before", directory / "head-ref-after"
    _, before = capture(root, before_dir, "legacy")
    run_command(["git", "checkout", "--detach", "-q", "HEAD"], cwd=root, check=True)
    try:
        _, after = capture(root, after_dir)
    finally:
        run_command(["git", "symbolic-ref", "HEAD", before["before"]["head_reference"]], cwd=root, check=True)
    for key in ("head", "tree", "git_refs", "tracked_source_digest", "status_digest"):
        assert before["before"][key] == after["before"][key], key
    assert before["before"]["head_reference"] != after["before"]["head_reference"]
    checked = compare_capture(root, before_dir, after_dir, directory / "head-ref-comparison.json")
    assert checked.returncode == 1, (checked.stdout, checked.stderr)
    # Bind safe branch/config inputs and a nonselected environment value by
    # digest only. The random canary value is never persisted or printed.
    for key in ("GITHUB_BASE_REF", "GITHUB_ACTIONS", "R0035_UNSELECTED_CANARY"):
        old_value, new_value = os.urandom(24).hex(), os.urandom(24).hex()
        before_dir = directory / ("env-before-" + key)
        after_dir = directory / ("env-after-" + key)
        _, before = capture(root, before_dir, "legacy", dict(os.environ, **{key: old_value}))
        _, after = capture(root, after_dir, "dag", dict(os.environ, **{key: new_value}))
        assert before["environment"]["inherited_environment_sha256"] != after["environment"]["inherited_environment_sha256"]
        if key == "R0035_UNSELECTED_CANARY":
            for value, output in ((old_value, before_dir), (new_value, after_dir)):
                assert value.encode() not in (output / "result.json").read_bytes()
                assert value.encode() not in (output / "mapping.json").read_bytes()
        checked = compare_capture(root, before_dir, after_dir, directory / ("env-comparison-" + key + ".json"))
        assert checked.returncode == 1, (key, checked.stdout, checked.stderr)
        compared = json.loads((directory / ("env-comparison-" + key + ".json")).read_bytes())
        assert not compared["checks"]["same_environment"] and compared["checks"]["same_stdout"]
    # The same PATH and version output do not hide different executable bytes.
    tool_bin = directory / "git-proxy-bin"
    tool_bin.mkdir()
    proxy = tool_bin / "git"
    real_git = shutil.which("git")
    proxy_text = "#!/bin/bash\nexec " + shlex.quote(real_git) + ' "$@"\n'
    proxy.write_text(proxy_text + "# first tool bytes\n")
    proxy.chmod(0o755)
    env = dict(os.environ, PATH=str(tool_bin) + os.pathsep + os.environ["PATH"])
    before_dir, after_dir = directory / "tool-before", directory / "tool-after"
    _, before = capture(root, before_dir, "legacy", env)
    proxy.write_text(proxy_text + "# other tool bytes\n")
    _, after = capture(root, after_dir, "dag", env)
    assert before["environment"]["git"] == after["environment"]["git"]
    assert before["environment"]["inherited_environment_sha256"] == after["environment"]["inherited_environment_sha256"]
    assert before["environment"]["executables"]["git"]["sha256"] != after["environment"]["executables"]["git"]["sha256"]
    checked = compare_capture(root, before_dir, after_dir, directory / "tool-comparison.json")
    assert checked.returncode == 1, (checked.stdout, checked.stderr)
    # Ordinary permission bits and same-name untracked contents are available
    # facts even when Git's prior status/content projection stays unchanged.
    original_mode = sample.stat().st_mode & 0o7777
    before_dir, after_dir = directory / "mode-before", directory / "mode-after"
    _, before = capture(root, before_dir, "legacy")
    sample.chmod(0o600)
    _, after = capture(root, after_dir)
    sample.chmod(original_mode)
    assert before["before"]["status_digest"] == after["before"]["status_digest"]
    assert before["before"]["tracked_source_digest"] == after["before"]["tracked_source_digest"]
    checked = compare_capture(root, before_dir, after_dir, directory / "mode-comparison.json")
    assert checked.returncode == 1, (checked.stdout, checked.stderr)
    for name, ancestor in (("root", root), ("parent", sample.parent)):
        old_mode = ancestor.stat().st_mode & 0o7777
        before_dir, after_dir = directory / (name + "-mode-before"), directory / (name + "-mode-after")
        _, before = capture(root, before_dir, "legacy")
        ancestor.chmod(old_mode ^ 0o020)
        try:
            _, after = capture(root, after_dir)
        finally:
            ancestor.chmod(old_mode)
        for key in ("status_digest", "tracked_source_digest"):
            assert before["before"][key] == after["before"][key]
        checked = compare_capture(root, before_dir, after_dir, directory / (name + "-mode-comparison.json"))
        assert checked.returncode == 1, (checked.stdout, checked.stderr)
    untracked = root / "same-name-untracked.txt"
    untracked.write_bytes(b"first ordinary untracked input\n")
    before_dir, after_dir = directory / "untracked-before", directory / "untracked-after"
    _, before = capture(root, before_dir, "legacy")
    untracked.write_bytes(b"other ordinary untracked input\n")
    _, after = capture(root, after_dir)
    assert before["before"]["status_digest"] == after["before"]["status_digest"]
    assert before["before"]["tracked_source_digest"] == after["before"]["tracked_source_digest"]
    checked = compare_capture(root, before_dir, after_dir, directory / "untracked-comparison.json")
    assert checked.returncode == 1, (checked.stdout, checked.stderr)
    untracked.unlink()
    sample.write_text("#!/bin/bash\nprintf 'sample\\n'\nexit 9\n")


def observer_probe(root, action, *arguments):
    """Execute a retained small observer probe with the actual fixture module."""
    code = ("import importlib.util, json, os, sys\nfrom pathlib import Path\n"
            "spec = importlib.util.spec_from_file_location('observer_probe', sys.argv[1])\n"
            "q = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(q)\ntry:\n" +
            "\n".join("    " + line for line in action.splitlines()) +
            "\nexcept q.WG.WorkGraphError as exc:\n"
            "    print(str(exc), file=sys.stderr)\n    raise SystemExit(2)\n")
    return run_command([sys.executable, "-B", "-c", code,
                        str(root / "scripts/qualify-work-graph-verifier.py"), *map(str, arguments)],
                       cwd=root, capture_output=True, timeout=10)


def engine_boundary_cases(root, directory):
    sample = root / "tests/sample.test.sh"
    sample_bytes = sample.read_bytes()
    engines = (("driver", root / "scripts/qualify-work-graph-verifier.py"),
               ("compiler", root / "skills/implementaudit/scripts/compile-work-graph.py"))
    for name, path in engines:
        saved = path.read_bytes()
        output = directory / ("engine-prelaunch-" + name)
        try:
            process = observer_probe(root, """original = q.source_identity
def drift():
    observed = original()
    target = Path(sys.argv[2])
    target.write_bytes(target.read_bytes() + b"\\n# constructed prelaunch drift\\n")
    return observed
q.source_identity = drift
q.run("legacy", Path(sys.argv[3]))""", path, output)
            assert process.returncode == 2 and b"loaded verifier engine" in process.stderr
            assert not (output / "exit-code.txt").exists()
            (output / "observed-engine-source.py").write_bytes(path.read_bytes())
        finally:
            path.write_bytes(saved)
        # A real completed child mutates the loaded source; preserve its exit
        # before refusing the later observation, including both engine images.
        output = directory / ("engine-postexit-" + name)
        sample.write_text("#!/bin/bash\nprintf 'sample\\n'\nprintf '\\n# constructed postexit drift\\n' >> " +
                          shlex.quote(path.relative_to(root).as_posix()) + "\nexit 9\n")
        try:
            process = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py",
                                   "legacy", str(output)], cwd=root, capture_output=True)
            assert process.returncode == 2 and b"loaded verifier engine" in process.stderr
            assert (output / "exit-code.txt").read_bytes() == b"9\n"
            assert b"sample\n" in (output / "stdout.log").read_bytes()
            assert not (output / "result.json").exists()
            (output / "observed-engine-source.py").write_bytes(path.read_bytes())
        finally:
            path.write_bytes(saved)
            sample.write_bytes(sample_bytes)
    # ROOT may be a candidate with no engine files. The binding still describes
    # the actual loaded images, and the real legacy capture remains usable.
    alternate = directory / "alternate-source"
    for relative in ("scripts/verify-package.sh", "scripts/generate-readme-diagrams.sh", "tests/sample.test.sh"):
        target = alternate / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    run_command(["git", "init", "-q", str(alternate)], check=True)
    run_command(["git", "add", "."], cwd=alternate, check=True)
    run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "alternate source"], cwd=alternate, check=True)
    output = directory / "engine-alternate-root"
    process = observer_probe(root, """binding = q.full_engine_binding()
q.ROOT = Path(sys.argv[2])
assert q.full_engine_binding() == binding
assert q.run("legacy", Path(sys.argv[3])) == 9""", alternate, output)
    assert process.returncode == 0, (process.stdout, process.stderr)
    assert json.loads((output / "result.json").read_bytes())["engine_binding"]["driver_sha256"] == hashlib.sha256(
        (root / "scripts/qualify-work-graph-verifier.py").read_bytes()).hexdigest()
    fifo = directory / "named-executable-fifo"
    os.mkfifo(fifo)
    process = observer_probe(root, "q.executable_identity(sys.argv[2])", fifo)
    assert process.returncode == 2 and b"unsupported executable member" in process.stderr
    process = observer_probe(root, "q.os.supports_dir_fd = set()\nq.source_identity()")
    assert process.returncode == 2 and b"requires no-follow directory descriptors" in process.stderr
    # Source ancestors and leaves never grant reads through their symlinks.
    boundary = directory / "source-symlink-boundary"
    boundary.mkdir()
    (boundary / "escape").symlink_to(directory, target_is_directory=True)
    process = observer_probe(root, """observed = q.source_member("escape/named-executable-fifo", root=Path(sys.argv[2]))
assert observed["kind"] == "UNACQUIRED" and observed["reason"] == "MISSING_OR_UNSUPPORTED_ANCESTOR"
leaf = q.source_member("escape", root=Path(sys.argv[2]))
assert leaf["kind"] == "SYMLINK" and leaf["content"] == "TARGET_NOT_FOLLOWED"
print(json.dumps({"ancestor": observed, "leaf": leaf}, sort_keys=True))""", boundary)
    assert process.returncode == 0, (process.stdout, process.stderr)


def reject(call, message):
    try:
        call()
    except wg.WorkGraphError as exc:
        assert message in str(exc), str(exc)
    else:
        raise AssertionError("accepted negative: " + message)


def selective_policy(current):
    # Constructed policy inputs only. Real acquisition, issuance and consumption
    # have a separate explicit Linux qualification; this supplies no such proof.
    graph = wg.compile_verifier_graph_v1(current, wg.verifier_registered_tests_v1(current), {})
    inputs = {"COMMAND:" + path + ":0": dict(program_sha256=contract["sha256"], image_digest="1" * 64)
              for path, contract in wg.VERIFIER_LEAF_CONTRACTS_V1.items()}
    acquired = dict(schema="implementaudit.verifier-acquisition.v1", scope="CONTROLLED_TASK_LEAVES_V1",
                    binding={"constructed": "policy-only"}, inputs=inputs)
    plan = wg.compile_verifier_reuse_v1(graph, current, acquired, {})
    assert all(n["decision"] == "EXECUTE" for n in plan["nodes"])
    issued = {n["node"]: n["key"] for n in plan["nodes"]}
    repeat = wg.compile_verifier_reuse_v1(graph, current, acquired, issued)
    assert all(n["decision"] == "CONSUME_PRIOR_SUCCESS" for n in repeat["nodes"])
    changed = copy.deepcopy(acquired)
    changed["inputs"]["COMMAND:scripts/check-readme-toc.sh:0"]["image_digest"] = "2" * 64
    selected = wg.compile_verifier_reuse_v1(graph, current, changed, issued)
    assert [n["decision"] for n in selected["nodes"]] == ["EXECUTE", "CONSUME_PRIOR_SUCCESS"]
    for component in ("registry", "source", "environment", "runtime", "producer", "scope"):
        changed = copy.deepcopy(acquired)
        changed["binding"][component] = "changed"
        assert all(n["decision"] == "EXECUTE" for n in wg.compile_verifier_reuse_v1(graph, current, changed, issued)["nodes"])
    changed = copy.deepcopy(acquired)
    changed["inputs"][next(iter(inputs))]["program_sha256"] = "0" * 64
    reject(lambda: wg.compile_verifier_reuse_v1(graph, current, changed, issued), "checker contract")
    changed = copy.deepcopy(acquired)
    changed["inputs"].pop(next(iter(inputs)))
    reject(lambda: wg.compile_verifier_reuse_v1(graph, current, changed, issued), "population")
    changed = dict(acquired, scope="UNQUALIFIED")
    reject(lambda: wg.compile_verifier_reuse_v1(graph, current, changed, issued), "scope")
    drift = current.replace(b"bash scripts/check-readme-toc.sh\n", b"bash scripts/check-readme-toc.sh --unknown\n")
    drift_graph = wg.compile_verifier_graph_v1(drift, wg.verifier_registered_tests_v1(drift), {})
    reject(lambda: wg.compile_verifier_reuse_v1(drift_graph, drift, acquired, issued), "invocation")


def constructed_observer_runtime():
    """Valid finite ELF shape for observer-only controls; never executed."""
    import struct
    interpreter = b"/lib64/ld-linux-x86-64.so.2\0"
    header = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    header += struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, 0, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    program = struct.pack("<IIQQQQQQ", 3, 4, 120, 0, 0, len(interpreter), len(interpreter), 1)
    files = {name: (header + program + interpreter, 0o555)
             for name in ("/usr/bin/bash", "/usr/bin/dirname", "/usr/bin/python3.12")}
    files["/lib64/ld-linux-x86-64.so.2"] = (b"constructed observer loader; never executed", 0o555)
    return files


def scoped_root_identity_cases(directory):
    """Real legacy binding/compiler with explicit constructed acquisition inputs.

    The source/runtime facts and observer bytes are fixture values; only the
    root stat boundary is varied. This never dispatches or qualifies a checker,
    runtime image, namespace or authentic source acquisition.
    """
    directory.mkdir(parents=True)
    path = ROOT / "scripts/qualify-work-graph-verifier.py"
    spec = importlib.util.spec_from_file_location("scoped_root_qualifier", path)
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    session = q.VerifierTaskSession.__new__(q.VerifierTaskSession)
    session.source = directory / "source"
    session.source.mkdir()
    session.output = directory / "evidence"
    session.output.mkdir()
    session.environment = dict(session.ENVIRONMENT)
    session.producer, session.producer_pid = "constructed-root-observer", os.getpid()
    session.dispatch_count = session.generation = 0
    session._issued = {}
    session._engine = session._engine_binding()
    names = {"scripts/verify-package.sh"}
    for program, contract in q.WG.VERIFIER_LEAF_CONTRACTS_V1.items():
        names.update([program, *contract["reads"], *contract["probes"]])
    contents = {name: (ROOT / name).read_bytes() for name in names}
    state = dict(head="1" * 40, tree="2" * 40, directories={".": 0o755},
        files={name: dict(kind="FILE", mode=0o644, size=len(data), sha256=q.sha(data)) for name, data in contents.items()})
    regular = session._regular
    observer_paths = {Path(name).resolve() for name in ("/usr/bin/bwrap", "/usr/bin/git", sys.executable)}
    def constructed_regular(path, missing=False):
        if Path(path) in observer_paths:
            data = b"CONSTRUCTED_OBSERVER_BYTES_NO_EXECUTION"
            return dict(kind="FILE", mode=0o555, size=len(data), sha256=q.sha(data)), data
        return regular(path, missing=missing)
    actual_stat = Path.stat
    identifiers = [27, 9223372036855308736]  # Preserved actual R0035 host stat witness.
    def root_stat(path, *args, **kwargs):
        if path == session.source:
            return SimpleNamespace(st_dev=identifiers[0], st_ino=identifiers[1])
        return actual_stat(path, *args, **kwargs)
    rows = []
    def acquire(device, inode):
        identifiers[:] = [device, inode]
        acquired = session._acquire()
        assert acquired["acquired"]["binding"]["root"] == [str(session.source), str(device), str(inode)]
        return acquired
    def plan(acquired, issued=None):
        return q.WG.compile_verifier_reuse_v1(acquired["graph"], acquired["registry"], acquired["acquired"], issued or {})
    # Null-device/resource observations are real on this finite Linux profile;
    # neither the system runtime census nor an external process is invoked.
    if q.platform.system() != "Linux" or q.resource is None:
        return dict(scope="CONSTRUCTED_LEGACY_ROOT_IDENTITY", execution="UNSUPPORTED_LINUX_PROFILE")
    with mock.patch.object(session, "_source_state", return_value=(state, contents)), \
         mock.patch.object(session, "_runtime", side_effect=constructed_observer_runtime), \
         mock.patch.object(session, "_regular", side_effect=constructed_regular), \
         mock.patch.object(Path, "stat", root_stat), mock.patch.object(session, "_execute") as execute:
        # This reaches the original acquisition's binding construction and the
        # unchanged signed64 compiler before testing the new adapter directly.
        observed = acquire(*identifiers)
        rows.append(dict(control="preserved actual unsigned inode admitted losslessly", root=observed["acquired"]["binding"]["root"]))
        keys = set()
        for value in (0, 2**63 - 1, 2**63, 2**64 - 2, 2**64 - 1):
            acquired = acquire(value, value)
            current = plan(acquired)
            keys.add(tuple(n["key"] for n in current["nodes"]))
            rows.append(dict(control="uint64 root boundary", value=str(value), root=acquired["acquired"]["binding"]["root"]))
        assert len(keys) == 5
        for field in ("st_dev", "st_ino"):
            for value in (-1, 2**64, True, False, 1.0, "1", None):
                fields = dict(st_dev=27, st_ino=9223372036855308736)
                fields[field] = value
                try:
                    session._root_identity(SimpleNamespace(**fields))
                except q.WG.WorkGraphError as exc:
                    assert "unsigned 64-bit" in str(exc)
                else:
                    raise AssertionError("malformed root identifier admitted: " + field + "=" + repr(value))
        rows.append(dict(control="malformed identifiers refused", cases=14))
        before = acquire(2**64 - 2, 2**63)
        initial = plan(before)
        issued = {node["node"]: node["key"] for node in initial["nodes"]}
        assert all(n["decision"] == "CONSUME_PRIOR_SUCCESS" for n in plan(before, issued)["nodes"])
        for field, device, inode in (("inode", 2**64 - 2, 2**63 + 1), ("device", 2**64 - 1, 2**63)):
            after = acquire(device, inode)
            changed = plan(after, issued)
            assert all(n["decision"] == "EXECUTE" and n["key"] != issued[n["node"]] for n in changed["nodes"])
            try:
                session._require_same(before, after, directory, "adjacent-" + field)
            except q.WG.WorkGraphError as exc:
                assert "candidate changed adjacent-" + field in str(exc)
            else:
                raise AssertionError("changed root identity passed live currentness")
            refusal = json.loads((directory / ("adjacent-" + field + "-currentness-refusal.json")).read_bytes())
            assert refusal["before"]["acquired"]["binding"]["root"] != refusal["after"]["acquired"]["binding"]["root"]
            rows.append(dict(control="adjacent " + field + " invalidates both leaves and currentness", decisions=changed["nodes"]))
        execute.assert_not_called()
    assert session.dispatch_count == 0 and not session._issued
    report = dict(scope="CONSTRUCTED_SOURCE_RUNTIME_OBSERVER_AND_ROOT_STAT; REAL_LEGACY_BINDING_COMPILER_CURRENTNESS",
                  controls=rows, dispatch_count=0, actual_runtime_census=False, actual_namespace=False, authority="NONE")
    (directory / "root-identity-controls.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


class ScopedConsumerBoundaryCases(unittest.TestCase):
    """Real tiny children and retained files; acquisition/namespace substituted.

    These controls qualify the observer boundary only, not a checker, runtime
    image, namespace, canonical route, or imported receipt.
    """
    evidence_root = None

    def setUp(self):
        spec = importlib.util.spec_from_file_location("scoped_consumer_owner", ROOT / "scripts/qualify-work-graph-verifier.py")
        self.q = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.q)
        if (self.q.platform.system() != "Linux" or self.q.platform.machine() != "x86_64" or
                not hasattr(os, "memfd_create") or not hasattr(self.q.fcntl, "F_ADD_SEALS")):
            self.skipTest("controlled leaf observer requires Linux x86_64 memfd support")
        self.base = self.evidence_root / self._testMethodName
        self.base.mkdir(parents=True)
        self.real_popen = subprocess.Popen
        self.registry = (ROOT / "scripts/verify-package.sh").read_bytes()

    def session(self, label):
        source = self.base / label / "source"
        source.mkdir(parents=True)
        session = self.q.VerifierTaskSession(source, source.parent / "evidence")
        graph = self.q.WG.compile_verifier_graph_v1(self.registry,
            self.q.WG.verifier_registered_tests_v1(self.registry), session.environment)
        files = constructed_observer_runtime()
        manifest, image_digest = session._image(files, {})
        inputs = {"COMMAND:" + name + ":0": dict(program_sha256=contract["sha256"], image_digest=image_digest)
                  for name, contract in self.q.WG.VERIFIER_LEAF_CONTRACTS_V1.items()}
        acquired = dict(state=dict(control="CONSTRUCTED_ACQUISITION_NO_CHECKER_PROOF"), graph=graph, registry=self.registry,
            acquired=dict(schema="implementaudit.verifier-acquisition.v1", scope=session.SCOPE,
                          binding=dict(control="CONSTRUCTED_OBSERVER_CONTROL"), inputs=inputs),
            images={name: (files, manifest) for name in inputs})
        plan = self.q.WG.compile_verifier_reuse_v1(graph, self.registry, acquired["acquired"], {})
        return session, acquired, plan

    def launch(self, argv, **kwargs):
        return self.real_popen([sys.executable, "-B", "-c", "print('actual scoped child')"], **kwargs)

    def test_unchanged_execution_and_reuse_keep_original_receipts(self):
        session, acquired, _ = self.session("unchanged")
        with mock.patch.object(session, "_acquire", return_value=acquired), mock.patch.object(subprocess, "Popen", side_effect=self.launch):
            first, second = session.run(), session.run()
        self.assertEqual([n["disposition"] for n in first["nodes"]], ["EXECUTED", "EXECUTED"])
        self.assertEqual([n["disposition"] for n in second["nodes"]], ["REUSED", "REUSED"])
        self.assertEqual([n["receipt_digest"] for n in first["nodes"]], [n["receipt_digest"] for n in second["nodes"]])
        self.assertEqual((first["exit"], second["exit"], session.dispatch_count), (0, 0, 2))
        self.assertEqual((session.output / "generation-000002/stdout.log").read_bytes(), b"actual scoped child\n" * 2)

    def check_post_acquire(self, kind, reuse, earlier=False):
        label = "%s-%s-%s" % (kind, reuse, earlier)
        session, acquired, plan = self.session(label)
        target_node = plan["nodes"][0 if earlier else -1]["node"]
        retained = {}
        execute = session._execute
        def observed_execute(current, node, decision, directory):
            result, evidence = execute(current, node, decision, directory)
            retained[node["id"]] = evidence
            return result, evidence
        calls, clock = [0], [0]
        monotonic = time.monotonic
        def acquire():
            calls[0] += 1
            if calls[0] == 5:
                evidence = session._issued[target_node] if reuse else retained[target_node]
                if kind == "age":
                    clock[0] += session.max_age + 1
                elif kind == "object":
                    path = session.output / "objects" / evidence["required_objects"][-1]
                    path.chmod(0o600)
                    path.write_bytes(b"changed required object\n")
                else:
                    (evidence["directory"] / kind).write_bytes(b"changed after acquisition\n")
            return acquired
        error = None
        with mock.patch.object(subprocess, "Popen", side_effect=self.launch), \
             mock.patch.object(session, "_execute", side_effect=observed_execute), \
             mock.patch.object(time, "monotonic", side_effect=lambda: monotonic() + clock[0]):
            if reuse:
                with mock.patch.object(session, "_acquire", return_value=acquired):
                    session.run()
            with mock.patch.object(session, "_acquire", side_effect=acquire):
                try:
                    session.run()
                except self.q.WG.WorkGraphError as exc:
                    error = str(exc)
        generation = session.output / ("generation-%06d" % session.generation)
        result = dict(kind=kind, reuse=reuse, earlier_consumed_node=earlier, acquisition_calls=calls[0],
                      refusal=error, aggregate_published=(generation / "result.json").exists(),
                      target_still_issued=target_node in session._issued, dispatch_count=session.dispatch_count)
        (self.base / (label + ".json")).write_text(json.dumps(result, indent=2) + "\n")
        self.assertEqual(calls[0], 5)
        self.assertIsNotNone(error, "changed evidence was accepted after reacquisition")
        self.assertFalse(result["aggregate_published"])
        self.assertFalse(result["target_still_issued"])
        self.assertEqual(session.dispatch_count, 2)

    def test_new_and_reused_results_recheck_bytes_objects_and_age(self):
        for reuse in (False, True):
            for kind in ("stdout.log", "receipt.json", "object", "age"):
                with self.subTest(reuse=reuse, kind=kind):
                    self.check_post_acquire(kind, reuse)

    def test_earlier_consumed_result_cannot_drift_during_later_acquisition(self):
        for reuse in (False, True):
            with self.subTest(reuse=reuse):
                self.check_post_acquire("stdout.log", reuse, earlier=True)

    def lifecycle(self, operation, exit_before_kill=None):
        label = "%s-%s" % (operation, exit_before_kill)
        session, acquired, plan = self.session(label)
        session.LIMITS = dict(session.LIMITS, wall_seconds=0.02)
        decision = plan["nodes"][0]
        node = next(n for n in acquired["graph"]["nodes"] if n["id"] == decision["node"])
        gate_r, gate_w = os.pipe()
        ready_r, ready_w = os.pipe()
        child, actual_exits = {}, []
        interruption = KeyboardInterrupt("controlled scoped wait interruption")
        real_killpg = os.killpg
        def launch(argv, **kwargs):
            kwargs["pass_fds"] = (*kwargs.get("pass_fds", ()), gate_r, ready_w)
            program = "import os; print('actual scoped lifecycle', flush=True); os.write(%d,b'R'); os.read(%d,1); raise SystemExit(%d)" % (
                ready_w, gate_r, 0 if exit_before_kill is None else exit_before_kill)
            process = self.real_popen([sys.executable, "-B", "-c", program], **kwargs)
            wait = process.wait
            child.update(process=process, wait=wait)
            self.assertTrue(select.select([ready_r], [], [], 5)[0], "tiny child did not start")
            self.assertEqual(os.read(ready_r, 1), b"R")
            if operation == "interrupt":
                first = [True]
                def interrupted(*args, **kw):
                    if first[0]:
                        first[0] = False
                        raise interruption
                    return wait(*args, **kw)
                process.wait = interrupted
            return process
        def terminate(pgid, signum):
            if exit_before_kill is not None:
                os.write(gate_w, b"x")
                actual_exits.append(child["wait"](timeout=5))
            return real_killpg(pgid, signum)
        directory = session.output / "tiny-child"
        receipt, error = None, None
        try:
            with mock.patch.object(subprocess, "Popen", side_effect=launch), mock.patch.object(os, "killpg", side_effect=terminate):
                try:
                    receipt, _ = session._execute(acquired, node, decision, directory)
                except BaseException as exc:
                    error = exc
            # Inspect the owner's collected status before test cleanup can reap.
            observed = child["process"].returncode
            record = dict(operation=operation, exit_before_kill=exit_before_kill, observed_exit=observed,
                actual_exits_before_kill=actual_exits, error=None if error is None else type(error).__name__,
                same_interruption=error is interruption,
                exit_bytes=(directory / "exit-code.txt").read_text() if (directory / "exit-code.txt").exists() else None,
                receipt_exists=(directory / "receipt.json").exists(), complete=None if receipt is None else receipt["complete"])
            (self.base / (label + ".json")).write_text(json.dumps(record, indent=2) + "\n")
            expected = -signal.SIGKILL if exit_before_kill is None else exit_before_kill
            self.assertEqual(observed, expected, "owned child was not terminated and reaped")
            self.assertEqual(record["exit_bytes"], str(expected) + "\n")
            self.assertEqual((directory / "stdout.log").read_bytes(), b"actual scoped lifecycle\n")
            if operation == "interrupt":
                self.assertIs(error, interruption)
                self.assertFalse(record["receipt_exists"])
            else:
                self.assertIsNone(error)
                self.assertFalse(receipt["complete"], "a timed-out exit zero must remain incomplete")
            self.assertEqual(session._issued, {})
        finally:
            if child:
                if child["process"].poll() is None:
                    real_killpg(child["process"].pid, signal.SIGKILL)
                child["wait"](timeout=5)
            for fd in (gate_r, gate_w, ready_r, ready_w):
                os.close(fd)

    def test_timeout_and_interruption_preserve_exit_when_child_wins_kill_race(self):
        for operation in ("timeout", "interrupt"):
            for code in (0, 7):
                with self.subTest(operation=operation, code=code):
                    self.lifecycle(operation, code)

    def test_interruption_terminates_and_reaps_actual_owned_child(self):
        self.lifecycle("interrupt")


class PortalObserverBoundaryCases(unittest.TestCase):
    """Actual fork lifecycle controls, not canonical portal acceptance."""
    evidence_root = None

    def setUp(self):
        if sys.platform != "linux" or not hasattr(os, "fork"):
            self.skipTest("portal observer requires Linux fork")
        spec = importlib.util.spec_from_file_location("portal_lifecycle_owner", ROOT / "scripts/portal-event-capture.py")
        self.p = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.p)
        self.base = self.evidence_root / self._testMethodName
        self.base.mkdir(parents=True)

    def lifecycle(self, operation, before_setsid):
        event = self.base / (operation + "-" + str(before_setsid))
        event.mkdir()
        gate_r, gate_w = os.pipe()
        ready_r, ready_w = os.pipe()
        real_fork, real_wait, real_setsid = os.fork, os.waitpid, os.setsid
        real_open, real_close, parent_pid = os.open, os.close, os.getpid()
        stream_fds, close_interrupted = [], [False]
        child = {}
        interruption = KeyboardInterrupt("controlled portal observer interruption")
        def fork():
            pid = real_fork()
            if pid > 0:
                child["pid"] = pid
            return pid
        def setsid():
            if before_setsid:
                os.write(ready_w, b"R")
                os.read(gate_r, 1)
            return real_setsid()
        def open_stream(path, *args, **kwargs):
            fd = real_open(path, *args, **kwargs)
            if Path(path) in (event / "stdout.log", event / "stderr.log"):
                stream_fds.append(fd)
            return fd
        def close_stream(fd):
            if (operation == "interrupt-close" and os.getpid() == parent_pid and
                    child and fd in stream_fds and not close_interrupted[0]):
                close_interrupted[0] = True
                self.assertTrue(select.select([ready_r], [], [], 5)[0], "portal child did not reach setsid boundary")
                self.assertEqual(os.read(ready_r, 1), b"R")
                raise interruption
            return real_close(fd)
        first = [True]
        def waitpid(pid, flags):
            if flags == os.WNOHANG and first[0]:
                first[0] = False
                self.assertTrue(select.select([ready_r], [], [], 5)[0], "portal child did not reach boundary")
                self.assertEqual(os.read(ready_r, 1), b"R")
                if operation == "interrupt":
                    raise interruption
            return real_wait(pid, flags)
        source = ("import os\nprint('actual portal child', flush=True)\nos.write(%d,b'R')\nos.read(%d,1)\n" % (ready_w, gate_r)).encode()
        error, result, owner_reaped = None, None, False
        try:
            with mock.patch.object(os, "fork", side_effect=fork), mock.patch.object(os, "setsid", side_effect=setsid), \
                 mock.patch.object(os, "open", side_effect=open_stream), mock.patch.object(os, "close", side_effect=close_stream), \
                 mock.patch.object(os, "waitpid", side_effect=waitpid), \
                 mock.patch.dict(self.p.LIMITS, wall_seconds=0 if operation == "timeout" else 120):
                try:
                    result = self.p.execute(source, event / "constructed.py", event, 8 * 1024 * 1024)
                except BaseException as exc:
                    error = exc
            try:
                waited = real_wait(child["pid"], os.WNOHANG)
            except ChildProcessError:
                owner_reaped = True
            streams_closed = []
            for fd in stream_fds:
                try:
                    os.fstat(fd)
                except OSError:
                    streams_closed.append(True)
                else:
                    streams_closed.append(False)
            record = dict(operation=operation, before_setsid=before_setsid, owner_reaped=owner_reaped,
                          error=None if error is None else type(error).__name__, same_interruption=error is interruption,
                          exit_bytes=(event / "exit-code.txt").read_text() if (event / "exit-code.txt").exists() else None,
                          result_exit=None if result is None else result[0], timed_out=None if result is None else result[2],
                          streams_closed=streams_closed)
            (event / "control-result.json").write_text(json.dumps(record, indent=2) + "\n")
            self.assertTrue(owner_reaped, "portal observer left its child running or unreaped")
            self.assertEqual(record["exit_bytes"], "-9\n")
            self.assertEqual(streams_closed, [True, True])
            if not before_setsid:
                self.assertEqual((event / "stdout.log").read_bytes(), b"actual portal child\n")
            if operation.startswith("interrupt"):
                self.assertIs(error, interruption)
            else:
                self.assertIsNone(error)
                self.assertEqual((result[0], result[2]), (-9, True))
        finally:
            if child and not owner_reaped:
                try:
                    os.kill(child["pid"], signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    real_wait(child["pid"], 0)
                except ChildProcessError:
                    pass
            for fd in (gate_r, gate_w, ready_r, ready_w):
                os.close(fd)
            for fd in stream_fds:
                try:
                    real_close(fd)
                except OSError:
                    pass

    def test_interruption_terminates_owned_child_before_and_after_setsid(self):
        for before in (False, True):
            with self.subTest(before_setsid=before):
                self.lifecycle("interrupt", before)

    def test_timeout_terminates_child_before_process_group_exists(self):
        self.lifecycle("timeout", True)

    def test_interruption_while_parent_closes_streams_reaps_child_and_closes_fds(self):
        self.lifecycle("interrupt-close", True)


def consumer_boundary_cases(directory):
    directory.mkdir(parents=True)
    suite = unittest.TestSuite()
    for cases in (ScopedConsumerBoundaryCases, PortalObserverBoundaryCases):
        cases.evidence_root = directory / cases.__name__
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cases))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful(), "consumer evidence/lifecycle controls failed"


def fixture_capture_environment_cases(directory):
    """Outer capture destinations never belong to independent child fixtures."""
    directory.mkdir()
    bindir = directory / "bin"
    bindir.mkdir()
    report = directory / "child-environment.jsonl"
    probe = directory / "probe.py"
    probe.write_text(
        "import json, os, sys\nfrom pathlib import Path\n"
        "keys = sorted(k for k in os.environ if k.startswith('REPRO_RETAINED_') or k in "
        "('REPRO_SOURCE_REF', 'R0035_REPRO_EVENT_CAPTURE_DIR', 'IMPLEMENTAUDIT_PORTAL_CAPTURE'))\n"
        "with Path(" + repr(str(report)) + ").open('a') as stream:\n"
        "    stream.write(json.dumps(dict(argv=sys.argv[1:], capture_keys=keys, "
        "sentinel=os.environ.get('FIXTURE_CAPTURE_SENTINEL'))) + '\\n')\n")
    launcher = bindir / "python"
    launcher.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " -I -S -B " +
                        shlex.quote(str(probe)) + ' "$@"\n')
    launcher.chmod(0o755)
    environment = dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ["PATH"],
                       FIXTURE_CAPTURE_SENTINEL="unrelated environment preserved",
                       REPRO_SOURCE_REF="HEAD", R0035_REPRO_EVENT_CAPTURE_DIR=str(directory / "outer-events"),
                       IMPLEMENTAUDIT_PORTAL_CAPTURE=str(directory / "outer-portal-request.json"))
    for role in ("ASSET_A", "ASSET_B", "CHECKSUMS_A", "CHECKSUMS_B", "PLUGIN_A", "PLUGIN_B"):
        environment["REPRO_RETAINED_" + role] = str(directory / ("outer-" + role))
    environment["REPRO_RETAINED_UNDECLARED"] = ""
    process = run_command(["bash", str(ROOT / "tests/work-graph-verifier.test.sh")],
                          cwd=directory, env=environment, capture_output=True)
    assert process.returncode == 0, ("fixture capture environment boundary", process.stdout, process.stderr)
    rows = [json.loads(line) for line in report.read_text().splitlines()]
    observed_banks = [row["argv"][0] for row in rows]
    expected_banks = [
        "tests/work-graph-verifier-cases.py", "tests/work-graph-stream-cases.py",
        "tests/work-graph-verifier-transport-cases.py",
        "tests/work-graph-prefix-cases.py", "tests/work-graph-registry-cases.py",
        "tests/work-graph-repro-events-cases.py", "tests/work-graph-correspondence-preflight-cases.py",
        "tests/work-graph-historical-fixture-cases.py",
        "tests/work-graph-audit-spec-cases.py", "tests/work-graph-andon-cases.py",
        "tests/work-graph-finite-batch-cases.py", "tests/work-graph-finite-entry-cases.py",
        "tests/work-graph-finite-next-cases.py", "tests/work-graph-topology-cases.py",
        "tests/work-graph-recursive-cases.py", "tests/work-graph-literal-cases.py",
        "tests/work-graph-planning-cases.py", "tests/work-graph-routing-cases.py",
        "tests/work-graph-audit-routing-cases.py",
        "tests/work-graph-safeguard-cases.py",
        "tests/work-graph-installed-cases.py",
        "tests/work-graph-planner-copy-cases.py",
        "tests/work-graph-fanout-cases.py",
        "tests/work-graph-skill-layout-cases.py",
        "tests/work-graph-native-integration-cases.py",
        "tests/work-graph-audit-retention-cases.py",
        "tests/work-graph-audit-object-contract-cases.py",
        "tests/work-graph-claim-boundary-cases.py",
        "tests/work-graph-terminology-cases.py",
        "tests/work-graph-lean-discipline-cases.py",
        "tests/work-graph-internal-routing-cases.py",
        "tests/work-graph-bootstrap-budget-cases.py",
        "tests/work-graph-respec-impact-set-cases.py",
        "tests/work-graph-package-shape-claims-cases.py",
        "tests/work-graph-mini-audit-loop-cases.py",
        "tests/work-graph-action-selection-cases.py",
        "tests/work-graph-custody-append-cases.py",
        "tests/work-graph-readme-effect-cases.py"]
    assert observed_banks == expected_banks, ("fixture bank population or order", observed_banks, expected_banks)
    assert all(not row["capture_keys"] for row in rows), ("outer capture escaped into child fixture", rows)
    assert all(row["sentinel"] == "unrelated environment preserved" for row in rows)


def main():
    global RETAIN
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retain-fixtures", type=Path)
    parser.add_argument("--canonical-task-only", action="store_true")
    parser.add_argument("--portal-only", action="store_true")
    parser.add_argument("--portal-receiving", type=Path)
    parser.add_argument("--consumer-only", action="store_true")
    options = parser.parse_args()
    if options.portal_only and options.portal_receiving is not None:
        parser.error("portal-only and portal-receiving are mutually exclusive")
    if options.consumer_only and (options.portal_only or options.portal_receiving is not None):
        parser.error("consumer-only cannot be combined with portal controls")
    if options.retain_fixtures is not None:
        RETAIN = options.retain_fixtures.resolve()
        RETAIN.mkdir(parents=True, exist_ok=False)
        (RETAIN / "commands").mkdir()
        (RETAIN / "objects").mkdir()
        shutil.copyfile(__file__, RETAIN / "harness-source.py")
    if options.canonical_task_only:
        with fixture_directory() as td:
            canonical_task_acceptance(Path(td))
        return
    if options.consumer_only:
        with fixture_directory() as td:
            consumer_boundary_cases(Path(td) / "consumer-boundaries")
        print("work-graph-verifier: finite consumer evidence/lifecycle controls passed")
        return
    if options.portal_receiving is not None:
        with fixture_directory() as td:
            portal_receiving_cases(Path(td) / "portal-receiving", options.portal_receiving.resolve())
        print("work-graph-verifier: strict portal receiving controls passed against an intact historical capture")
        return
    if options.portal_only:
        with fixture_directory() as td:
            portal_capture_cases(Path(td))
        print("work-graph-verifier: finite actual portal capture controls passed")
        return
    current = (ROOT / "scripts/verify-package.sh").read_bytes()
    selective_policy(current)
    tests = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("*.test.sh"))
    # This independent source slice deliberately awaits its separate registry
    # patch. Mapping the declared registry still succeeds, while a required
    # whole-test-population comparison exposes the exact missing registration.
    registered = wg.verifier_registered_tests_v1(current)
    mapping = wg.compile_verifier_graph_v1(current, registered, {"scope": "constructed"})
    assert b"".join(n["source"].encode() for n in mapping["nodes"]) == current
    assert mapping["covered_bytes"] == len(current)
    assert mapping["nodes"][0]["kind"] == "COMPOSED_PRELUDE"
    assert mapping["nodes"][-1]["kind"] == "TERMINAL"
    assert len(mapping["test_nodes"]) == len(registered)
    if tests != sorted(registered):
        reject(lambda: wg.compile_verifier_graph_v1(current, tests, {}), "registration")
    drift = current.replace(b"bash tests/lean-discipline.test.sh\n", b"bash tests/lean-discipline.test.sh\nbash tests/lean-discipline.test.sh\n")
    reject(lambda: wg.compile_verifier_graph_v1(drift, registered, {}), "duplicate")
    drift = current.replace(b"git diff --check\n", b"touch undeclared-global-write\n")
    reject(lambda: wg.compile_verifier_graph_v1(drift, registered, {}), "grammar")
    drift = current.replace(b"bash tests/lean-discipline.test.sh\n", b"")
    reject(lambda: wg.compile_verifier_graph_v1(drift, registered, {}), "registration")

    # Preserve order, shell globals, terminal stdout/stderr and legacy fail-fast
    # in an actually executed held-out registry. No hand-written PASS oracle.
    with fixture_directory() as td:
        canonical_task_acceptance(Path(td) / "canonical-task")
        fixture_capture_environment_cases(Path(td) / "fixture-capture-environment")
        scoped_root_identity_cases(Path(td) / "scoped-root-identity")
        consumer_boundary_cases(Path(td) / "consumer-boundaries")
        root = Path(td) / "repo"
        (root / "scripts").mkdir(parents=True)
        (root / "tests").mkdir()
        run_command(["git", "init", "-q", str(root)], check=True)
        shutil.copyfile(ROOT / "scripts/run-work-graph-verifier.sh", root / "scripts/run-work-graph-verifier.sh")
        shutil.copyfile(ROOT / "scripts/qualify-work-graph-verifier.py", root / "scripts/qualify-work-graph-verifier.py")
        (root / "skills/implementaudit/scripts").mkdir(parents=True)
        shutil.copyfile(ROOT / "skills/implementaudit/scripts/compile-work-graph.py", root / "skills/implementaudit/scripts/compile-work-graph.py")
        (root / "scripts/generate-readme-diagrams.sh").write_text("#!/bin/bash\nprintf 'first\\n'\n")
        prelude = ('#!/usr/bin/env bash\nset -euo pipefail\n'
                   'repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"\n'
                   'cd "$repo_root"\n'
                   'shared_state="kept in one shell"\n'
                   'trap \'printf "cleanup\\n" >&2\' EXIT\n\n')
        tail = ('bash scripts/generate-readme-diagrams.sh --check\n'
                'bash tests/sample.test.sh "$shared_state"\n'
                'git diff --check\n\n'
                "printf 'verify-package: ok\\n'\n")
        registry = (prelude + tail).encode()
        (root / "scripts/verify-package.sh").write_bytes(registry)
        mapping = wg.compile_verifier_graph_v1(registry, ["tests/sample.test.sh"], {})
        command_file = Path(td) / "commands.bin"
        command_file.write_bytes(wg.verifier_command_stream_v1(mapping, registry))
        for code in (0, 9):
            (root / "tests/sample.test.sh").write_text('#!/bin/bash\nprintf \'%s\\n\' "$1"\nprintf \'diagnostic\\n\' >&2\nexit ' + str(code) + '\n')
            legacy = run_command(["bash", "scripts/verify-package.sh"], cwd=root, capture_output=True)
            trace = Path(td) / ("trace-" + str(code))
            dag = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(command_file), str(trace), str(len(mapping["nodes"])), hashlib.sha256(command_file.read_bytes()).hexdigest()], cwd=root, capture_output=True)
            assert (legacy.stdout, legacy.stderr, legacy.returncode) == (dag.stdout, dag.stderr, dag.returncode), (legacy, dag)
            assert legacy.returncode == code
            events = trace.read_text().splitlines()
            assert len([e for e in events if e.endswith("\tSTART")]) == (len(mapping["nodes"]) if code == 0 else 3)
            if code:
                assert b"verify-package: ok" not in dag.stdout
                assert not events[-1].endswith("\tPASS")
        # The framing descriptor must never become a tested command's stdin.
        (root / "tests/sample.test.sh").write_text('#!/bin/bash\nIFS= read -r value\nprintf \'stdin=%s\\n\' "$value"\n')
        legacy = run_command(["bash", "scripts/verify-package.sh"], cwd=root, input=b"USER_INPUT\n", capture_output=True)
        dag = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(command_file), str(Path(td) / "stdin-trace"), str(len(mapping["nodes"])), hashlib.sha256(command_file.read_bytes()).hexdigest()], cwd=root, input=b"USER_INPUT\n", capture_output=True)
        assert (legacy.stdout, legacy.stderr, legacy.returncode) == (dag.stdout, dag.stderr, dag.returncode), (legacy, dag)
        assert legacy.returncode == 0 and b"stdin=USER_INPUT\n" in legacy.stdout
        # Replace a regular stream path after its validating Python process
        # returns. Execution must use the retained validated bytes, not reopen
        # the path. This is a harmless marker mutation in an isolated fixture.
        original_stream = command_file.read_bytes()
        replacement = Path(td) / "replacement.bin"
        replacement.write_bytes(original_stream.replace(b"printf 'verify-package: ok\\n'\n", b"printf 'MUTATED_FRAME_EXECUTED\\n'\n"))
        test_bin = Path(td) / "bin"
        test_bin.mkdir()
        proxy = test_bin / "python"
        proxy.write_text("#!/bin/bash\nset -e\n" + shlex.quote(sys.executable) + ' "$@"\n' + shlex.join(["cp", str(replacement), str(command_file)]) + "\n")
        proxy.chmod(0o755)
        replaced = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(command_file), str(Path(td) / "replaced-trace"), str(len(mapping["nodes"])), hashlib.sha256(original_stream).hexdigest()], cwd=root, input=b"USER_INPUT\n", capture_output=True, env=dict(os.environ, PATH=str(test_bin) + os.pathsep + os.environ["PATH"]))
        assert (legacy.stdout, legacy.stderr, legacy.returncode) == (replaced.stdout, replaced.stderr, replaced.returncode), replaced
        assert command_file.read_bytes() == replacement.read_bytes()
        command_file.write_bytes(original_stream)
        # Validate the entire frame population before any node can execute.
        frames = original_stream.split(b"\0")
        corruptions = [original_stream + b"EXTRA_UNTERMINATED_NODE", original_stream[:-1],
                       original_stream + b"EXTRA\0", original_stream + b"\0\0",
                       b"\0" + original_stream, b"\0".join(frames[2:4] + frames[:2] + frames[4:])]
        for index, data in enumerate(corruptions):
            damaged_stream = Path(td) / ("damaged-" + str(index))
            damaged_stream.write_bytes(data)
            result = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(damaged_stream), str(Path(td) / ("bad-trace-" + str(index))), str(len(mapping["nodes"])), hashlib.sha256(data).hexdigest()], cwd=root, capture_output=True)
            assert result.returncode == 2 and not result.stdout, result
        result = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(command_file), str(Path(td) / "wrong-digest-trace"), str(len(mapping["nodes"])), "0" * 64], cwd=root, capture_output=True)
        assert result.returncode == 2 and not result.stdout
        fifo = Path(td) / "not-a-regular-stream"
        os.mkfifo(fifo)
        refused = run_command(["bash", "scripts/run-work-graph-verifier.sh", str(fifo), str(Path(td) / "fifo-trace"), str(len(mapping["nodes"])), hashlib.sha256(original_stream).hexdigest()], cwd=root, capture_output=True, timeout=3)
        assert refused.returncode == 2 and not refused.stdout
        # Exercise both actual driver routes through their terminal JSON write.
        # Captures live outside the source tree and every command is tiny.
        for code in (0, 9):
            (root / "tests/sample.test.sh").write_text("#!/bin/bash\nprintf 'sample\\n'\nexit " + str(code) + "\n")
            run_command(["git", "add", "."], cwd=root, check=True)
            run_command(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture " + str(code)], cwd=root, check=True)
            captures = []
            for mode in ("legacy", "dag"):
                output = Path(td) / ("capture-" + mode + "-" + str(code))
                result = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", mode, str(output)], cwd=root, capture_output=True)
                assert result.returncode == code, (result.stdout, result.stderr)
                record = json.loads((output / "result.json").read_bytes())
                assert record["exit"] == code and type(record["elapsed_ms"]) is int
                assert (output / "exit-code.txt").read_text() == str(code) + "\n"
                captures.append(output)
            comparison = Path(td) / ("comparison-" + str(code) + ".json")
            result = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "compare", *map(str, captures), str(comparison)], cwd=root, capture_output=True)
            assert result.returncode == 0, (result.stdout, result.stderr)
            if code == 0:
                for index, field in enumerate(("graph_digest", "mapping_digest", "mapped_source", "mapped_nodes", "node_population", "stdout_sha256", "stderr_sha256", "exit", "missing_exit")):
                    bad = Path(td) / ("inconsistent-" + field)
                    shutil.copytree(captures[1], bad)
                    record = json.loads((bad / "result.json").read_bytes())
                    if field in {"graph_digest", "stdout_sha256", "stderr_sha256"}:
                        record[field] = "0" * 64
                    elif field in {"mapping_digest", "mapped_source"}:
                        mapped = json.loads((bad / "mapping.json").read_bytes())
                        if field == "mapping_digest":
                            mapped["digest"] = "0" * 64
                        else:
                            mapped["nodes"][0]["source"] += "# changed command\n"
                        (bad / "mapping.json").write_text(json.dumps(mapped))
                    elif field == "mapped_nodes":
                        record["mapped_nodes"] += 1
                    elif field == "node_population":
                        record["nodes"].append(copy.deepcopy(record["nodes"][0]))
                    elif field == "exit":
                        (bad / "exit-code.txt").write_text("7\n")
                    else:
                        (bad / "exit-code.txt").unlink()
                    (bad / "result.json").write_text(json.dumps(record))
                    checked = run_command([sys.executable, "-B", "scripts/qualify-work-graph-verifier.py", "compare", str(captures[0]), str(bad), str(Path(td) / ("inconsistent-result-%d.json" % index))], cwd=root, capture_output=True)
                    assert checked.returncode in {1, 2}, (field, checked.stdout, checked.stderr)
                trace_integrity_cases(root, Path(td), captures)
        capture_boundary_cases(root, Path(td), registry, prelude, tail)
        engine_boundary_cases(root, Path(td))
        extended_capture_cases(Path(td))
        portal_capture_cases(Path(td))
        # A later recording error must not erase the nested process exit/logs.
        driver_spec = importlib.util.spec_from_file_location("capture_fixture", root / "scripts/qualify-work-graph-verifier.py")
        driver = importlib.util.module_from_spec(driver_spec)
        driver_spec.loader.exec_module(driver)
        encode = driver.WG.canonical_json_v1
        def fail_result(value):
            if isinstance(value, dict) and value.get("schema") in {"implementaudit.verifier-run.v1", "implementaudit.verifier-run.v2"}:
                raise driver.WG.WorkGraphError("injected recording failure")
            return encode(value)
        driver.WG.canonical_json_v1 = fail_result
        output = Path(td) / "capture-recording-failure"
        try:
            driver.run("legacy", output)
        except driver.WG.WorkGraphError as exc:
            assert "injected recording failure" in str(exc)
        else:
            raise AssertionError("missing injected failure")
        assert (output / "exit-code.txt").read_text() == "9\n"
        assert b"sample\n" in (output / "stdout.log").read_bytes()
        damaged = copy.deepcopy(mapping)
        damaged["nodes"].pop()
        reject(lambda: wg.verifier_command_stream_v1(damaged, registry), "digest")
        reject(lambda: wg.verifier_command_stream_v1(mapping, registry + b"\n"), "stale")
    print("work-graph-verifier: complete registry byte partition; positive/fail-fast raw streams and exit match")
    print("work-graph-verifier.test: ok")


if __name__ == "__main__":
    main()
