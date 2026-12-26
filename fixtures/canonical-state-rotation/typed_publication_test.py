#!/usr/bin/env python3
"""Typed-pair producer controls: pure preparation and real-Git claim-owner publication."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[2]
# Mutation runs substitute a mutated copy of the owner scripts; normal runs use the source.
SCRIPTS = pathlib.Path(os.environ.get("TYPED_SCRIPTS_UNDER_TEST") or ROOT / "skills/implementaudit/scripts")
HERE = pathlib.Path(__file__).resolve().parent
START_PROFILES_CHILD = "--start-profiles-child"
FRESH_PROCESS_CHILD = "TYPED_FRESH_PROCESS_CHILD"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CompilerSource:
    """Constructed source commit plus separate target; actual pre-start issuer.

    This is an isolated owner domain for the regression, never a native source
    entitlement. Full subjects reuse its frozen committed bytes; small compiler
    probes use their own source commit and do not replace the real owner gate.
    """

    def __init__(self, case, root, *, probe=None):
        self.case, self.repo = case, pathlib.Path(root)
        self.repo.mkdir()
        self.scripts = self.repo / "skills/implementaudit/scripts"
        if probe is None:
            shutil.copytree(SCRIPTS, self.scripts, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "skills/implementaudit/templates", self.scripts.parent / "templates")
        else:
            self.scripts.mkdir(parents=True)
            for name in ("claim-run-rotation.py", "canonical_custody.py", "canonical_typed_pair.py"):
                shutil.copy2(SCRIPTS / name, self.scripts / name)
            (self.scripts / "compile-work-graph.py").write_bytes(probe)
        self.provisioner = self.repo / "scripts/native-entry-provision.py"
        self.provisioner.parent.mkdir()
        shutil.copy2(ROOT / "scripts/native-entry-provision.py", self.provisioner)
        self.template = self.provisioner.read_bytes()
        self.route = self.repo / "source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py"
        self.route.parent.mkdir(parents=True)
        self.manifest = self.repo / "source-peers/route-graph/SOURCE_MANIFEST.json"
        if probe is None:
            shutil.copy2(ROOT / self.route.relative_to(self.repo), self.route)
            shutil.copy2(ROOT / self.manifest.relative_to(self.repo), self.manifest)
            row = next(row for row in json.loads(self.manifest.read_bytes())["files"]
                       if row.get("materialized_path") == "skills/implementaudit/scripts/compile-work-graph.py")
            mode = row["mode"]
        else:
            self.route.write_bytes(b"OBSERVED_COMPILER = 'route-admitted'\n")
            mode = "100644"
            row = {"path": self.route.relative_to(self.repo).as_posix(),
                   "materialized_path": "skills/implementaudit/scripts/compile-work-graph.py",
                   "bytes": self.route.stat().st_size, "sha256": hashlib.sha256(self.route.read_bytes()).hexdigest(),
                   "mode": mode}
            self.manifest.write_bytes(json.dumps({"schema": "implementaudit.repository-source-peer-manifest.v1",
                                                 "files": [row]}, sort_keys=True).encode())
        (self.repo / "fixture.txt").write_text("Constructed typed source subject.\n")
        self.git("init", "-q")
        self.git("config", "user.name", "constructed typed admission")
        self.git("config", "user.email", "typed-admission@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("add", ".")
        self.git("update-index", "--chmod=" + ("+x" if mode == "100755" else "-x"),
                 self.route.relative_to(self.repo).as_posix())
        self.commit()

    def git(self, *args, data=None):
        result = command(["git", *args], self.repo, data)
        self.case.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode().strip()

    def commit(self):
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "constructed admission source")
        self.head = self.git("rev-parse", "HEAD")
        self.tree = self.git("rev-parse", "HEAD^{tree}")

    def checkout(self, target, *, variant="canonical"):
        target = pathlib.Path(target)
        result = command(["git", "clone", "-q", "--no-hardlinks", "-c", "core.autocrlf=false", self.repo, target],
                         self.repo)
        self.case.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        for key, value in (("user.name", "constructed typed publication"),
                           ("user.email", "typed-publication@example.invalid"), ("core.autocrlf", "false")):
            result = command(["git", "config", key, value], target)
            self.case.assertEqual(result.returncode, 0, result.stderr.decode())
        if variant == "route-materialized":
            shutil.copyfile(self.route, target / "skills/implementaudit/scripts/compile-work-graph.py")
        return target

    def issue(self, target, *, variant="canonical", decision="constructed:compiler-regression", out=None,
              commit=None, execute=True):
        target = pathlib.Path(target)
        if out is None:
            out = target / "compiler-selection/typed-compiler-admission.json"
            out.parent.mkdir(exist_ok=True)
        argv = [sys.executable, "-B", self.provisioner, "select-typed-compiler", "--target", target,
                "--source-commit", self.head if commit is None else commit, "--variant", variant,
                "--owner-decision-locator", decision, "--out", out]
        if execute:
            argv.append("--execute")
        return pathlib.Path(out), command(argv, self.repo)

    def select(self, target, **options):
        path, result = self.issue(target, **options)
        self.case.assertEqual(result.returncode, 0, result.stdout.decode() + result.stderr.decode())
        selected = json.loads(result.stdout)
        self.case.assertEqual(selected["status"], "TYPED_COMPILER_SELECTED")
        self.case.assertEqual((selected["selection"]["source_commit"], selected["selection"]["source_tree"]),
                             (self.head, self.tree))
        return path, selected


_FROZEN_SOURCE = None


def frozen_source(case):
    """One immutable constructed commit per process; no product pin is patched."""
    global _FROZEN_SOURCE
    if _FROZEN_SOURCE is None:
        temporary = tempfile.TemporaryDirectory(prefix="typed-source-", dir=HERE)
        source = CompilerSource(case, pathlib.Path(temporary.name) / "source")
        source.temporary = temporary
        source.input_binding = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in
                                (SCRIPTS / "claim-run-rotation.py", SCRIPTS / "canonical_typed_pair.py",
                                 SCRIPTS / "compile-work-graph.py", ROOT / "scripts/native-entry-provision.py",
                                 ROOT / "source-peers/route-graph/SOURCE_MANIFEST.json")}
        _FROZEN_SOURCE = source
    source = _FROZEN_SOURCE
    source.case = case
    for path, digest in source.input_binding.items():
        case.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest,
                         "fixture source changed during this test process: " + str(path))
    return source


def tearDownModule():
    global _FROZEN_SOURCE
    if _FROZEN_SOURCE is not None:
        _FROZEN_SOURCE.temporary.cleanup()
        _FROZEN_SOURCE = None


class CompilerAdmission(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="typed-admission-", dir=HERE)
        self.addCleanup(temporary.cleanup)
        self.root = pathlib.Path(temporary.name)
        self.raw = b"OBSERVED_COMPILER = 'admitted'\n"
        self.source = CompilerSource(self, self.root / "source", probe=self.raw)
        self.target = self.source.checkout(self.root / "target")
        self.scripts = self.target / "skills/implementaudit/scripts"
        self.compiler = self.scripts / "compile-work-graph.py"
        self.record, self.selection = self.source.select(self.target)
        self.digest = self.selection["admission_pin"]["sha256"]
        self.owner_path = self.target / "scripts/native-entry-provision.py"
        self.owner = load("typed_claim_admission_" + self.root.name, self.scripts / "claim-run-rotation.py")
        self.provisioner = load("typed_fixture_issuer_" + self.root.name, self.source.provisioner)
        self.context = {"repo": self.target}

    def owner_record(self, value=None, *, raw=None):
        """A malformed independent-owner decision, distinct from caller env input."""
        if raw is None:
            raw = self.owner.canonical(value)
        self.record.write_bytes(raw)
        pin = self.provisioner.pin_of(self.record, raw)
        self.owner_path.write_bytes(self.provisioner.with_pin(self.source.template, "TYPED_COMPILER_SELECTION_PIN", pin))
        self.digest = pin["sha256"]

    def execute(self):
        with self.owner._typed_compiler_admission(self.context) as admission:
            return self.owner._load_typed_compiler(admission)

    def refuses(self, code):
        with self.assertRaisesRegex(self.owner.RotationError, "^" + code + ":"):
            self.execute()

    def test_admitted_bytes_execute_and_identity_is_recorded(self):
        captured = []
        read = self.owner.PinnedFile.read

        def count_reads(pinned):
            if pinned.path == self.compiler:
                captured.append(pinned.path)
            return read(pinned)

        with mock.patch.object(self.owner.PinnedFile, "read", count_reads):
            compiler, identity = self.execute()
        self.assertEqual(captured, [self.compiler])
        self.assertEqual(compiler.OBSERVED_COMPILER, "admitted")
        sources = self.owner._typed_sources(identity)
        self.assertEqual(sources["compiler_bytes"], len(self.raw))
        self.assertEqual(sources["compiler_sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(sources["compiler_admission_sha256"], self.digest)
        self.assertEqual(sources["compiler_selection"], json.loads(self.record.read_bytes()))
        self.assertEqual(sources["compiler_selection"]["variant"], "canonical")

    def test_route_materialized_compiler_uses_the_unique_committed_row(self):
        target = self.source.checkout(self.root / "route-target", variant="route-materialized")
        _, selected = self.source.select(target, variant="route-materialized")
        owner = load("typed_route_admission_" + self.root.name,
                     target / "skills/implementaudit/scripts/claim-run-rotation.py")
        with owner._typed_compiler_admission({"repo": target}) as admission:
            compiler, identity = owner._load_typed_compiler(admission)
        self.assertEqual(compiler.OBSERVED_COMPILER, "route-admitted")
        self.assertEqual(identity["compiler_selection"], selected["selection"])
        self.assertEqual(selected["selection"]["manifest"]["blob_oid"],
                         self.source.git("rev-parse", self.source.head + ":source-peers/route-graph/SOURCE_MANIFEST.json"))

    def test_actual_route_source_compiles_graph_through_issued_admission(self):
        source = frozen_source(self)
        target = source.checkout(self.root / "actual-route-target", variant="route-materialized")
        _, selected = source.select(target, variant="route-materialized")
        owner = load("typed_actual_route_" + self.root.name,
                     target / "skills/implementaudit/scripts/claim-run-rotation.py")
        with owner._typed_compiler_admission({"repo": target}) as admission:
            compiler, identity = owner._load_typed_compiler(admission)
            projection = compiler.compile_frontier_projection(raw_facts(fixture_graph()))
        self.assertEqual(projection["population"], 4)
        self.assertEqual(identity["compiler_sha256"], hashlib.sha256(source.route.read_bytes()).hexdigest())
        self.assertEqual(identity["compiler_selection"], selected["selection"])

    def test_historical_digest_only_intent_needs_no_current_admission(self):
        # Explicit structural legacy specimen; not claimed as a recovered real
        # historical publication or independent present retry authority.
        self.record.unlink()
        self.compiler.unlink()
        self.owner._verify_retained_typed_compiler(self.context, {
            "schema": "implementaudit.typed-pair-publication.v1", "sources": {"compiler_sha256": "ab" * 32}})

    def test_real_precut_intent_reads_unchanged_without_current_compiler_or_selection(self):
        # Recovered from the preceding adjudicator's experiment, not recreated
        # by this test and not presented as a native DG18 publication.
        raw = (HERE / "v2/typed-precut-intent.json").read_bytes()
        self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                         (3741, "1acd6e39cba35e726791dc91ba1d0ed5cf93d297f817f68f9d272dcf1ff40264"))
        original = json.loads(raw)
        result = command(["git", "hash-object", "-w", "--stdin"], self.target, raw)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        oid = result.stdout.decode().strip()
        self.assertEqual(oid, "3fb563c684bc6dfb9e21c3c3e28f18559c43766b")
        context = dict(repo=self.target, **{key: original[key] for key in
                                           ("controller", "claim_id", "run_root_identity")})
        ref = self.owner._typed_publication_ref(context, original["target_epoch"])
        updated = command(["git", "update-ref", ref, oid], self.target)
        self.assertEqual(updated.returncode, 0, updated.stderr.decode())
        self.record.unlink()
        self.compiler.unlink()
        self.owner_path.unlink()
        with mock.patch.object(self.owner, "_load_typed_compiler", side_effect=AssertionError("current compiler consulted")), \
                mock.patch.object(self.owner, "_typed_compiler_admission", side_effect=AssertionError("current admission consulted")):
            read_oid, read_record, chain = self.owner._typed_read_intent(
                context, self.owner._load_typed_pair_module(), original["target_epoch"])
        self.assertEqual((read_oid, read_record, chain), (oid, original, [original]))
        self.assertEqual(command(["git", "cat-file", "blob", oid], self.target).stdout, raw)

    def test_missing_record(self):
        self.record.unlink()
        self.refuses("COMPILER_ADMISSION_MISSING")

    def test_unselected_fixed_owner_refuses_even_with_both_ambient_values(self):
        self.owner_path.write_bytes(self.source.template)
        with mock.patch.dict(os.environ, {"IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION": str(self.record),
                                        "IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION_SHA256": self.digest}):
            self.refuses("COMPILER_ADMISSION_MISSING")

    def test_missing_fixed_owner(self):
        self.owner_path.unlink()
        self.refuses("COMPILER_ADMISSION_MISSING")

    def test_unreadable_record(self):
        self.record.unlink()
        self.record.mkdir()
        self.refuses("COMPILER_ADMISSION_INVALID")

    def test_malformed_record(self):
        self.owner_record(raw=b'{"bytes": 1, "bytes": 2}')
        self.refuses("COMPILER_ADMISSION_INVALID")

    def test_length_mismatch(self):
        self.compiler.write_bytes(self.raw + b"#")
        self.refuses("COMPILER_LENGTH_MISMATCH")

    def test_sha_mismatch(self):
        self.compiler.write_bytes(self.raw.replace(b"admitted", b"rejected"))
        self.refuses("COMPILER_SHA_MISMATCH")

    def test_hard_link_alias(self):
        os.link(self.compiler, self.root / "alias")
        self.refuses("COMPILER_PATH_REFUSED")

    def test_outside_symlink(self):
        outside = self.root / "outside.py"
        self.compiler.rename(outside)
        try:
            self.compiler.symlink_to(outside)
        except OSError as exc:
            self.skipTest(f"symlink support unavailable: {exc}")
        self.refuses("COMPILER_PATH_REFUSED")

    def test_change_after_capture_is_refused_before_execution(self):
        marker = self.root / "executed"
        probe = f"open({str(marker)!r}, 'wb').close()\n".encode()
        # Select a new constructed source commit through the actual issuer.
        (self.source.scripts / "compile-work-graph.py").write_bytes(probe)
        self.source.git("add", "skills/implementaudit/scripts/compile-work-graph.py")
        self.source.commit()
        target = self.source.checkout(self.root / "capture-target")
        self.source.select(target)
        self.compiler = target / "skills/implementaudit/scripts/compile-work-graph.py"
        self.owner = load("typed_capture_admission_" + self.root.name, self.compiler.with_name("claim-run-rotation.py"))
        self.context = {"repo": target}
        compile_source = compile
        changed = []

        def replace_after_capture(*args, **kwargs):
            result = compile_source(*args, **kwargs)
            try:
                self.compiler.write_bytes(probe + b"# changed")
                changed.append("content")
            except PermissionError:
                # Windows custody holds the capture without write sharing, so the
                # test's own write must not be mistaken for detection: change
                # the retained identity's metadata instead.
                info = self.compiler.stat()
                os.utime(self.compiler, ns=(info.st_atime_ns, info.st_mtime_ns + 5_000_000_000))
                changed.append("metadata")
            return result

        with mock.patch.object(self.owner, "compile", side_effect=replace_after_capture, create=True):
            self.refuses("COMPILER_CAPTURE_CHANGED")
        self.assertEqual(len(changed), 1)
        self.assertFalse(marker.exists())

    def test_compiler_cannot_substitute_its_own_record(self):
        marker = self.root / "executed"
        probe = f"open({str(marker)!r}, 'wb').close()\n".encode()
        self.compiler.write_bytes(probe)
        # The exact review exploit controls compiler + manifest + both env
        # values, but cannot change the independently selected owner's slot.
        attacker = self.root / "caller-manifest.json"
        raw = self.owner.canonical({"schema": "implementaudit.typed-compiler-source.v1",
                                    "path": "skills/implementaudit/scripts/compile-work-graph.py",
                                    "bytes": len(probe), "sha256": hashlib.sha256(probe).hexdigest()})
        attacker.write_bytes(raw)
        before = self.owner_path.read_bytes()
        with mock.patch.dict(os.environ, {"IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION": str(attacker),
                                        "IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION_SHA256": hashlib.sha256(raw).hexdigest()}):
            self.refuses("COMPILER_(LENGTH|SHA)_MISMATCH")
        self.assertEqual(self.owner_path.read_bytes(), before)
        self.assertFalse(marker.exists())

    def test_fixed_record_replacement_without_owner_pin_refuses(self):
        self.record.write_bytes(self.record.read_bytes() + b" ")
        self.refuses("COMPILER_ADMISSION_UNTRUSTED")

    def test_owner_code_change_outside_the_one_literal_refuses(self):
        self.owner_path.write_bytes(self.owner_path.read_bytes() + b"\n# unrelated owner edit\n")
        self.refuses("COMPILER_OWNER_UNTRUSTED")

    def test_compiler_mutation_keeps_the_same_typed_pair_module(self):
        fixed = (self.scripts / "canonical_typed_pair.py").read_bytes()
        first = self.owner._load_typed_pair_module()
        second_raw = self.source.route.read_bytes()
        self.compiler.write_bytes(second_raw)
        self.owner_path.write_bytes(self.source.template)
        selected = self.target / "second-selection/typed-compiler-admission.json"
        selected.parent.mkdir()
        self.record, _ = self.source.select(self.target, variant="route-materialized", out=selected)
        second, _ = self.execute()
        self.assertEqual(second.OBSERVED_COMPILER, "route-admitted")
        self.assertIs(self.owner._load_typed_pair_module(), first)
        self.assertFalse(hasattr(first, "_COMPILER_SHA256"))
        self.assertFalse(hasattr(first, "_COMPILER_BYTES"))
        # The typed-pair source carries no value derived from either compiler.
        for raw in (self.raw, second_raw, (SCRIPTS / "compile-work-graph.py").read_bytes()):
            self.assertNotIn(hashlib.sha256(raw).hexdigest().encode(), fixed)
        self.assertNotIn(str(len((SCRIPTS / "compile-work-graph.py").read_bytes())).encode(), fixed)

    def test_non_canonical_record_is_refused(self):
        self.owner_record(raw=json.dumps(json.loads(self.record.read_bytes()), indent=1).encode())
        self.refuses("COMPILER_ADMISSION_INVALID")

    def test_compiler_side_record_without_host_selection_is_not_consulted(self):
        marker = self.root / "executed"
        probe = f"open({str(marker)!r}, 'wb').close()\n".encode()
        self.compiler.write_bytes(probe)
        side = self.scripts / "owner-manifest.json"
        side.write_bytes(self.owner.canonical({"bytes": len(probe), "sha256": hashlib.sha256(probe).hexdigest()}))
        self.owner_path.write_bytes(self.source.template)
        keys = ("IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION", "IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION_SHA256")
        cases = ({}, {keys[0]: str(side)}, {keys[1]: hashlib.sha256(side.read_bytes()).hexdigest()})
        for environment in cases:
            with self.subTest(environment=sorted(environment)), \
                    mock.patch.dict(os.environ, environment):
                for key in keys:
                    if key not in environment:
                        os.environ.pop(key, None)
                self.refuses("COMPILER_ADMISSION_MISSING")
        self.assertFalse(marker.exists())

    def test_foreign_commit_tree_role_and_target_records_refuse_before_execution(self):
        original = json.loads(self.record.read_bytes())
        cases = (("source_commit", "0" * 40), ("source_tree", "0" * 40), ("source_blob", "0" * 40),
                 ("variant", "other-role"), ("target_repo", str(self.root / "foreign")),
                 ("materialized_path", "skills/implementaudit/scripts/another-role.py"))
        for key, value in cases:
            with self.subTest(field=key), mock.patch.object(self.owner, "_exec_typed_module") as execute:
                self.owner_record(dict(original, **{key: value}))
                self.refuses("COMPILER_ADMISSION_(INVALID|UNTRUSTED)")
                execute.assert_not_called()

    def test_issuer_refuses_a_nonexact_source_commit_before_writing(self):
        target = self.source.checkout(self.root / "wrong-commit-target")
        for commit in ("HEAD", "0" * 40):
            with self.subTest(commit=commit):
                path, result = self.source.issue(target, commit=commit)
                self.assertEqual(result.returncode, 2, result.stdout.decode() + result.stderr.decode())
                self.assertFalse(path.exists())
                self.assertEqual((target / "scripts/native-entry-provision.py").read_bytes(), self.source.template)

    def test_issuer_rejects_matching_dirty_claims_before_executing_them(self):
        target = self.source.checkout(self.root / "dirty-target")
        marker = self.root / "dirty-claim-executed"
        path = self.source.scripts / "claim-run-rotation.py"
        dirty = path.read_bytes() + f"\nopen({str(marker)!r}, 'wb').close()\n".encode()
        path.write_bytes(dirty)
        (target / "skills/implementaudit/scripts/claim-run-rotation.py").write_bytes(dirty)
        output, result = self.source.issue(target)
        self.assertEqual(result.returncode, 2, result.stderr.decode())
        self.assertIn(b"TARGET_CORE_DIFFERS_FROM_COMMIT", result.stdout)
        self.assertFalse(marker.exists())
        self.assertFalse(output.exists())

    def test_issuer_refuses_duplicate_or_malformed_route_manifest_rows(self):
        original = json.loads(self.source.manifest.read_bytes())
        cases = (dict(original, files=original["files"] * 2), dict(original, files=[1]))
        for index, manifest in enumerate(cases):
            with self.subTest(case=index):
                self.source.manifest.write_bytes(json.dumps(manifest).encode())
                self.source.git("add", "source-peers/route-graph/SOURCE_MANIFEST.json")
                self.source.commit()
                target = self.source.checkout(self.root / ("bad-route-" + str(index)), variant="route-materialized")
                output, result = self.source.issue(target, variant="route-materialized")
                self.assertEqual(result.returncode, 2, result.stdout.decode() + result.stderr.decode())
                self.assertIn(b"MANIFEST", result.stdout)
                self.assertFalse(output.exists())

    def test_issuer_dry_run_has_no_selection_effect(self):
        target = self.source.checkout(self.root / "dry-target")
        output, result = self.source.issue(target, execute=False)
        self.assertEqual(result.returncode, 0, result.stdout.decode() + result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)["status"], "DRY_RUN_NO_WRITES")
        self.assertFalse(output.exists())
        self.assertEqual((target / "scripts/native-entry-provision.py").read_bytes(), self.source.template)

    def test_issuer_does_not_silently_overwrite_an_existing_selection(self):
        before = self.owner_path.read_bytes(), self.record.read_bytes()
        directory = self.target / "attempted-reselection"
        directory.mkdir()
        output, result = self.source.issue(self.target, out=directory / "typed-compiler-admission.json")
        self.assertEqual(result.returncode, 2, result.stdout.decode() + result.stderr.decode())
        self.assertIn(b"TARGET_ISSUER_NOT_UNSELECTED_TEMPLATE", result.stdout)
        self.assertFalse(output.exists())
        self.assertEqual((self.owner_path.read_bytes(), self.record.read_bytes()), before)

    @unittest.skipUnless(os.name == "nt", "directory junctions are a Windows alias")
    def test_junction_ancestor_is_refused(self):
        linked = self.root / "linked"
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(linked), str(self.scripts)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(made.returncode, 0, made.stderr)
        self.addCleanup(os.rmdir, linked)
        owner = load("typed_claim_admission_junction", linked / "claim-run-rotation.py")
        with self.assertRaisesRegex(owner.RotationError, "^COMPILER_PATH_REFUSED:"):
            with owner._typed_compiler_admission(self.context) as admission:
                owner._load_typed_compiler(admission)


class CompilerAllocation(unittest.TestCase):
    """Actual issuer/capture boundaries plus versioned historical receiving."""
    setUp = CompilerAdmission.setUp
    execute = CompilerAdmission.execute
    owner_record = CompilerAdmission.owner_record
    refuses = CompilerAdmission.refuses

    @staticmethod
    def probe(size):
        raw = b"OBSERVED_COMPILER = 'allocation'\n#"
        return raw + b'x' * (size - len(raw) - 1) + b'\n'

    def test_versioned_record_edges_and_legacy_ceiling(self):
        original = self.selection['selection']
        self.assertEqual(original['schema'], 'implementaudit.typed-compiler-admission.v3')
        for schema, maximum in (('implementaudit.typed-compiler-admission.v2', 262144),
                                ('implementaudit.typed-compiler-admission.v3', 524288)):
            value = dict(original, schema=schema, bytes=maximum)
            self.assertEqual(self.owner._check_typed_compiler_admission(value), value)
            for size in (maximum + 1, 0, -1, True, str(maximum)):
                with self.subTest(schema=schema, size=size), self.assertRaises(self.owner.RotationError):
                    self.owner._check_typed_compiler_admission(dict(value, bytes=size))
        for schema in ('implementaudit.typed-compiler-admission.v4', None, [], True):
            with self.subTest(schema=schema), self.assertRaises(self.owner.RotationError):
                self.owner._check_typed_compiler_admission(dict(original, schema=schema))
        self.owner._typed_compiler_record(262144, original['sha256'])
        with self.assertRaises(self.owner.RotationError):
            self.owner._typed_compiler_record(262145, original['sha256'])

    def test_actual_issuer_and_capture_accept_exact_new_allocation(self):
        raw = self.probe(524288)
        source = CompilerSource(self, self.root / 'ceiling-source', probe=raw)
        target = source.checkout(self.root / 'ceiling-target')
        path, result = source.select(target)
        self.assertEqual(result['selection']['bytes'], 524288)
        self.assertEqual(result['selection']['schema'], 'implementaudit.typed-compiler-admission.v3')
        owner = load('allocation_ceiling_' + self.root.name,
                     target / 'skills/implementaudit/scripts/claim-run-rotation.py')
        with owner._typed_compiler_admission({'repo': target}) as admission:
            compiler, identity = owner._load_typed_compiler(admission)
        self.assertEqual(compiler.OBSERVED_COMPILER, 'allocation')
        self.assertEqual(identity['compiler_bytes'], 524288)
        self.assertEqual(identity['compiler_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(json.loads(path.read_bytes()), result['selection'])

    def test_actual_issuer_refuses_over_allocation_before_selection_write(self):
        source = CompilerSource(self, self.root / 'oversized-source', probe=self.probe(524289))
        target = source.checkout(self.root / 'oversized-target')
        path, result = source.issue(target)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'COMMITTED_MEMBER_BOUND:', result.stdout + result.stderr)
        self.assertFalse(path.exists())
        self.assertEqual((target / 'scripts/native-entry-provision.py').read_bytes(), source.template)

    def test_current_capture_rejects_old_admission_above_its_bound(self):
        record = dict(self.selection['selection'], schema='implementaudit.typed-compiler-admission.v2',
                      bytes=262145)
        self.owner_record(record)
        self.refuses('COMPILER_ADMISSION_INVALID')

    def test_pure_intent_receiver_selects_the_retained_allocation_version(self):
        original = json.loads((HERE / 'v2/typed-precut-intent.json').read_bytes())
        record = copy.deepcopy(original)
        record['schema'] = TYPED.INTENT_SCHEMA
        selection = dict(self.selection['selection'])
        record['sources'] = {**original['sources'],
            'compiler_bytes': selection['bytes'], 'compiler_sha256': selection['sha256'],
            'compiler_admission_sha256': self.digest, 'compiler_selection': selection,
            'compiler_admission_path': str(self.record), 'compiler_admission_blob': 'a' * 40,
            'compiler_owner_sha256': 'b' * 64, 'compiler_owner_blob': 'c' * 40}
        def check(value):
            return TYPED.check_intent_record(value, value['controller'], value['claim_id'],
                                            value['run_root_identity'], value['target_epoch'])
        self.assertEqual(check(original), original)
        for schema, maximum in (('implementaudit.typed-compiler-admission.v2', 262144),
                                ('implementaudit.typed-compiler-admission.v3', 524288)):
            record['sources']['compiler_selection']['schema'] = schema
            record['sources']['compiler_bytes'] = maximum
            record['sources']['compiler_selection']['bytes'] = maximum
            self.assertEqual(check(record), record)
            record['sources']['compiler_bytes'] = maximum + 1
            record['sources']['compiler_selection']['bytes'] = maximum + 1
            with self.assertRaises(TYPED.TypedPairRefusal):
                check(record)
        record['sources']['compiler_selection']['schema'] = 'unregistered'
        with self.assertRaises(TYPED.TypedPairRefusal):
            check(record)



class _ReferenceModule:
    """A fixture-side reference copy, loaded at its first attribute use.

    These copies serve the pure derivation controls only. A claim process loads
    its own owner modules, so a control that never reads them must not carry
    their residency into the projection's process-wide peak-memory bound.
    """

    def __init__(self, loader):
        object.__setattr__(self, "_loader", loader)
        object.__setattr__(self, "_module", None)

    def _loaded(self):
        module = object.__getattribute__(self, "_module")
        if module is None:
            module = object.__getattribute__(self, "_loader")()
            object.__setattr__(self, "_module", module)
        return module

    def __getattr__(self, name):
        return getattr(self._loaded(), name)

    def __setattr__(self, name, value):
        setattr(self._loaded(), name, value)

    def __delattr__(self, name):
        delattr(self._loaded(), name)


TYPED = _ReferenceModule(lambda: load("canonical_typed_pair_under_test", SCRIPTS / "canonical_typed_pair.py"))
RCS = _ReferenceModule(lambda: load("rotation_under_typed_test", SCRIPTS / "rotate-canonical-state.py"))
CHP = _ReferenceModule(lambda: RCS._hot_projection_module)
CWG = _ReferenceModule(lambda: load("compiler_under_typed_test", SCRIPTS / "compile-work-graph.py"))
PPV = _ReferenceModule(lambda: load("protected_projection_reference", HERE / "protected_projection_v2_test.py"))
FIXTURE = json.loads((HERE / "v2" / "source.json").read_text(encoding="utf-8"))


# Literal facts vocabulary shared by every subject helper. The pure control
# test_fixture_facts_vocabulary_equals_the_reference_owner binds each value to TYPED.
FACTS_SCHEMA = "implementaudit.typed-pair-facts.v1"
RUN_OWNED_FILES = ("WORK_GRAPH.json", "owner-map.json", "ROADMAP.md", "STATE.md")
RUN_HINT_FILES = (".claimed", ".controller")
STATE_FACT_GROUPS = ("instructions", "authorisations", "terminal", "andons", "original_reds", "non_verdicts",
                     "evidence_ceilings", "steers", "rollback", "pending_boundaries", "continuation")
ROADMAP_FACT_GROUPS = ("obligations", "deferrals", "dependencies", "compensations", "planning")
NATIVE_RUN_FILES = tuple("native-" + name.lower() + ".json" for name in ("export", "capture", "facts", "W0", "K1", "K2", "K3"))


def following_epoch(epoch):
    """Fixture-authored target epoch for a valid current epoch."""
    assert re.fullmatch(r"G(?!0000)[0-9A-F]{4}", epoch) and int(epoch[1:], 16) < 0xFFFF, epoch
    return "G%04X" % (int(epoch[1:], 16) + 1)


def _identity_json(value):
    """The compiler's canonical_json_v1 admission rules, without loading a compiler copy."""
    if value is None or type(value) is bool:
        return
    if type(value) is str:
        if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise ValueError("string contains a non-scalar surrogate")
    elif type(value) is int:
        if not -(2 ** 63) <= value <= 2 ** 63 - 1:
            raise ValueError("integer outside signed 64-bit range")
    elif type(value) is list:
        for item in value:
            _identity_json(item)
    elif type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("object key must be a string")
            _identity_json(key)
            _identity_json(item)
    else:
        raise ValueError("floats and non-JSON values are forbidden")


def canonical(value):
    # Fixture-authored bytes only; every owner under test applies its own
    # admitted compiler. The derivation controls compare against CWG directly.
    _identity_json(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def signed_graph(cells):
    graph = {"schema": "implementaudit.work-graph.v1", "population": {"total_cells": len(cells)},
             "cells": cells, "serialization_groups": {}}
    graph["digest"] = hashlib.sha256(canonical(graph)).hexdigest()
    return graph


def fixture_graph():
    return signed_graph([
        {"id": "phase-0", "state": "DONE", "deps": []},
        {"id": "phase-1", "state": "ACTIVE", "deps": []},
        {"id": "phase-2", "state": "READY", "deps": ["phase-0"]},
        {"id": "phase-3", "state": "BLOCKED", "deps": ["phase-1"]}])


def fixture_groups():
    bodies = FIXTURE["bodies"]
    return {"STATE": {name: copy.deepcopy(bodies["STATE"]["payload"][name]["value"]) for name in STATE_FACT_GROUPS},
            "ROADMAP": {name: copy.deepcopy(bodies["ROADMAP"]["payload"][name]["value"])
                        for name in ROADMAP_FACT_GROUPS}}


def initial_facts(**overrides):
    facts = {"schema": FACTS_SCHEMA, "controller": "typed-run", "kind": "INITIAL",
             "expected": {"claim_id": "claim-1", "run_root_identity": ".IMPLEMENTAUDIT/runs/typed-run",
                          "head": "a" * 40, "tree": "b" * 40, "controller_oid": "c" * 40,
                          "activation_binding_oid": "d" * 40, "invalidation_oid": None,
                          "target_epoch": "G0001", "boundary": "new-session"},
             "pair_id": "typed-pair-1",
             "identity": {key: FIXTURE["bodies"]["STATE"]["payload"]["identity"]["value"][key]
                          for key in TYPED.IDENTITY_FACTS},
             "groups": fixture_groups(), "history": {"STATE": [], "ROADMAP": []},
             "work_graph": fixture_graph(), "evidence": []}
    facts.update(overrides)
    return facts


def raw_facts(facts):
    return canonical(facts) + b"\n"


class RendererEquivalence(unittest.TestCase):
    """Design 7.1 item 4: production renderer equals the fixture renderers."""

    def check(self, bodies):
        frames = TYPED.render_frames(bodies, CHP)
        reference = PPV.render_pair(copy.deepcopy(bodies))
        self.assertEqual(frames, reference)
        state, roadmap, rows, artifacts = PPV.fixture_pair(copy.deepcopy(bodies))
        self.assertEqual((frames["STATE"], frames["ROADMAP"]), (state, roadmap))
        self.assertEqual(TYPED.build_owner_map(bodies, frames, artifacts, CHP), rows)
        self.assertEqual(TYPED.build_owner_map(bodies, frames, artifacts, CHP),
                         PPV.build_owner_map(bodies, reference, artifacts))
        identity = bodies["STATE"]["payload"]["identity"]["value"]
        action = bodies["STATE"]["payload"]["continuation"]["value"]["next_action"]
        receipt = TYPED.predict_receipt(identity, "e" * 40, frames, bodies["STATE"]["continuity"], action)
        self.assertEqual(receipt, artifacts["receipt"])
        current = bodies["STATE"]["continuity"]
        self.assertEqual(TYPED.awk_next_action(frames["STATE"], current["continuity_epoch"], current["boundary"],
                                               identity["candidate"], identity["tree"]), action)
        CHP.parse_canonical_pair_v2(frames["STATE"], frames["ROADMAP"], owner_map=rows, artifacts=artifacts)
        self.assertEqual(TYPED.owner_map_bytes(rows, CHP),
                         PPV.canonical({"schema": TYPED.OWNER_MAP_SCHEMA, "owner_map": rows}) + b"\n")

    def test_fixture_pair_equivalence(self):
        self.check(PPV.fixture_bodies())

    def test_native_profile_pair_equivalence(self):
        self.check(PPV.native_profile_bodies())

    def test_awk_refuses_wrong_epoch_and_unreconciled_row(self):
        bodies = PPV.native_profile_bodies()
        frames = TYPED.render_frames(bodies, CHP)
        identity = bodies["STATE"]["payload"]["identity"]["value"]
        current = bodies["STATE"]["continuity"]
        self.assertIsNone(TYPED.awk_next_action(frames["STATE"], "G0FFF", current["boundary"],
                                                identity["candidate"], identity["tree"]))
        self.assertIsNone(TYPED.awk_next_action(frames["STATE"], current["continuity_epoch"], current["boundary"],
                                                "0" * 40, identity["tree"]))


class FactsSchema(unittest.TestCase):
    def code(self, raw):
        with self.assertRaises(TYPED.TypedPairRefusal) as caught:
            TYPED.parse_facts(raw, CWG)
        return caught.exception.code

    def test_control_parses(self):
        self.assertEqual(TYPED.parse_facts(raw_facts(initial_facts()), CWG)["kind"], "INITIAL")

    def test_non_canonical_bytes_refuse(self):
        self.assertEqual(self.code(json.dumps(initial_facts(), indent=1).encode()), "FACTS_SCHEMA")

    def test_oversize_refuses(self):
        self.assertEqual(self.code(b" " * (TYPED.MAX_FACTS_BYTES + 1)), "FACTS_TOO_LARGE")

    def test_absent_group_refuses(self):
        facts = initial_facts()
        del facts["groups"]["STATE"]["andons"]
        self.assertEqual(self.code(raw_facts(facts)), "GROUP_ABSENT")
        facts = initial_facts()
        facts["groups"]["ROADMAP"]["deferrals"] = None
        self.assertEqual(self.code(raw_facts(facts)), "GROUP_ABSENT")
        facts = initial_facts()
        del facts["groups"]
        self.assertEqual(self.code(raw_facts(facts)), "GROUP_ABSENT")

    def test_explicit_empty_list_is_allowed(self):
        facts = initial_facts()
        facts["groups"]["STATE"]["andons"] = []
        self.assertEqual(TYPED.parse_facts(raw_facts(facts), CWG)["groups"]["STATE"]["andons"], [])

    def test_derived_groups_refuse(self):
        for mutate in (lambda f: f.update(frontier={"DONE": []}),
                       lambda f: f["groups"]["ROADMAP"].update(frontier={"DONE": []}),
                       lambda f: f["groups"]["STATE"].update(native_guards={}),
                       lambda f: f["identity"].update(candidate="a" * 40),
                       lambda f: f.update(runtime_artifacts=[])):
            facts = initial_facts()
            mutate(facts)
            self.assertEqual(self.code(raw_facts(facts)), "DERIVED_GROUP_SUPPLIED")

    def test_update_pair_id_refuses(self):
        facts = {"schema": TYPED.FACTS_SCHEMA, "controller": "typed-run", "kind": "UPDATE", "pair_id": "x"}
        self.assertEqual(self.code(raw_facts(facts)), "PAIR_ID_CHANGED")

    def test_initial_target_epoch_must_be_g0001(self):
        facts = initial_facts()
        facts["expected"]["target_epoch"] = "G0002"
        self.assertEqual(self.code(raw_facts(facts)), "TARGET_EPOCH_NOT_NEXT")

    def test_conflicting_native_line_edits_refuse(self):
        edit = {"op": "delete", "index": 3, "expected_line": "x"}
        facts = initial_facts(native_line_edits={"STATE": [edit, dict(edit)], "ROADMAP": []})
        self.assertEqual(self.code(raw_facts(facts)), "NATIVE_LINE_EDIT_CONFLICT")

    def test_live_epoch_line_edit_refuses(self):
        edit = {"op": "replace", "index": 0, "expected_line": "x", "line": "Current epoch: G0009"}
        facts = initial_facts(native_line_edits={"STATE": [edit], "ROADMAP": []})
        self.assertEqual(self.code(raw_facts(facts)), "NATIVE_LINE_FORBIDDEN")


class WorkGraphAndNative(unittest.TestCase):
    def test_fixture_facts_vocabulary_equals_the_reference_owner(self):
        self.assertEqual((FACTS_SCHEMA, RUN_OWNED_FILES, RUN_HINT_FILES, NATIVE_RUN_FILES, STATE_FACT_GROUPS, ROADMAP_FACT_GROUPS),
                         (TYPED.FACTS_SCHEMA, TYPED.OWNED_FILES, TYPED.HINT_FILES, TYPED.NATIVE_OWNED_FILES,
                          TYPED.STATE_GROUPS, TYPED.ROADMAP_GROUPS))
        for epoch in ("G0001", "G0009", "G000F", "G00FF", "GFFFE"):
            self.assertEqual(following_epoch(epoch), TYPED.next_epoch(epoch))

    def test_fixture_canonical_bytes_equal_the_reference_compiler(self):
        for value in (fixture_graph(), initial_facts(), {"z": [1, -(2 ** 63), None, True, "ÃƒÂ©"]}):
            self.assertEqual(canonical(value), CWG.canonical_json_v1(value))
        for value in ({"x": 1.0}, ["\ud800"], {"x": 2 ** 63}):
            with self.assertRaises(ValueError):
                canonical(value)
            with self.assertRaises(CWG.WorkGraphError):
                CWG.canonical_json_v1(value)

    def test_frontier_derived_from_compiler(self):
        raw, frontier, projection = TYPED.work_graph(fixture_graph(), CWG)
        self.assertEqual(raw, canonical(fixture_graph()) + b"\n")
        self.assertEqual(frontier, FIXTURE["bodies"]["ROADMAP"]["payload"]["frontier"]["value"])
        self.assertEqual(projection["population"], 4)

    def test_invalid_graph_refuses(self):
        graph = fixture_graph()
        graph["cells"][2]["deps"] = ["missing"]
        with self.assertRaises(TYPED.TypedPairRefusal) as caught:
            TYPED.work_graph(graph, CWG)
        self.assertEqual(caught.exception.code, "WORK_GRAPH_INVALID")

    def test_line_edits_and_mirrors(self):
        lines = ["# STATE", "## Current phase", "| Field | Value |", "|---|---|", "| Phase | P1 |",
                 "| Status | open |", "| Next action | Run P1 |", "## Context epochs"]
        continuation = {"phase": "P1", "status": "open", "next_action": "Run P1"}
        TYPED.check_mirrors(lines, continuation)
        edited = TYPED.apply_line_edits(lines, [{"op": "replace", "index": 5, "expected_line": "| Status | open |",
                                                  "line": "| Status | IN_PHASE |"}], "STATE")
        TYPED.check_mirrors(edited, dict(continuation, status="IN_PHASE"))
        with self.assertRaises(TYPED.TypedPairRefusal) as caught:
            TYPED.apply_line_edits(lines, [{"op": "delete", "index": 5, "expected_line": "| Status | IN_PHASE |"}],
                                   "STATE")
        self.assertEqual(caught.exception.code, "NATIVE_LINE_EDIT_STALE")
        with self.assertRaises(TYPED.TypedPairRefusal) as caught:
            TYPED.check_mirrors(lines + ["| Status | open |"], continuation)
        self.assertEqual(caught.exception.code, "MIRROR_ROW_NOT_UNIQUE")
        substituted = TYPED.substitute_mirror(lines, "Next action", "Run P1", "Run P2")
        self.assertEqual(substituted[6], "| Next action | Run P2 |")

    def test_native_lines_drop_live_epoch_only(self):
        raw = b"# STATE\nCurrent epoch: G0001\n| Status | open |\n"
        self.assertEqual(TYPED.native_lines(raw, "STATE.md"), ["# STATE", "| Status | open |"])
        with self.assertRaises(TYPED.TypedPairRefusal):
            TYPED.native_lines(b"# STATE\r\n", "STATE.md")

    def test_epoch_row(self):
        lines = ["| G0001 | new-session | ts | `a` / `b` | yes | n |"]
        TYPED.check_epoch_row(lines, "G0001", "new-session")
        for epoch, boundary, code in (("G0002", "new-session", "EPOCH_ROW_REQUIRED"),
                                      ("G0001", "manual-resume", "EPOCH_ROW_BOUNDARY_MISMATCH")):
            with self.assertRaises(TYPED.TypedPairRefusal) as caught:
                TYPED.check_epoch_row(lines, epoch, boundary)
            self.assertEqual(caught.exception.code, code)


CONTROLLER = "typed-run"
NEXT_ACTION = "Receive the typed canonical pair and exercise its exact currentness readers"


def command(argv, cwd, data=None):
    if os.name == "nt" and argv[0] == "bash":
        argv = [r"C:\Program Files\Git\bin\bash.exe", *argv[1:]]
    # Isolate from ambient Git/run state; keep only the explicit interpreter selection.
    env = {key: value for key, value in os.environ.items()
           if key == "IMPLEMENTAUDIT_PYTHON" or not key.startswith(("GIT_", "IMPLEMENTAUDIT_"))}
    env.update(PYTHONDONTWRITEBYTECODE="1", LC_ALL="C")
    return subprocess.run([str(x) for x in argv], cwd=cwd, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env)


class TypedRepo:
    """A disposable `git init` subject: claim, authored native checkpoint, activation."""

    def __init__(self, case, before_activation=None):
        self.case = case
        self.temporary = tempfile.TemporaryDirectory(prefix="typed-", dir=HERE)
        self.repo = pathlib.Path(self.temporary.name)
        self.source = frozen_source(case)
        self.source.checkout(self.repo)
        self.scripts = self.repo / "skills/implementaudit/scripts"
        # This is the actual repository-only issuer, before the claim lifecycle.
        # Both checkouts share an explicit immutable source commit. No ambient
        # environment value supplies admission or bypasses the owner selection.
        self.admission_path, self.admission = self.source.select(self.repo)
        claimed = self.claim("--controller", CONTROLLER, "typed publication")
        case.assertEqual(claimed.returncode, 0, claimed.stderr.decode())
        self.run = self.repo / claimed.stdout.decode().strip()
        author = [sys.executable, "-B", ROOT / "fixtures/controller-initialization/author_checkpoint.py",
                  "--repo", self.repo, "--run-root", self.run.relative_to(self.repo).as_posix(),
                  "--source", self.repo, "--purpose", "Qualify the typed pair producer on this disposable subject.",
                  "--next-action", NEXT_ACTION]
        if before_activation is None:
            authored = command(author + ["--activate"], self.repo)
        else:
            authored = command(author, self.repo)
            case.assertEqual(authored.returncode, 0, authored.stderr.decode())
            before_activation(self)
            authored = command(author + ["--activate-only"], self.repo)
        case.assertEqual(authored.returncode, 0, authored.stderr.decode())
        self.work = self.repo / "typed-work"
        self.work.mkdir()
        self.counter = 0

    def reselect(self, decision):
        """Independent fixture owner prepares a fresh selection for one target.

        Reset only its dedicated provisioner to the exact committed template;
        issuer refusal of in-place re-selection remains a separate control.
        """
        (self.repo / "scripts/native-entry-provision.py").write_bytes(self.source.template)
        directory = self.repo / ("compiler-selection-" + hashlib.sha256(decision.encode()).hexdigest()[:12])
        directory.mkdir()
        self.admission_path, self.admission = self.source.select(
            self.repo, decision=decision, out=directory / "typed-compiler-admission.json")

    def close(self):
        self.temporary.cleanup()

    def git(self, *args, data=None, check=True):
        result = command(["git", *args], self.repo, data)
        if check:
            self.case.assertEqual(result.returncode, 0, result.stderr.decode())
        return result.stdout.decode().strip()

    def ref(self, name):
        result = command(["git", "rev-parse", "--verify", "-q", name], self.repo)
        return result.stdout.decode().strip() or None

    def claim(self, *args):
        return command(["bash", self.scripts / "claim-run.sh", *args], self.repo)

    def claim_json(self, *args):
        result = self.claim(*args)
        self.case.assertEqual(result.returncode, 0, result.stderr.decode())
        return json.loads(result.stdout)

    def refusal(self, result, code):
        self.case.assertNotEqual(result.returncode, 0, result.stdout.decode())
        self.case.assertIn(("claim-run.sh: " + code).encode(), result.stderr, result.stderr.decode())

    @property
    def claim_id(self):
        return dict(line.split("=", 1) for line in (self.run / ".claimed").read_text().splitlines())["claim_id"]

    def snapshot(self):
        refs = self.git("for-each-ref", "--format=%(refname) %(objectname)", "refs/implementaudit/")
        files = {path.relative_to(self.run).as_posix(): path.read_bytes()
                 for path in sorted(self.run.rglob("*")) if path.is_file()}
        return refs, files

    def evidence(self):
        rows = []
        for path in sorted(self.run.rglob("*")):
            relative = path.relative_to(self.run).as_posix()
            if not path.is_file() or relative in set(RUN_OWNED_FILES) | set(RUN_HINT_FILES):
                continue
            identifier = re.sub(r"[^A-Za-z0-9]+", "-", relative.removesuffix(".md")).strip("-").lower()
            rows.append({"artifact_id": identifier, "owner": "ROADMAP.md" if relative.startswith("phases/") else "STATE.md",
                         "locator": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        return rows

    def graph(self, states=("ACTIVE", "BLOCKED", "BLOCKED")):
        cells = [{"id": "phase-1", "state": states[0], "deps": []},
                 {"id": "phase-2", "state": states[1], "deps": ["phase-1"]},
                 {"id": "phase-3", "state": states[2], "deps": ["phase-2"]}]
        return signed_graph(cells)

    def groups(self):
        groups = fixture_groups()
        text = json.dumps(groups).replace('"evidence"', '"protocol"')
        groups = json.loads(text)
        groups["STATE"]["pending_boundaries"] = []
        groups["STATE"]["continuation"] = {"phase": "1", "status": "open", "next_action": NEXT_ACTION,
                                           "route": "ordinary", "last_check": "Activation validated"}
        groups["ROADMAP"]["dependencies"] = [{"evidence_refs": ["work_graph"], "record_id": "dependency-1",
                                              "source": "phase-2", "status": "OPEN", "target": "phase-1"}]
        return groups

    def initial_facts(self, boundary="new-session", **over):
        invalidation = self.ref("refs/implementaudit/continuity-invalidations/" + CONTROLLER)
        facts = {"schema": FACTS_SCHEMA, "controller": CONTROLLER, "kind": "INITIAL",
                 "expected": {"claim_id": self.claim_id, "run_root_identity": self.run.relative_to(self.repo).as_posix(),
                              "head": self.git("rev-parse", "HEAD"), "tree": self.git("rev-parse", "HEAD^{tree}"),
                              "controller_oid": self.ref("refs/implementaudit/controllers/" + CONTROLLER),
                              "activation_binding_oid": self.ref(
                                  "refs/implementaudit/controller-initialization-bindings/" + CONTROLLER + "/" + self.claim_id),
                              "invalidation_oid": invalidation, "target_epoch": "G0001", "boundary": boundary},
                 "pair_id": "typed-pair-1",
                 "identity": {"audit_object": "typed producer fixture", "package": "fixture-package",
                              "pull_request": None, "release": None},
                 "groups": self.groups(), "history": {"STATE": [], "ROADMAP": []},
                 "work_graph": self.graph(), "evidence": self.evidence()}
        facts.update(over)
        return facts

    def write_facts(self, facts):
        self.counter += 1
        path = self.work / ("facts-" + str(self.counter) + ".json")
        path.write_bytes(raw_facts(facts))
        return path

    def prepare(self, facts):
        path = self.write_facts(facts)
        output = self.work / ("prepared-" + str(self.counter))
        output.mkdir()
        result = self.claim("--prepare-typed-pair", CONTROLLER, "--facts", path, "--output", output)
        return path, output, result

    def prepared(self, facts):
        path, output, result = self.prepare(facts)
        self.case.assertEqual(result.returncode, 0, result.stderr.decode())
        return path, output, json.loads(result.stdout)

    def publish(self, path, expected):
        return self.claim("--publish-typed-pair", CONTROLLER, "--facts", path, "--expected-candidate", expected)

    def publish_initial(self, facts=None):
        path, output, prepared = self.prepared(facts or self.initial_facts())
        published = self.publish(path, prepared["manifest_sha256"])
        self.case.assertEqual(published.returncode, 0, published.stderr.decode())
        return path, output, prepared, json.loads(published.stdout)

    def owner(self):
        """Load this repository's claim owner in-process (fault injection only)."""
        name = "typed_claim_" + self.repo.name.replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, self.scripts / "claim-run-rotation.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        self.case.addCleanup(sys.modules.pop, name, None)
        return module


class RealGitCase(unittest.TestCase):
    def setUp(self):
        self.subject = TypedRepo(self)
        self.addCleanup(self.subject.close)

    @contextlib.contextmanager
    def inside(self):
        with contextlib.chdir(self.subject.repo):
            yield


class InitialPublication(RealGitCase):
    """Design 7.1 accept paths 1 and 2, with the first real-Git pre-pointer read."""

    def test_check_native_accepts_the_authored_mirrors(self):
        result = self.subject.claim("--prepare-typed-pair", CONTROLLER, "--check-native", self.subject.run)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)["verdict"], "MIRRORS_EXACT")

    def check_published(self, output, prepared, published, invalidation):
        s = self.subject
        self.assertEqual(published["status"], "PUBLISHED")
        receipt_ref = "refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0001"
        receipt_oid = s.ref(receipt_ref)
        self.assertEqual(published["receipt_token"], receipt_ref + "@" + receipt_oid)
        receipt = s.git("cat-file", "blob", receipt_oid).encode() + b"\n"
        self.assertEqual(receipt, (output / "receipt.predicted").read_bytes())
        self.assertEqual(receipt.split(b"\t")[8].decode(), invalidation or "none")
        for name in ("STATE.md", "ROADMAP.md", "owner-map.json", "WORK_GRAPH.json"):
            self.assertEqual((s.run / name).read_bytes(), (output / name).read_bytes(), name)
        current = s.claim("--require-current-continuity", CONTROLLER)
        self.assertEqual(current.returncode, 0, current.stderr.decode())
        self.assertEqual(current.stdout.decode().strip(), published["receipt_token"])
        manifest = json.loads((output / "candidate-manifest.json").read_bytes())
        self.assertEqual(hashlib.sha256((output / "candidate-manifest.json").read_bytes()).hexdigest(),
                         prepared["manifest_sha256"])
        guards = s.claim_json("--read-pre-pointer-guards", CONTROLLER)
        self.assertEqual(guards, manifest["pre_pointer_guard_preview"])
        read = s.work / ("read-" + str(s.counter))
        read.mkdir()
        for extra in ((), ("--verify-current",)):
            reader = command([sys.executable, "-B", s.scripts / "read-canonical-pair.py", "--run-root", s.run,
                              "--output", read, "--native-guards", *extra], s.repo)
            self.assertEqual(reader.returncode, 0, reader.stderr.decode())
        self.assertEqual((read / "native-STATE.md").read_bytes(), (output / "native-STATE.md").read_bytes())
        self.assertEqual((read / "native-ROADMAP.md").read_bytes(), (output / "native-ROADMAP.md").read_bytes())
        structural = command(["bash", s.scripts / "validate-run-root.sh", s.run.as_posix()], s.repo)
        self.assertEqual(structural.returncode, 0, structural.stderr.decode())
        rotation = s.claim_json("--rotate-canonical-state", CONTROLLER, "--owner-map", s.run / "owner-map.json")
        self.assertEqual(rotation["status"], "NOT_TRIGGERED")
        self.assertIsNone(s.ref("refs/implementaudit/current-generations/" + CONTROLLER))
        # A fresh process: the projection's peak-memory bound is process-wide.
        start = command([sys.executable, "-B", pathlib.Path(__file__).resolve(), START_PROFILES_CHILD,
                         s.repo, s.scripts], s.repo)
        self.assertEqual((start.returncode, start.stdout.strip()), (0, b"START_PROFILES_OK"), start.stderr.decode())
        return manifest

    def test_initial_without_invalidation(self):
        s = self.subject
        path, output, prepared, published = s.publish_initial()
        manifest = self.check_published(output, prepared, published, None)
        self.assertIsNone(manifest["invalidation_oid"])
        bodies = json.loads((s.run / "STATE.md").read_bytes().split(b"\n")[16])
        self.assertEqual(bodies["continuity"]["continuity_epoch"], "G0001")
        intent = s.ref("refs/implementaudit/typed-pair-publications/" + CONTROLLER + "/G0001")
        record = json.loads(s.git("cat-file", "blob", intent))
        self.assertEqual(record["sources"], manifest["sources"])
        self.assertEqual(record["sources"]["compiler_admission_sha256"],
                         s.admission["admission_pin"]["sha256"])
        for oid in TYPED.intent_oids(record):
            self.assertEqual(s.ref("refs/implementaudit/state-archives/" + CONTROLLER + "/objects/" + oid), oid)

    def test_initial_after_invalidation(self):
        s = self.subject
        invalidated = s.claim("--invalidate-continuity", CONTROLLER, "--boundary", "new-session", "--event", "e1")
        self.assertEqual(invalidated.returncode, 0, invalidated.stderr.decode())
        oid = invalidated.stdout.decode().strip().split("@")[1]
        path, output, prepared, published = s.publish_initial()
        manifest = self.check_published(output, prepared, published, oid)
        self.assertEqual(manifest["invalidation_oid"], oid)


NEW_ACTION = "Verify the typed update readers after the manual resume boundary"


def history_record(record_id, text):
    return {"record_id": record_id, "record_kind": "epoch.closed", "owner": "STATE.md", "status": "PRESERVED",
            "payload": {"text": text, "evidence_refs": ["protocol"], "original_scope": "typed fixture epoch",
                        "current_applicability": "UNCHANGED", "historical_refusal": None}}


def leaf_sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


class UpdateHelpers:
    def body(self, role):
        return json.loads((self.subject.run / (role + ".md")).read_bytes().split(b"\n")[16])

    def published_initial(self):
        history = {"STATE": [history_record("history-1", "Initial epoch observation")], "ROADMAP": []}
        _, self.initial_output, _, self.initial = self.subject.publish_initial(
            self.subject.initial_facts(history=history))
        return self.initial

    def invalidate(self, boundary="manual-resume", event="e2"):
        result = self.subject.claim("--invalidate-continuity", CONTROLLER, "--boundary", boundary, "--event", event)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        return result.stdout.decode().strip().split("@")[1]

    def update_facts(self, boundary="manual-resume", epoch_row=True, **over):
        s = self.subject
        state = self.body("STATE")
        lines = state["payload"]["native_guards"]["value"]["lines"]
        epoch = state["continuity"]["continuity_epoch"]
        target = following_epoch(epoch)
        receipt = "refs/implementaudit/continuity-receipts/" + CONTROLLER + "/" + epoch
        head, tree = s.git("rev-parse", "HEAD"), s.git("rev-parse", "HEAD^{tree}")
        last = max(index for index, line in enumerate(lines) if re.match(r"^\| G[0-9A-F]{4} \|", line))
        check = lines.index("| Last check |  |") if "| Last check |  |" in lines else None
        edits = []
        if epoch_row:
            edits.append({"op": "insert_after", "index": last, "expected_line": lines[last],
                          "line": "| " + target + " | " + boundary + " | not measured | actual source `" + head
                                  + "` / `" + tree + "` | yes | typed update boundary |"})
        if check is not None:
            edits.append({"op": "replace", "index": check, "expected_line": lines[check],
                          "line": "| Last check | instruction-1 satisfied |"})
        instruction = state["payload"]["instructions"]["value"][0]
        facts = {"schema": FACTS_SCHEMA, "controller": CONTROLLER, "kind": "UPDATE",
                 "expected": {"claim_id": s.claim_id, "run_root_identity": s.run.relative_to(s.repo).as_posix(),
                              "head": head, "tree": tree,
                              "controller_oid": s.ref("refs/implementaudit/controllers/" + CONTROLLER),
                              "predecessor_receipt": receipt + "@" + s.ref(receipt),
                              "invalidation_oid": s.ref("refs/implementaudit/continuity-invalidations/" + CONTROLLER),
                              "target_epoch": target, "boundary": boundary},
                 "changes": [
                     {"op": "replace", "pointer": "/STATE/payload/continuation/value/next_action",
                      "expected_sha256": leaf_sha(state["payload"]["continuation"]["value"]["next_action"]),
                      "value": NEW_ACTION},
                     {"op": "replace", "pointer": "/STATE/payload/instructions/value/0/status",
                      "expected_sha256": leaf_sha(instruction["status"]), "value": "SATISFIED"},
                     {"op": "append", "pointer": "/STATE/history",
                      "value": history_record("history-" + target, "Typed update at " + target)}],
                 "work_graph": s.graph(("DONE", "ACTIVE", "BLOCKED")), "evidence": "UNCHANGED",
                 "native_line_edits": {"STATE": edits, "ROADMAP": []}}
        facts.update(over)
        return facts


class UpdatePublication(RealGitCase, UpdateHelpers):
    """Design 7.1 accept path 3: a typed UPDATE at the next real native boundary."""

    def test_update_at_real_boundary(self):
        s = self.subject
        self.published_initial()
        old_state, old_roadmap = self.body("STATE"), self.body("ROADMAP")
        old_rows = json.loads((s.run / "owner-map.json").read_bytes())["owner_map"]
        old_pair = {name: (s.run / name).read_bytes() for name in ("STATE.md", "ROADMAP.md", "owner-map.json")}
        first = s.ref("refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0001")
        invalidation = self.invalidate()
        path, output, prepared = s.prepared(self.update_facts())
        self.assertEqual(prepared["target_epoch"], "G0002")
        published = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        result = json.loads(published.stdout)
        self.assertEqual(result["status"], "PUBLISHED")
        state, roadmap = self.body("STATE"), self.body("ROADMAP")
        for body in (state, roadmap):
            self.assertEqual(body["continuity"]["continuity_epoch"], "G0002")
            self.assertEqual(body["continuity"]["projection_generation_id"], "G0002")
            self.assertEqual(body["continuity"]["predecessor_receipt_ref_oid"],
                             "refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0001@" + first)
            self.assertEqual(body["continuity"]["invalidation_oid"], invalidation)
            self.assertEqual(body["pair_id"], old_state["pair_id"])
        receipt = s.ref("refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0002")
        self.assertEqual(s.git("cat-file", "blob", receipt).encode() + b"\n", (output / "receipt.predicted").read_bytes())
        self.assertEqual(state["history"][:1], old_state["history"])
        self.assertEqual(state["history"][1]["record_id"], "history-G0002")
        self.assertEqual(state["payload"]["continuation"]["value"]["next_action"], NEW_ACTION)
        profile = state["payload"]["native_guards"]["value"]["lines"]
        self.assertIn("| Next action | " + NEW_ACTION + " |", profile)
        self.assertNotIn("| Next action | " + NEXT_ACTION + " |", profile)
        self.assertEqual(sum(line.startswith("| G0002 | manual-resume |") for line in profile), 1)
        self.assertEqual(roadmap["payload"]["frontier"]["value"],
                         {"ACTIVE": ["phase-2"], "BLOCKED": ["phase-3"], "DONE": ["phase-1"], "READY": []})
        rows = {row["field"]: row for row in json.loads((s.run / "owner-map.json").read_bytes())["owner_map"]}
        changed = ("/STATE/payload/continuation", "/STATE/payload/instructions/value/0/status",
                   "/STATE/payload/native_guards", "/ROADMAP/payload/frontier", "/artifacts/receipt",
                   "/artifacts/work_graph")
        kept = 0
        for row in old_rows:
            if row["field"].startswith(changed):
                continue
            keys = ("field", "owner", "source_kind", "source_id", "source_pointer", "value_sha256")
            self.assertEqual({k: rows[row["field"]][k] for k in keys}, {k: row[k] for k in keys}, row["field"])
            kept += 1
        self.assertGreater(kept, 20)
        intent = json.loads(s.git("cat-file", "blob", s.ref("refs/implementaudit/typed-pair-publications/"
                                                              + CONTROLLER + "/G0002")))
        self.assertEqual(intent["kind"], "UPDATE")
        self.assertEqual(intent["predecessor"]["state_blob"], TYPED.blob_oid(old_pair["STATE.md"]))
        self.assertEqual(intent["predecessor"]["roadmap_blob"], TYPED.blob_oid(old_pair["ROADMAP.md"]))
        self.assertEqual(intent["predecessor"]["owner_map_blob"], TYPED.blob_oid(old_pair["owner-map.json"]))
        for oid in TYPED.intent_oids(intent):
            self.assertEqual(s.ref("refs/implementaudit/state-archives/" + CONTROLLER + "/objects/" + oid), oid)
        current = s.claim("--require-current-continuity", CONTROLLER)
        self.assertEqual(current.returncode, 0, current.stderr.decode())
        self.assertEqual(current.stdout.decode().strip(), result["receipt_token"])
        manifest = json.loads((output / "candidate-manifest.json").read_bytes())
        self.assertEqual(s.claim_json("--read-pre-pointer-guards", CONTROLLER), manifest["pre_pointer_guard_preview"])
        read = s.work / "update-read"
        read.mkdir()
        for extra in ((), ("--verify-current",)):
            reader = command([sys.executable, "-B", s.scripts / "read-canonical-pair.py", "--run-root", s.run,
                              "--output", read, "--native-guards", *extra], s.repo)
            self.assertEqual(reader.returncode, 0, reader.stderr.decode())
        structural = command(["bash", s.scripts / "validate-run-root.sh", s.run.as_posix()], s.repo)
        self.assertEqual(structural.returncode, 0, structural.stderr.decode())
        self.assertEqual(manifest["warnings"], [])


class Crash(Exception):
    """Injected process interruption at an exact transition boundary."""


class Controls(RealGitCase, UpdateHelpers):
    """Design 7.2 refusal and interruption controls; each asserts its specific code."""

    intent_ref = "refs/implementaudit/typed-pair-publications/" + CONTROLLER + "/G0001"
    receipt_ref = "refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0001"

    def in_process(self, path, expected, **patches):
        owner = self.subject.owner()
        for name, value in patches.items():
            setattr(owner, name, value(getattr(owner, name)))
        with self.inside():
            context = owner.discover(CONTROLLER)
            return owner, owner.publish_typed_pair_v1(context, path, expected)

    def refuse_in_process(self, code, path, expected, **patches):
        owner = self.subject.owner()
        for name, value in patches.items():
            setattr(owner, name, value(getattr(owner, name)))
        with self.inside(), self.assertRaises(owner.TypedPublicationRefusal) as caught:
            owner.publish_typed_pair_v1(owner.discover(CONTROLLER), path, expected)
        self.assertTrue(caught.exception.code.startswith(code), caught.exception.code)
        return caught.exception

    def unchanged(self, before):
        self.assertEqual(self.subject.snapshot(), before)

    def not_current(self):
        result = self.subject.claim("--require-current-continuity", CONTROLLER)
        self.assertNotEqual(result.returncode, 0, "a root without its receipt was accepted as current")

    # --- currentness / staleness ------------------------------------------------
    def test_stale_expected_candidate(self):
        s = self.subject
        old_path, _, old = s.prepared(s.initial_facts())
        new_path, _, new = s.prepared(s.initial_facts(pair_id="typed-pair-2"))
        self.assertNotEqual(old["manifest_sha256"], new["manifest_sha256"])
        before = s.snapshot()
        s.refusal(s.publish(new_path, old["manifest_sha256"]), "STALE_CANDIDATE")
        self.unchanged(before)
        self.assertIsNone(s.ref(self.intent_ref))

    def test_currentness_change_between_prepare_and_publish(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        self.invalidate("new-session", "e-late")
        before = s.snapshot()
        s.refusal(s.publish(path, prepared["manifest_sha256"]), "STALE_CANDIDATE(INVALIDATION_DRIFT)")
        self.unchanged(before)

    def test_head_commit_between_prepare_and_publish(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        (s.repo / "fixture.txt").write_text("Changed subject.\n")
        s.git("-c", "commit.gpgsign=false", "commit", "-qam", "drift")
        before = s.snapshot()
        s.refusal(s.publish(path, prepared["manifest_sha256"]), "STALE_CANDIDATE(HEAD_DRIFT)")
        self.unchanged(before)

    def test_invalidation_after_intent_fails_receipt_cas_then_republishes(self):
        s = self.subject
        path, output, prepared = s.prepared(s.initial_facts())
        preimage = {name: (s.run / name).read_bytes() for name in ("STATE.md", "ROADMAP.md")}
        calls = []

        def boundary_during_t3(original):
            def replace(context, name, allowed, raw):
                if not calls:
                    self.invalidate("new-session", "e-during")
                calls.append(name)
                return original(context, name, allowed, raw)
            return replace
        self.refuse_in_process("STALE_CANDIDATE", path, prepared["manifest_sha256"],
                               _typed_replace_run_file=boundary_during_t3)
        self.assertIsNone(s.ref(self.receipt_ref))
        self.assertEqual((s.run / "STATE.md").read_bytes(), (output / "STATE.md").read_bytes())
        self.not_current()
        first_intent = s.ref(self.intent_ref)
        path2, output2, prepared2 = s.prepared(s.initial_facts())
        published = s.publish(path2, prepared2["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        self.assertEqual(record["supersedes_intent_oid"], first_intent)
        self.assertEqual(record["predecessor"]["state_blob"], TYPED.blob_oid(preimage["STATE.md"]))
        self.assertEqual(s.git("cat-file", "blob", s.ref(self.receipt_ref)).split("\t")[8],
                         s.ref("refs/implementaudit/continuity-invalidations/" + CONTROLLER))

    # --- interruption ----------------------------------------------------------
    def crash_at(self, target):
        def wrap(original):
            def replace(context, name, allowed, raw):
                if name == target:
                    raise Crash("injected crash before " + name)
                return original(context, name, allowed, raw)
            return replace
        return wrap

    def test_crash_after_intent_then_rerun_completes(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        preimage = {name: (s.run / name).read_bytes() for name in ("STATE.md", "ROADMAP.md")}
        with self.assertRaises(Crash):
            self.in_process(path, prepared["manifest_sha256"], _typed_replace_run_file=self.crash_at("WORK_GRAPH.json"))
        self.assertIsNotNone(s.ref(self.intent_ref))
        self.assertFalse((s.run / "WORK_GRAPH.json").exists())
        self.assertEqual({name: (s.run / name).read_bytes() for name in preimage}, preimage)
        self.not_current()
        published = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        self.assertEqual(json.loads(published.stdout)["status"], "PUBLISHED")

    def test_crash_mid_files_both_orders_readers_refuse_then_forward(self):
        s = self.subject
        path, output, prepared = s.prepared(s.initial_facts())
        with self.assertRaises(Crash):
            self.in_process(path, prepared["manifest_sha256"], _typed_replace_run_file=self.crash_at("STATE.md"))
        self.assertEqual((s.run / "ROADMAP.md").read_bytes(), (output / "ROADMAP.md").read_bytes())
        self.assertNotEqual((s.run / "STATE.md").read_bytes(), (output / "STATE.md").read_bytes())
        self.not_current()
        read = s.work / "mixed-read"
        read.mkdir()
        reader = command([sys.executable, "-B", s.scripts / "read-canonical-pair.py", "--run-root", s.run,
                          "--output", read, "--native-guards"], s.repo)
        self.assertNotEqual(reader.returncode, 0, "strict reader accepted a mixed pair")
        # Reverse order: STATE candidate over a preimage ROADMAP.
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        roadmap = command(["git", "cat-file", "blob", record["predecessor"]["roadmap_blob"]], s.repo).stdout
        (s.run / "ROADMAP.md").write_bytes(roadmap)
        (s.run / "STATE.md").write_bytes((output / "STATE.md").read_bytes())
        self.not_current()
        published = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())

    def test_crash_after_files_blocks_legacy_resume_then_publishes(self):
        s = self.subject
        path, output, prepared = s.prepared(s.initial_facts())

        def no_receipt(original):
            def update(context, updates, guards, **kwargs):
                if self.receipt_ref in updates:
                    raise Crash("injected crash before the receipt CAS")
                return original(context, updates, guards, **kwargs)
            return update
        with self.assertRaises(Crash):
            self.in_process(path, prepared["manifest_sha256"], update_refs=no_receipt)
        self.assertEqual((s.run / "STATE.md").read_bytes(), (output / "STATE.md").read_bytes())
        self.assertIsNone(s.ref(self.receipt_ref))
        legacy = s.claim("--resume-controller", CONTROLLER, "--boundary", "new-session", "--epoch", "G0001")
        self.assertNotEqual(legacy.returncode, 0)
        self.assertIn(b"typed publication pending; legacy resume refused", legacy.stderr)
        self.assertIsNone(s.ref(self.receipt_ref))
        published = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())

    def test_crash_after_receipt_exact_retry_and_different_candidate(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        before = s.snapshot()
        objects = s.git("count-objects", "-v")
        retry = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(retry.returncode, 0, retry.stderr.decode())
        self.assertEqual(json.loads(retry.stdout)["status"], "EXACT_RETRY_NO_EFFECT")
        self.unchanged(before)
        self.assertEqual(s.git("count-objects", "-v"), objects)
        other = s.write_facts(s.initial_facts(pair_id="typed-pair-other"))
        s.refusal(s.publish(other, "f" * 64), "EPOCH_ALREADY_RECEIPTED")
        _, _, refused = s.prepare(s.initial_facts(pair_id="typed-pair-other"))
        s.refusal(refused, "RECEIPT_EXISTS")
        self.unchanged(before)

    def test_duplicate_publish_loses_on_the_rotation_lease(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        owner = s.owner()
        before = s.snapshot()
        with self.inside():
            context = owner.discover(CONTROLLER)
            with owner.rotation_lease(context):
                s.refusal(s.publish(path, prepared["manifest_sha256"]), "PUBLICATION_LEASE_HELD")
        self.unchanged(before)
        winner = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(winner.returncode, 0, winner.stderr.decode())
        loser = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(json.loads(loser.stdout)["status"], "EXACT_RETRY_NO_EFFECT")

    def test_native_receipt_already_exists_refuses_initial(self):
        s = self.subject
        legacy = s.claim("--resume-controller", CONTROLLER, "--boundary", "new-session", "--epoch", "G0001")
        self.assertEqual(legacy.returncode, 0, legacy.stderr.decode())
        _, _, result = s.prepare(s.initial_facts())
        s.refusal(result, "RECEIPT_EXISTS")

    # --- foreign sources ---------------------------------------------------------
    def test_foreign_and_undeclared_run_files(self):
        s = self.subject
        facts = s.initial_facts()
        protocol = s.run / "PROTOCOL.md"
        original = protocol.read_bytes()
        protocol.write_bytes(original + b"\nForeign edit.\n")
        _, _, result = s.prepare(facts)
        s.refusal(result, "FOREIGN_RUN_FILE")
        protocol.write_bytes(original)
        (s.run / "notes.md").write_text("Undeclared notes.\n")
        _, _, result = s.prepare(facts)
        s.refusal(result, "UNDECLARED_MARKDOWN")
        (s.run / "notes.md").unlink()
        (s.run / "notes.txt").write_text("Undeclared file.\n")
        _, _, result = s.prepare(facts)
        s.refusal(result, "FOREIGN_RUN_FILE")
        (s.run / "notes.txt").unlink()
        try:
            os.symlink(s.repo / "fixture.txt", s.run / "WORK_GRAPH.json")
        except OSError:
            pass
        else:
            _, _, result = s.prepare(facts)
            self.assertNotEqual(result.returncode, 0, "aliased WORK_GRAPH.json was admitted")
            (s.run / "WORK_GRAPH.json").unlink()
        path, _, prepared = s.prepared(facts)
        self.assertTrue(prepared["manifest_sha256"])

    def test_foreign_state_bytes_during_files_refuse_before_any_receipt(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())

        def foreign(original):
            def replace(context, name, allowed, raw):
                if name == "STATE.md":
                    (s.run / "STATE.md").write_bytes(b"# Foreign STATE\n")
                return original(context, name, allowed, raw)
            return replace
        self.refuse_in_process("FOREIGN_RUN_FILE", path, prepared["manifest_sha256"],
                               _typed_replace_run_file=foreign)
        self.assertEqual((s.run / "STATE.md").read_bytes(), b"# Foreign STATE\n", "foreign bytes were overwritten")
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_foreign_evidence_edit_before_receipt_refuses_the_cas(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())

        def edit_after_files(original):
            def replace(context, name, allowed, raw):
                result = original(context, name, allowed, raw)
                if name == "STATE.md":
                    (s.run / "PROTOCOL.md").write_bytes(b"# Foreign protocol\n")
                return result
            return replace
        self.refuse_in_process("FOREIGN_RUN_FILE", path, prepared["manifest_sha256"],
                               _typed_replace_run_file=edit_after_files)
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_superseding_claim_between_prepare_and_publish(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        claimed = s.claim("--controller", CONTROLLER, "--supersede-claim", s.claim_id, "typed successor")
        self.assertEqual(claimed.returncode, 0, claimed.stderr.decode())
        successor = claimed.stdout.decode().strip()
        authored = command([sys.executable, "-B", ROOT / "fixtures/controller-initialization/author_checkpoint.py",
                            "--repo", s.repo, "--run-root", successor, "--source", s.repo, "--purpose",
                            "Supersede the typed fixture claim.", "--next-action", NEXT_ACTION, "--activate"], s.repo)
        self.assertEqual(authored.returncode, 0, authored.stderr.decode())
        s.refusal(s.publish(path, prepared["manifest_sha256"]), "STALE_CANDIDATE(CONTROLLER_DRIFT)")
        self.assertIsNone(s.ref(self.intent_ref))

    # --- content, graph and native guards ------------------------------------------
    def test_graph_frontier_and_content_refusals(self):
        s = self.subject
        cases = []
        facts = s.initial_facts()
        facts["groups"]["ROADMAP"]["frontier"] = {"DONE": []}
        cases.append((facts, "DERIVED_GROUP_SUPPLIED"))
        cycle = s.graph()
        cycle["cells"][0]["deps"] = ["phase-3"]
        cycle.pop("digest")
        cycle["digest"] = hashlib.sha256(canonical(cycle)).hexdigest()
        cases.append((s.initial_facts(work_graph=cycle), "WORK_GRAPH_INVALID"))
        stale = s.graph()
        stale["digest"] = "0" * 64
        cases.append((s.initial_facts(work_graph=stale), "WORK_GRAPH_INVALID"))
        cached = s.graph()
        cached.pop("digest")
        cached["frontier"] = {"ACTIVE": ["phase-3"]}
        cached["digest"] = hashlib.sha256(canonical(cached)).hexdigest()
        cases.append((s.initial_facts(work_graph=cached), "WORK_GRAPH_INVALID"))
        facts = s.initial_facts()
        facts["groups"]["ROADMAP"]["dependencies"][0]["target"] = "phase-9"
        cases.append((facts, "DEPENDENCY_NODE_UNKNOWN"))
        facts = s.initial_facts()
        del facts["groups"]["STATE"]["pending_boundaries"]
        cases.append((facts, "GROUP_ABSENT"))
        lines = (s.run / "STATE.md").read_bytes().decode("utf-8").split("\n")
        live = [line for line in lines if not line.startswith("Current epoch:")]
        cases.append((s.initial_facts(native_line_edits={"STATE": [{"op": "insert_after", "index": 0,
                      "expected_line": live[0], "line": "Current epoch: G0002"}], "ROADMAP": []}), "NATIVE_LINE_FORBIDDEN"))
        cases.append((s.initial_facts(native_line_edits={"STATE": [{"op": "delete", "index": 0,
                      "expected_line": "not the line"}], "ROADMAP": []}), "NATIVE_LINE_EDIT_STALE"))
        cases.append((s.initial_facts(history={"STATE": [history_record("h-awk", "| Next action | elsewhere |")],
                                               "ROADMAP": []}), "RECEIPT_EXTRACTION_MISMATCH"))
        facts = s.initial_facts()
        facts["identity"]["candidate"] = "a" * 40
        cases.append((facts, "DERIVED_GROUP_SUPPLIED"))
        before = s.snapshot()
        for facts, code in cases:
            _, output, result = s.prepare(facts)
            s.refusal(result, code)
            self.assertEqual(list(output.iterdir()), [])
        self.unchanged(before)

    def test_pointer_or_marker_present_refuses(self):
        s = self.subject
        facts = s.initial_facts()
        for role in ("current-generations", "current-generation-migrations"):
            oid = s.git("hash-object", "-w", "--stdin", data=b"constructed authority\n")
            s.git("update-ref", "refs/implementaudit/" + role + "/" + CONTROLLER, oid)
            _, _, result = s.prepare(facts)
            s.refusal(result, "POINTER_OR_MARKER_PRESENT")
            s.git("update-ref", "-d", "refs/implementaudit/" + role + "/" + CONTROLLER)

    def test_source_pin_mismatch(self):
        s = self.subject
        facts = s.initial_facts()
        for name, code in (("canonical_typed_pair.py", "SOURCE_PIN_MISMATCH"),
                           ("compile-work-graph.py", "COMPILER_LENGTH_MISMATCH")):
            path = s.scripts / name
            original = path.read_bytes()
            path.write_bytes(original + b"#")
            _, _, result = s.prepare(facts)
            s.refusal(result, code)
            path.write_bytes(original)

    # --- UPDATE controls -----------------------------------------------------------
    def test_update_without_fresh_boundary_refuses(self):
        s = self.subject
        self.published_initial()
        _, _, result = s.prepare(self.update_facts())
        s.refusal(result, "BOUNDARY_ALREADY_CONSUMED")

    def test_update_content_refusals(self):
        s = self.subject
        self.published_initial()
        self.invalidate()
        before = s.snapshot()
        facts = self.update_facts(epoch_row=False)
        _, _, result = s.prepare(facts)
        s.refusal(result, "EPOCH_ROW_REQUIRED")
        facts = self.update_facts()
        facts["changes"][0]["expected_sha256"] = "0" * 64
        _, _, result = s.prepare(facts)
        s.refusal(result, "CAS_LEAF_MISMATCH")
        facts = self.update_facts()
        facts["changes"].append({"op": "replace", "pointer": "/STATE/history",
                                 "expected_sha256": leaf_sha(self.body("STATE")["history"]), "value": []})
        _, _, result = s.prepare(facts)
        s.refusal(result, "HISTORY_NOT_APPEND_ONLY")
        facts = self.update_facts()
        facts["changes"].append({"op": "append", "pointer": "/STATE/history",
                                 "value": history_record("history-1", "duplicate identity")})
        _, _, result = s.prepare(facts)
        s.refusal(result, "HISTORY_NOT_APPEND_ONLY")
        facts = self.update_facts()
        facts["pair_id"] = "typed-pair-2"
        _, _, result = s.prepare(facts)
        s.refusal(result, "PAIR_ID_CHANGED")
        facts = self.update_facts()
        facts["expected"]["target_epoch"] = "G0003"
        _, _, result = s.prepare(facts)
        s.refusal(result, "TARGET_EPOCH_NOT_NEXT")
        facts = self.update_facts(boundary="host-reported-compaction")
        _, _, result = s.prepare(facts)
        s.refusal(result, "INVALIDATION_DRIFT")
        self.unchanged(before)


class AdmissionRetryControls(RealGitCase):
    """Actual intent/receipt paths discriminate admission before compiler code."""

    intent_ref, receipt_ref = Controls.intent_ref, Controls.receipt_ref
    in_process, crash_at = Controls.in_process, Controls.crash_at

    def test_joint_ambient_substitution_refuses_both_public_dispatches_without_effects(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        marker = s.work / "caller-compiler-executed"
        probe = f"open({str(marker)!r}, 'wb').close()\n".encode()
        (s.scripts / "compile-work-graph.py").write_bytes(probe)
        attacker = s.work / "caller-manifest.json"
        raw = canonical({"schema": "implementaudit.typed-compiler-source.v1",
                         "path": "skills/implementaudit/scripts/compile-work-graph.py",
                         "bytes": len(probe), "sha256": hashlib.sha256(probe).hexdigest()})
        attacker.write_bytes(raw)
        environment = {key: value for key, value in os.environ.items()
                       if key == "IMPLEMENTAUDIT_PYTHON" or not key.startswith(("GIT_", "IMPLEMENTAUDIT_"))}
        environment.update(IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION=str(attacker),
                           IMPLEMENTAUDIT_TYPED_COMPILER_ADMISSION_SHA256=hashlib.sha256(raw).hexdigest(),
                           PYTHONDONTWRITEBYTECODE="1", LC_ALL="C")
        output = s.work / "caller-prepare-output"
        output.mkdir()
        before, objects = s.snapshot(), s.git("count-objects", "-v")
        shell = r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else "bash"
        for operation, extra in (("--prepare-typed-pair", ["--output", str(output)]),
                                 ("--publish-typed-pair", ["--expected-candidate", prepared["manifest_sha256"]])):
            with self.subTest(operation=operation):
                # Deliberately bypass the fixture command's ambient-variable
                # filter. Both attacker variables reach the real public owner.
                result = subprocess.run([shell, str(s.scripts / "claim-run.sh"), operation, CONTROLLER,
                                         "--facts", str(path), *extra], cwd=s.repo, env=environment,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                s.refusal(result, "COMPILER_LENGTH_MISMATCH")
                self.assertFalse(marker.exists())
                self.assertEqual(s.snapshot(), before)
                self.assertEqual(s.git("count-objects", "-v"), objects)
                self.assertEqual(list(output.iterdir()), [])

    def no_compiler_retry(self, path, expected, *, code=None):
        s = self.subject
        owner = s.owner()
        real_exec, compilers, helpers = owner._exec_typed_module, [], []

        # The same seam also executes the owner's verified projection helper,
        # which POSIX ref reads load. Only a typed compiler is refused here.
        def exec_typed_module(key, source, code):
            if key.startswith("_claim_owned_typed_compiler_"):
                compilers.append(key)
                raise AssertionError("compiler executed before retry discrimination")
            self.assertTrue(key.startswith("_claim_owned_rotation_projection_"), key)
            helpers.append(key)
            return real_exec(key, source, code)
        with self.inside(), mock.patch.object(owner, "_exec_typed_module", side_effect=exec_typed_module):
            context = owner.discover(CONTROLLER)
            if code is None:
                result = owner.publish_typed_pair_v1(context, path, expected)
            else:
                with self.assertRaises(owner.TypedPublicationRefusal) as caught:
                    owner.publish_typed_pair_v1(context, path, expected)
                self.assertEqual(caught.exception.code, code)
                result = None
            self.assertEqual(compilers, [])
            self.assertLessEqual(len(helpers), 1)
        return result

    def test_retry_spy_refuses_forbidden_compiler_execution(self):
        subject = self.subject
        path, _, prepared, _ = subject.publish_initial()
        owner = subject.owner()
        def forbidden(*args, **kwargs):
            owner._exec_typed_module("_claim_owned_typed_compiler_control",
                                     subject.scripts / "compile-work-graph.py", None)
        with mock.patch.object(subject, "owner", return_value=owner), \
                mock.patch.object(owner, "publish_typed_pair_v1", side_effect=forbidden):
            with self.assertRaisesRegex(AssertionError, "compiler executed before retry discrimination"):
                self.no_compiler_retry(path, prepared["manifest_sha256"])

    def test_unchanged_landed_retry_executes_no_compiler_and_has_no_effect(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        before, objects = s.snapshot(), s.git("count-objects", "-v")
        result = self.no_compiler_retry(path, prepared["manifest_sha256"])
        self.assertEqual(result["status"], "EXACT_RETRY_NO_EFFECT")
        self.assertEqual(s.snapshot(), before)
        self.assertEqual(s.git("count-objects", "-v"), objects)

    def test_changed_facts_with_original_manifest_refuse_before_compiler(self):
        s = self.subject
        _, _, prepared, _ = s.publish_initial()
        changed = s.write_facts(s.initial_facts(pair_id="different-raw-facts"))
        before = s.snapshot()
        self.no_compiler_retry(changed, prepared["manifest_sha256"], code="EPOCH_ALREADY_RECEIPTED")
        self.assertEqual(s.snapshot(), before)

    def test_changed_owner_admission_on_landed_retry_refuses_before_compiler(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        s.reselect("constructed:independently-changed-landed-admission")
        before = s.snapshot()
        self.no_compiler_retry(path, prepared["manifest_sha256"], code="COMPILER_RETRY_ADMISSION_CHANGED")
        self.assertEqual(s.snapshot(), before)

    def test_different_independently_admitted_compiler_never_executes_on_landed_retry(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        marker = s.work / "new-compiler-executed"
        temporary = tempfile.TemporaryDirectory(prefix="typed-successor-source-", dir=HERE)
        self.addCleanup(temporary.cleanup)
        source = CompilerSource(self, pathlib.Path(temporary.name) / "source")
        (source.scripts / "compile-work-graph.py").write_bytes(f"open({str(marker)!r}, 'wb').close()\n".encode())
        source.git("add", "skills/implementaudit/scripts/compile-work-graph.py")
        source.commit()
        # Only this constructed target changes to another explicitly selected
        # source. Its old receipt/intent/run files remain present as evidence.
        s.git("fetch", "--no-tags", str(source.repo), source.head)
        s.git("reset", "--hard", source.head)
        directory = s.repo / "new-compiler-selection"
        directory.mkdir()
        source.select(s.repo, out=directory / "typed-compiler-admission.json")
        before = s.snapshot()
        self.no_compiler_retry(path, prepared["manifest_sha256"], code="COMPILER_RETRY_ADMISSION_CHANGED")
        self.assertFalse(marker.exists())
        self.assertEqual(s.snapshot(), before)

    def pending(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        with self.assertRaises(Crash):
            self.in_process(path, prepared["manifest_sha256"], _typed_replace_run_file=self.crash_at("WORK_GRAPH.json"))
        self.assertIsNotNone(s.ref(self.intent_ref))
        self.assertIsNone(s.ref(self.receipt_ref))
        return path, prepared

    def test_changed_admission_pending_exact_retry_refuses_before_compiler(self):
        s = self.subject
        path, prepared = self.pending()
        s.reselect("constructed:independently-changed-pending-admission")
        before = s.snapshot()
        self.no_compiler_retry(path, prepared["manifest_sha256"], code="COMPILER_RETRY_ADMISSION_CHANGED")
        self.assertEqual(s.snapshot(), before)

    def test_explicit_new_candidate_can_supersede_pending_old_admission(self):
        s = self.subject
        _, previous = self.pending()
        old = s.ref(self.intent_ref)
        s.reselect("constructed:reviewed-pending-successor")
        path, _, prepared = s.prepared(s.initial_facts())
        self.assertNotEqual(prepared["manifest_sha256"], previous["manifest_sha256"])
        result = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)["status"], "PUBLISHED")
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        self.assertEqual(record["supersedes_intent_oid"], old)
        self.assertEqual(record["sources"]["compiler_admission_sha256"], s.admission["admission_pin"]["sha256"])

    def test_retained_v2_source_proof_reads_without_current_compiler_or_selection(self):
        s = self.subject
        s.publish_initial()
        oid = s.ref(self.intent_ref)
        raw = command(["git", "cat-file", "blob", oid], s.repo).stdout
        owner = s.owner()
        s.admission_path.unlink()
        (s.repo / "scripts/native-entry-provision.py").unlink()
        (s.scripts / "compile-work-graph.py").unlink()
        with self.inside(), mock.patch.object(owner, "_load_typed_compiler",
                                             side_effect=AssertionError("historical reader executed compiler")):
            context = owner.discover(CONTROLLER)
            got, record, chain = owner._typed_read_intent(context, owner._load_typed_pair_module(), "G0001")
        self.assertEqual(got, oid)
        self.assertEqual((record, chain), (json.loads(raw), [json.loads(raw)]))
        self.assertEqual(command(["git", "cat-file", "blob", oid], s.repo).stdout, raw)

    def test_new_intent_cannot_drop_admission_or_downgrade_with_new_proof(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        original = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        self.assertEqual(original["schema"], "implementaudit.typed-pair-publication.v2")
        cases = []
        missing = copy.deepcopy(original)
        missing["sources"].pop("compiler_selection")
        cases.append(missing)
        cases.append(dict(original, schema="implementaudit.typed-pair-publication.v1"))
        stripped = copy.deepcopy(original)
        stripped["sources"] = {key: value for key, value in original["sources"].items()
                               if key in {"claim_sha256", "module_sha256", "projection_sha256", "compiler_sha256"}}
        cases.append(stripped)
        for index, record in enumerate(cases):
            with self.subTest(case=index):
                altered = s.git("hash-object", "-w", "--stdin", data=canonical(record))
                s.git("update-ref", self.intent_ref, altered)
                before = s.snapshot()
                self.no_compiler_retry(path, prepared["manifest_sha256"], code="INTENT_MALFORMED")
                self.assertEqual(s.snapshot(), before)

    def test_digest_only_legacy_shape_cannot_gain_current_landed_retry_authority(self):
        s = self.subject
        path, _, prepared, _ = s.publish_initial()
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        record["schema"] = "implementaudit.typed-pair-publication.v1"
        record["sources"] = {key: value for key, value in record["sources"].items()
                             if key in {"claim_sha256", "module_sha256", "projection_sha256", "compiler_sha256"}}
        # The old schema has no independent admission proof. Its shape is
        # historical evidence only, even if obtained by stripping a new record.
        altered = s.git("hash-object", "-w", "--stdin", data=canonical(record))
        s.git("update-ref", self.intent_ref, altered)
        before = s.snapshot()
        self.no_compiler_retry(path, prepared["manifest_sha256"], code="LEGACY_INTENT_NO_CURRENT_ADMISSION")
        self.assertEqual(s.snapshot(), before)

    def test_digest_only_legacy_shape_cannot_replay_pending_exact_candidate(self):
        s = self.subject
        path, prepared = self.pending()
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        record["schema"] = "implementaudit.typed-pair-publication.v1"
        record["sources"] = {key: value for key, value in record["sources"].items()
                             if key in {"claim_sha256", "module_sha256", "projection_sha256", "compiler_sha256"}}
        altered = s.git("hash-object", "-w", "--stdin", data=canonical(record))
        s.git("update-ref", self.intent_ref, altered)
        before = s.snapshot()
        self.no_compiler_retry(path, prepared["manifest_sha256"], code="COMPILER_RETRY_ADMISSION_CHANGED")
        self.assertEqual(s.snapshot(), before)


class ReviewControls(RealGitCase, UpdateHelpers):
    """Non-author review 1: supersession, UPDATE recovery, orphans, G7, T4 guards, codes."""

    # Borrow the Controls helpers without re-running the Controls tests.
    intent_ref, receipt_ref = Controls.intent_ref, Controls.receipt_ref
    in_process, refuse_in_process = Controls.in_process, Controls.refuse_in_process
    not_current, crash_at = Controls.not_current, Controls.crash_at

    # --- B-1: a superseded claim's pending intent is historical ------------------
    def crash_after_intent_then_supersede(self):
        s = self.subject
        path, output, prepared = s.prepared(s.initial_facts())
        with self.assertRaises(Crash):
            self.in_process(path, prepared["manifest_sha256"], _typed_replace_run_file=self.crash_at("WORK_GRAPH.json"))
        stale = s.ref(self.intent_ref)
        self.assertIsNotNone(stale)
        old_run, old_claim = s.run, s.claim_id
        claimed = s.claim("--controller", CONTROLLER, "--supersede-claim", old_claim, "typed successor")
        self.assertEqual(claimed.returncode, 0, claimed.stderr.decode())
        successor = claimed.stdout.decode().strip()
        authored = command([sys.executable, "-B", ROOT / "fixtures/controller-initialization/author_checkpoint.py",
                            "--repo", s.repo, "--run-root", successor, "--source", s.repo, "--purpose",
                            "Supersede the typed fixture claim.", "--next-action", NEXT_ACTION, "--activate"], s.repo)
        self.assertEqual(authored.returncode, 0, authored.stderr.decode())
        s.run = s.repo / successor
        self.assertNotEqual(s.claim_id, old_claim)
        return path, prepared, stale, old_run

    def test_superseded_claim_pending_intent_is_historical_for_publish(self):
        s = self.subject
        old_path, old_prepared, stale, old_run = self.crash_after_intent_then_supersede()
        old_files = {path: path.read_bytes() for path in sorted(old_run.rglob("*")) if path.is_file()}
        # The superseded claim's candidate is never replayed or published.
        s.refusal(s.publish(old_path, old_prepared["manifest_sha256"]), "STALE_CANDIDATE(CONTROLLER_DRIFT)")
        self.assertIsNone(s.ref(self.receipt_ref))
        self.assertEqual(s.ref(self.intent_ref), stale)
        path, output, prepared, published = s.publish_initial()
        self.assertEqual(published["status"], "PUBLISHED")
        record = json.loads(s.git("cat-file", "blob", s.ref(self.intent_ref)))
        self.assertEqual(record["claim_id"], s.claim_id)
        self.assertEqual(record["supersedes_intent_oid"], stale)
        self.assertEqual(s.ref("refs/implementaudit/state-archives/" + CONTROLLER + "/objects/" + stale), stale)
        for name in ("STATE.md", "ROADMAP.md", "owner-map.json", "WORK_GRAPH.json"):
            self.assertEqual((s.run / name).read_bytes(), (output / name).read_bytes(), name)
        body = json.loads((s.run / "STATE.md").read_bytes().split(b"\n")[16])
        self.assertEqual(body["payload"]["identity"]["value"]["claim_id"], s.claim_id)
        self.assertEqual({path: path.read_bytes() for path in sorted(old_run.rglob("*")) if path.is_file()},
                         old_files, "the superseded run root was written")
        current = s.claim("--require-current-continuity", CONTROLLER)
        self.assertEqual(current.stdout.decode().strip(), published["receipt_token"], current.stderr.decode())

    def test_superseded_claim_pending_intent_does_not_block_legacy_resume(self):
        s = self.subject
        self.crash_after_intent_then_supersede()
        legacy = s.claim("--resume-controller", CONTROLLER, "--boundary", "new-session", "--epoch", "G0001")
        self.assertEqual(legacy.returncode, 0, legacy.stderr.decode())
        self.assertIsNotNone(s.ref(self.receipt_ref))

    # --- UPDATE crash recovery (pending intent supplies the predecessor) ---------
    def crashed_attempt(self, attempt):
        """Run one attempt that must end in the injected Crash.

        An interrupted claim is a process that ends; its retry is a later claim
        process. On POSIX the attempt runs in a forked child with every real
        file, ref and lock effect, so the retry is not charged the dead
        attempt's peak under the projection's process-wide memory bound.
        """
        if not hasattr(os, "fork"):
            with self.assertRaises(Crash):
                attempt()
            return
        sys.stdout.flush()
        sys.stderr.flush()
        child = os.fork()
        if child == 0:
            code = 3
            try:
                attempt()
                code = 1
            except Crash:
                code = 0
            except BaseException:
                code = 2
            finally:
                os._exit(code)
        _, status = os.waitpid(child, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0, "the attempt did not end in the injected Crash")

    def crash_update_before_receipt(self):
        s = self.subject
        self.published_initial()
        self.invalidate()
        facts = self.update_facts()
        path, output, prepared = s.prepared(facts)
        g2 = "refs/implementaudit/continuity-receipts/" + CONTROLLER + "/G0002"

        def no_receipt(original):
            def update(context, updates, guards, **kwargs):
                if g2 in updates:
                    raise Crash("injected crash before the G0002 receipt CAS")
                return original(context, updates, guards, **kwargs)
            return update
        self.crashed_attempt(lambda: self.in_process(path, prepared["manifest_sha256"], update_refs=no_receipt))
        self.assertEqual((s.run / "STATE.md").read_bytes(), (output / "STATE.md").read_bytes())
        self.assertIsNone(s.ref(g2))
        self.not_current()
        legacy = s.claim("--resume-controller", CONTROLLER, "--boundary", "manual-resume", "--epoch", "G0002")
        self.assertIn(b"typed publication pending; legacy resume refused", legacy.stderr)
        return facts, path, output, prepared, g2

    def test_update_crash_after_files_rerun_publishes_from_the_intent(self):
        s = self.subject
        _, path, output, prepared, g2 = self.crash_update_before_receipt()
        again = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(again.returncode, 0, again.stderr.decode())
        result = json.loads(again.stdout)
        self.assertEqual((result["status"], result["target_epoch"]), ("PUBLISHED", "G0002"))
        self.assertEqual(s.git("cat-file", "blob", s.ref(g2)).encode() + b"\n", (output / "receipt.predicted").read_bytes())
        current = s.claim("--require-current-continuity", CONTROLLER)
        self.assertEqual(current.stdout.decode().strip(), result["receipt_token"], current.stderr.decode())

    def test_update_crash_then_newer_boundary_reprepares_and_publishes(self):
        s = self.subject
        facts, _, _, _, g2 = self.crash_update_before_receipt()
        first_intent = s.ref("refs/implementaudit/typed-pair-publications/" + CONTROLLER + "/G0002")
        newer = self.invalidate("new-session", "e3")
        facts2 = json.loads(json.dumps(facts))
        facts2["expected"]["invalidation_oid"] = newer
        facts2["expected"]["boundary"] = "new-session"
        for edit in facts2["native_line_edits"]["STATE"]:
            if edit["op"] == "insert_after":
                edit["line"] = edit["line"].replace("| manual-resume |", "| new-session |")
        path2, output2, prepared2 = s.prepared(facts2)
        published = s.publish(path2, prepared2["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        record = json.loads(s.git("cat-file", "blob", s.ref(
            "refs/implementaudit/typed-pair-publications/" + CONTROLLER + "/G0002")))
        self.assertEqual(record["supersedes_intent_oid"], first_intent)
        self.assertEqual(s.git("cat-file", "blob", s.ref(g2)).split("\t")[8], newer)
        self.assertEqual((s.run / "STATE.md").read_bytes(), (output2 / "STATE.md").read_bytes())

    # --- B-2: orphaned temp files ------------------------------------------------
    def test_orphan_temp_file_is_ignored_then_cleared_under_the_lease(self):
        s = self.subject
        facts = s.initial_facts()
        orphan = s.run / (".typed-pair-" + "ab" * 16 + ".tmp")
        orphan.write_bytes(b"partial bytes from a killed writer\n")
        path, _, prepared = s.prepared(facts)
        published = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        self.assertFalse(orphan.exists())

    def test_temp_lookalike_is_still_foreign(self):
        s = self.subject
        facts = s.initial_facts()
        (s.run / ".typed-pair-not-ours.tmp").write_bytes(b"foreign\n")
        _, _, result = s.prepare(facts)
        s.refusal(result, "FOREIGN_RUN_FILE")

    # --- G7: INITIAL binds the initialization HEAD/tree ---------------------------
    def test_initial_after_post_initialization_commit_refuses_head_drift(self):
        s = self.subject
        (s.repo / "fixture.txt").write_text("Committed after activation.\n")
        s.git("-c", "commit.gpgsign=false", "commit", "-qam", "after activation")
        _, _, result = s.prepare(s.initial_facts())
        s.refusal(result, "HEAD_DRIFT")

    # --- T4 guards between the files and the receipt CAS -------------------------
    def after_files(self, action):
        def wrap(original):
            def replace(context, name, allowed, raw):
                result = original(context, name, allowed, raw)
                if name == "STATE.md":
                    action()
                return result
            return replace
        return wrap

    def t4_refusal(self, code, action):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        self.refuse_in_process(code, path, prepared["manifest_sha256"], _typed_replace_run_file=self.after_files(action))

    def test_t4_pointer_appearing_after_files_fails_the_receipt_cas(self):
        s = self.subject
        pointer = "refs/implementaudit/current-generations/" + CONTROLLER
        self.t4_refusal("STALE_CANDIDATE", lambda: s.git(
            "update-ref", pointer, s.git("hash-object", "-w", "--stdin", data=b"constructed authority\n")))
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_t4_head_commit_after_files_fails_the_receipt_cas(self):
        s = self.subject

        def commit():
            (s.repo / "fixture.txt").write_text("Committed during publication.\n")
            s.git("-c", "commit.gpgsign=false", "commit", "-qam", "during publication")
        self.t4_refusal("STALE_CANDIDATE", commit)
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_t4_intent_replaced_after_files_fails_the_receipt_cas(self):
        s = self.subject
        self.t4_refusal("STALE_CANDIDATE", lambda: s.git(
            "update-ref", self.intent_ref, s.git("hash-object", "-w", "--stdin", data=b"concurrent intent\n")))
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_t4_foreign_receipt_is_receipt_conflict(self):
        s = self.subject
        foreign = []

        def land():
            foreign.append(s.git("hash-object", "-w", "--stdin", data=b"foreign receipt\n"))
            s.git("update-ref", self.receipt_ref, foreign[0])
        self.t4_refusal("RECEIPT_CONFLICT", land)
        self.assertEqual(s.ref(self.receipt_ref), foreign[0])

    # --- custody A: loaded derivation sources equal the retained captures --------
    def test_source_swapped_between_derivation_and_retention_refuses(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        before = s.snapshot()
        module = s.scripts / "canonical_typed_pair.py"
        swapped = []

        def swap_after_derivation(original):
            def prepare(context, facts_path, **kwargs):
                result = original(context, facts_path, **kwargs)
                module.write_bytes(module.read_bytes() + b"# swapped after derivation\n")
                swapped.append(True)
                return result
            return prepare
        self.refuse_in_process("SOURCE_PIN_MISMATCH", path, prepared["manifest_sha256"],
                               _typed_prepare=swap_after_derivation)
        self.assertEqual(swapped, [True])
        self.assertEqual(s.snapshot(), before)
        self.assertIsNone(s.ref(self.intent_ref))

    # --- custody B: T3 effects stay inside the retained run-root chain -----------
    @unittest.skipUnless(os.name == "nt", "Windows native directory custody; the POSIX dir_fd path is not exercised here")
    def test_t3_parent_switch_is_blocked_by_the_retained_chain_on_windows(self):
        # The in-process publication is subject to the projection's process-wide
        # peak-memory bound, so the whole control (injection and assertions)
        # runs in a fresh process of this fixture.
        if os.environ.get(FRESH_PROCESS_CHILD) != "1":
            child = subprocess.run([sys.executable, "-B", pathlib.Path(__file__).resolve(), "-v",
                                    "ReviewControls.test_t3_parent_switch_is_blocked_by_the_retained_chain_on_windows"],
                                   capture_output=True, env=dict(os.environ, **{FRESH_PROCESS_CHILD: "1"}))
            self.assertEqual(child.returncode, 0, child.stderr.decode("utf-8", "replace"))
            self.assertIn(b"\nOK", child.stderr)
            return
        self.parent_switch_control()

    def parent_switch_control(self):
        s = self.subject
        path, output, prepared = s.prepared(s.initial_facts())
        base = s.repo / ".IMPLEMENTAUDIT"
        runs, moved = s.run.parent, s.run.parent.with_name("runs-switched")

        def census():
            rows = []
            for p in sorted(s.repo.rglob("*")):
                if s.run in (p, *p.parents) or s.repo / ".git" in (p, *p.parents):
                    continue
                info = p.lstat()
                data = p.read_bytes() if p.is_file() and not p.is_symlink() else None
                rows.append((p.relative_to(s.repo).as_posix(), info.st_ino, info.st_mode,
                             None if data is None else (len(data), hashlib.sha256(data).hexdigest())))
            return rows
        outside = census()
        self.assertIn(base.relative_to(s.repo).as_posix(), [row[0] for row in outside])
        events = []

        class SwitchingOs:
            """Delegates to os; at the first T3 temp-name draw it tries to switch the run root's parent."""
            def __getattr__(self, attribute):
                return getattr(os, attribute)

            @staticmethod
            def urandom(count):
                if not events:
                    try:
                        os.rename(runs, moved)
                    except OSError as exc:
                        events.append("blocked:" + type(exc).__name__)
                    else:
                        events.append("switched")
                        (runs / s.run.name).mkdir(parents=True)
                return os.urandom(count)
        try:
            _, published = self.in_process(path, prepared["manifest_sha256"], os=lambda original: SwitchingOs())
        except Exception as exc:  # report the race outcome first, then the failure
            published = {"status": "RAISED " + repr(exc)}
        self.assertEqual(events, ["blocked:PermissionError"], "the T3 race point did not execute as expected")
        self.assertFalse(moved.exists())
        self.assertEqual(census(), outside, "T3 created, replaced or removed something outside the run root")
        self.assertEqual(published["status"], "PUBLISHED")
        for name in ("STATE.md", "ROADMAP.md", "owner-map.json", "WORK_GRAPH.json"):
            self.assertEqual((s.run / name).read_bytes(), (output / name).read_bytes(), name)

    # --- review 2 m-6: T3 exact-object guards ------------------------------------
    def t3_injection(self, on_urandom=None, on_replace=None):
        """Patches for one T3 race: the current file name, and an os proxy with hooks."""
        current, events = [], []

        def track(original):
            def replace(context, name, allowed, raw):
                current.append((name, raw))
                return original(context, name, allowed, raw)
            return replace

        class RacingOs:
            def __getattr__(self, attribute):
                return getattr(os, attribute)

            @staticmethod
            def urandom(count):
                if on_urandom is not None and not events:
                    events.append("urandom:" + current[-1][0])
                    on_urandom(*current[-1])
                return os.urandom(count)

            @staticmethod
            def replace(source, destination, **kwargs):
                if on_replace is not None and not events and pathlib.PurePath(os.fsdecode(source)).name.startswith(
                        ".typed-pair-"):
                    events.append("replace:" + current[-1][0])
                    return on_replace(source, destination, kwargs, *current[-1])
                return os.replace(source, destination, **kwargs)
        return {"_typed_replace_run_file": track, "os": lambda original: RacingOs()}, events

    def stage_over(self, target, data, kwargs=None):
        """Install a new object holding `data` at `target` (a run-root path or a dir_fd-relative name)."""
        staged = self.subject.work / ("staged-" + os.urandom(8).hex())
        staged.write_bytes(data)
        if kwargs and "src_dir_fd" in kwargs:
            os.replace(staged, os.fsdecode(target), dst_dir_fd=kwargs["src_dir_fd"])
        else:
            os.replace(staged, target)

    def temps(self):
        return sorted(p.name for p in self.subject.run.iterdir() if p.name.startswith(".typed-pair-"))

    def test_t3_name_replaced_before_replace_refuses_and_keeps_the_foreign_object(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        foreign = b"foreign writer bytes at the T3 boundary\n"
        patches, events = self.t3_injection(on_urandom=lambda name, raw: self.stage_over(s.run / name, foreign))
        refused = self.refuse_in_process("FOREIGN_RUN_FILE", path, prepared["manifest_sha256"], **patches)
        self.assertEqual(len(events), 1, events)
        name = events[0].split(":", 1)[1]
        self.assertIn("changed before replacement", str(refused))
        self.assertEqual((s.run / name).read_bytes(), foreign)
        self.assertEqual(self.temps(), [], "the publisher's own temp was not cleaned up")
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_t3_temp_swapped_with_equal_bytes_fails_the_readback_identity(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())

        def swap(source, destination, kwargs, name, raw):
            self.stage_over(source, raw, kwargs)
            return os.replace(source, destination, **kwargs)
        patches, events = self.t3_injection(on_replace=swap)
        owner = s.owner()
        for attribute, value in patches.items():
            setattr(owner, attribute, value(getattr(owner, attribute)))
        with self.inside(), self.assertRaises(owner.CustodyError) as caught:
            owner.publish_typed_pair_v1(owner.discover(CONTROLLER), path, prepared["manifest_sha256"])
        self.assertEqual(len(events), 1, events)
        self.assertIn("readback differs", str(caught.exception))
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_t3_cleanup_never_unlinks_a_foreign_object_at_the_temp_name(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        foreign = b"foreign object at the publisher's temp name\n"
        swapped = []

        def swap_then_fail(source, destination, kwargs, name, raw):
            self.stage_over(source, foreign, kwargs)
            swapped.append(pathlib.PurePath(os.fsdecode(source)).name)
            raise PermissionError("injected replace failure")
        patches, events = self.t3_injection(on_replace=swap_then_fail)
        owner = s.owner()
        for attribute, value in patches.items():
            setattr(owner, attribute, value(getattr(owner, attribute)))
        with self.inside(), self.assertRaises(PermissionError):
            owner.publish_typed_pair_v1(owner.discover(CONTROLLER), path, prepared["manifest_sha256"])
        self.assertEqual(len(events), 1, events)
        self.assertEqual(self.temps(), swapped)
        self.assertEqual((s.run / swapped[0]).read_bytes(), foreign)
        self.assertIsNone(s.ref(self.receipt_ref))

    # --- review 2 m-1: orphan cleanup runs only after the guards -----------------
    def test_orphan_survives_a_refused_publication(self):
        s = self.subject
        facts = s.initial_facts()
        orphan = s.run / (".typed-pair-" + "cd" * 16 + ".tmp")
        orphan.write_bytes(b"partial bytes from a killed writer\n")
        path, _, prepared = s.prepared(facts)
        s.refusal(s.publish(path, "0" * 64), "STALE_CANDIDATE")
        self.assertEqual(orphan.read_bytes(), b"partial bytes from a killed writer\n")

    def test_temp_lookalike_appearing_before_publish_is_never_deleted(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        lookalike = s.run / (".typed-pair-" + "ef" * 15 + "e.tmp")
        orphan = s.run / (".typed-pair-" + "ef" * 16 + ".tmp")
        lookalike.write_bytes(b"not a publisher temp\n")
        orphan.write_bytes(b"partial bytes from a killed writer\n")
        s.refusal(s.publish(path, prepared["manifest_sha256"]), "FOREIGN_RUN_FILE")
        self.assertEqual(lookalike.read_bytes(), b"not a publisher temp\n")
        self.assertEqual(orphan.read_bytes(), b"partial bytes from a killed writer\n")
        self.assertIsNone(s.ref(self.intent_ref))

    def test_exact_retry_clears_orphans_only_after_its_guards(self):
        s = self.subject
        path, _, prepared, first = s.publish_initial()
        orphan = s.run / (".typed-pair-" + "12" * 16 + ".tmp")
        orphan.write_bytes(b"partial bytes from a killed writer\n")
        s.refusal(s.publish(path, "0" * 64), "EPOCH_ALREADY_RECEIPTED")
        self.assertTrue(orphan.exists())
        again = s.publish(path, prepared["manifest_sha256"])
        self.assertEqual(again.returncode, 0, again.stderr.decode())
        self.assertEqual(json.loads(again.stdout)["status"], "EXACT_RETRY_NO_EFFECT")
        self.assertFalse(orphan.exists())

    @unittest.skipUnless(os.name == "nt", "Windows native directory custody; the POSIX dir_fd path is not exercised here")
    def test_orphan_cleanup_parent_switch_is_blocked_by_the_retained_chain_on_windows(self):
        if os.environ.get(FRESH_PROCESS_CHILD) != "1":
            child = subprocess.run([sys.executable, "-B", pathlib.Path(__file__).resolve(), "-v",
                                    "ReviewControls.test_orphan_cleanup_parent_switch_is_blocked_by_the_retained_chain_on_windows"],
                                   capture_output=True, env=dict(os.environ, **{FRESH_PROCESS_CHILD: "1"}))
            self.assertEqual(child.returncode, 0, child.stderr.decode("utf-8", "replace"))
            self.assertIn(b"\nOK", child.stderr)
            return
        s = self.subject
        facts = s.initial_facts()
        orphan = s.run / (".typed-pair-" + "34" * 16 + ".tmp")
        orphan.write_bytes(b"partial bytes from a killed writer\n")
        path, _, prepared = s.prepared(facts)
        runs, moved = s.run.parent, s.run.parent.with_name("runs-switched")
        events = []

        def switch(original):
            def leaf(pin, name):
                if name == orphan.name and not events:
                    try:
                        os.rename(runs, moved)
                    except OSError as exc:
                        events.append("blocked:" + type(exc).__name__)
                    else:
                        events.append("switched")
                        (runs / s.run.name).mkdir(parents=True)
                        (runs / s.run.name / orphan.name).write_bytes(b"decoy\n")
                return original(pin, name)
            return leaf
        _, published = self.in_process(path, prepared["manifest_sha256"], _typed_leaf=switch)
        self.assertEqual(events, ["blocked:PermissionError"])
        self.assertFalse(moved.exists())
        self.assertFalse(orphan.exists())
        self.assertEqual(published["status"], "PUBLISHED")

    @unittest.expectedFailure
    def test_t3_destination_changed_after_the_last_identity_check_is_detected(self):
        # Residual (IMPLICIT_STATES.md, typed publication): a same-claim direct
        # edit landing between the preimage recheck and the pathname replace is
        # overwritten without detection. Expected to fail until T3 installs by
        # an exact-object exchange.
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        foreign = b"same-claim edit after the last identity check\n"

        def overwrite_then_replace(source, destination, kwargs, name, raw):
            self.stage_over(destination if "dst_dir_fd" not in kwargs else destination, foreign,
                            {"src_dir_fd": kwargs["dst_dir_fd"]} if "dst_dir_fd" in kwargs else None)
            return os.replace(source, destination, **kwargs)
        patches, events = self.t3_injection(on_replace=overwrite_then_replace)
        self.refuse_in_process("FOREIGN_RUN_FILE", path, prepared["manifest_sha256"], **patches)

    # --- review 2 m-2 and m-3: helper sources re-read by pathname ----------------
    def swap_after_derivation(self, name):
        return self.helper_swap(self.subject.scripts / name)

    @staticmethod
    def helper_swap(module):
        name = module.name
        swapped = []

        def wrap(original):
            def prepare(context, facts_path, **kwargs):
                result = original(context, facts_path, **kwargs)
                module.write_bytes(module.read_bytes() + b"\n# swapped after derivation\n")
                swapped.append(name)
                return result
            return prepare
        return wrap, swapped

    def test_native_view_helper_swapped_after_derivation_refuses(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        wrap, swapped = self.swap_after_derivation("read-canonical-pair.py")
        refused = self.refuse_in_process("NATIVE_VIEW_INVALID", path, prepared["manifest_sha256"], _typed_prepare=wrap)
        self.assertEqual(swapped, ["read-canonical-pair.py"])
        self.assertIn("source differs", str(refused))
        self.assertIsNone(s.ref(self.intent_ref))

    def test_native_view_helper_swapped_after_update_selection_refuses(self):
        s = self.subject
        self.published_initial()
        self.invalidate()
        path, _, prepared = s.prepared(self.update_facts())
        wrap, swapped = self.swap_after_derivation("validate-phase.sh")
        refused = self.refuse_in_process("NATIVE_VIEW_INVALID", path, prepared["manifest_sha256"], _typed_prepare=wrap)
        self.assertEqual(swapped, ["validate-phase.sh"])
        self.assertIn("source differs", str(refused))
        self.assertIsNone(s.ref("refs/implementaudit/typed-pair-publications/" + CONTROLLER + "/G0002"))

    def test_native_view_helper_swapped_after_retry_selection_refuses_before_effects(self):
        s = self.subject
        _, path, _, prepared, g2 = self.crash_update_before_receipt()
        before = s.snapshot()
        # A retry is a new claim process on the same interrupted checkout.
        # Keep the existing receipt and byte-for-byte snapshot checks here.
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        # Linux spawn can carry the parent's RSS high-water mark across exec.
        # Fork from a clean interpreter there. Require the actual observation.
        method = "forkserver" if sys.platform.startswith("linux") else "spawn"
        with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context(method)) as worker:
            code, swapped, refused = worker.submit(retry_helper_swap, s.repo, path, prepared["manifest_sha256"]).result()
        self.assertTrue(code.startswith("NATIVE_VIEW_INVALID"), code)
        self.assertEqual(swapped, ["read-canonical-pair.py"])
        self.assertIn("source differs", refused)
        self.assertIsNone(s.ref(g2))
        self.assertEqual(s.snapshot(), before)

    def test_native_view_without_a_selected_closure_refuses(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        before = s.snapshot()
        dropped = []

        def wrap(original):
            def validate(context, views, files):
                dropped.append(context.pop("_initialization_source_rows", None) is not None)
                return original(context, views, files)
            return validate
        refused = self.refuse_in_process("SOURCE_PIN_MISMATCH", path, prepared["manifest_sha256"],
                                         _typed_validate_native_view=wrap)
        self.assertEqual(dropped, [True])
        self.assertIn("no selected validator source closure", str(refused))
        self.assertIsNone(s.ref(self.intent_ref))
        self.assertEqual(s.snapshot(), before)

    def test_launcher_and_custody_sources_are_in_the_compared_closure(self):
        for name in ("claim-run.sh", "canonical_custody.py"):
            with self.subTest(name=name):
                if name != "claim-run.sh":
                    self.subject.close()
                    self.subject = TypedRepo(self)
                    self.addCleanup(self.subject.close)
                s = self.subject
                path, _, prepared = s.prepared(s.initial_facts())
                wrap, swapped = self.swap_after_derivation(name)
                refused = self.refuse_in_process("SOURCE_PIN_MISMATCH", path, prepared["manifest_sha256"],
                                                 _typed_prepare=wrap)
                self.assertEqual(swapped, [name])
                self.assertIn(name, str(refused))
                self.assertIsNone(s.ref(self.intent_ref))

    # --- remaining refusal codes -------------------------------------------------
    def test_malformed_same_claim_intent_refuses(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        junk = s.git("hash-object", "-w", "--stdin",
                     data=json.dumps({"claim_id": s.claim_id, "schema": "not-an-intent"}).encode())
        s.git("update-ref", self.intent_ref, junk)
        s.refusal(s.publish(path, prepared["manifest_sha256"]), "INTENT_MALFORMED")
        self.assertIsNone(s.ref(self.receipt_ref))

    def test_preview_binding_mismatch_is_reported_after_visibility(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())
        self.refuse_in_process("PREVIEW_BINDING_MISMATCH", path, prepared["manifest_sha256"],
                               resolve_pre_pointer_guards=lambda original: lambda context: {"altered": True})
        self.assertIsNotNone(s.ref(self.receipt_ref))

    def test_native_view_invalid_refuses_before_the_intent(self):
        s = self.subject
        path, _, prepared = s.prepared(s.initial_facts())

        def invalid(original):
            def validator(*args, **kwargs):
                raise original.__globals__["RotationError"]("constructed structural failure")
            return validator
        self.refuse_in_process("NATIVE_VIEW_INVALID", path, prepared["manifest_sha256"],
                               _initialization_validator=invalid)
        self.assertIsNone(s.ref(self.intent_ref))

    def test_facts_level_codes(self):
        s = self.subject
        cases = []
        facts = s.initial_facts()
        facts["evidence"][0]["sha256"] = "0" * 64
        cases.append((facts, "EVIDENCE_SHA256_MISMATCH"))
        facts = s.initial_facts()
        facts["groups"]["STATE"]["continuation"]["status"] = "not-a-native-status"
        cases.append((facts, "STATUS_VOCABULARY"))
        facts = s.initial_facts()
        facts["groups"]["STATE"]["continuation"]["next_action"] = "split | action"
        cases.append((facts, "NEXT_ACTION_UNREPRESENTABLE"))
        for facts, code in cases:
            _, _, result = s.prepare(facts)
            s.refusal(result, code)


class PureCodes(unittest.TestCase):
    """Pure-module refusals that no consistent observation can reach."""

    def code(self, call):
        with self.assertRaises(TYPED.TypedPairRefusal) as caught:
            call()
        return caught.exception.code

    def test_predecessor_equality(self):
        row = {"field": "/STATE/payload/purpose", "owner": "STATE.md", "source_kind": "PAIR", "source_id": "STATE",
               "source_pointer": "/payload/purpose", "value_sha256": "1" * 64}
        changed = dict(row, value_sha256="2" * 64)
        previous = {"changed": [], "rows": [row], "artifacts": {}}
        self.assertIsNone(TYPED._check_predecessor_equality(previous, [row]))
        self.assertEqual(self.code(lambda: TYPED._check_predecessor_equality(previous, [changed])),
                         "PREDECESSOR_EQUALITY")
        self.assertEqual(self.code(lambda: TYPED._check_predecessor_equality(previous, [])), "PREDECESSOR_EQUALITY")

    def test_frontier_mismatch_from_an_inconsistent_projection(self):
        class Compiler:
            WorkGraphError = ValueError

            @staticmethod
            def compile_frontier_projection(raw):
                return {"active": ["phase-1"], "ready": [], "blocked_summary": {},
                        "counts": {"DONE": 0, "ACTIVE": 2, "READY": 0, "BLOCKED": 0}, "population": 1}

            @staticmethod
            def decode_strict_json_bytes(raw, name):
                return {"cells": [{"id": "phase-1"}]}
        self.assertEqual(self.code(lambda: TYPED.work_graph(None, Compiler, raw=b"{}")), "FRONTIER_MISMATCH")


class MirrorControl(unittest.TestCase):
    def test_double_space_mirror_flagged_before_activation_and_refused_at_publish(self):
        def double_space(subject):
            path = subject.run / "STATE.md"
            text = path.read_bytes().decode("utf-8")
            self.assertIn("| Next action | " + NEXT_ACTION + " |", text)
            path.write_bytes(text.replace("| Next action | " + NEXT_ACTION,
                                          "| Next action |  " + NEXT_ACTION).encode("utf-8"))
            check = subject.claim("--prepare-typed-pair", CONTROLLER, "--check-native", subject.run)
            subject.refusal(check, "MIRROR_ROW_NOT_UNIQUE")
        subject = TypedRepo(self, before_activation=double_space)
        self.addCleanup(subject.close)
        _, _, result = subject.prepare(subject.initial_facts())
        subject.refusal(result, "MIRROR_ROW_NOT_UNIQUE")


def retry_helper_swap(repo, path, expected):
    """Inject the swap in a fresh interpreter without creating another subject."""
    scripts = repo / "skills/implementaudit/scripts"
    owner = load("typed_retry_claim", scripts / "claim-run-rotation.py")
    wrap, swapped = ReviewControls.helper_swap(scripts / "read-canonical-pair.py")
    owner._typed_prepare = wrap(owner._typed_prepare)
    with contextlib.chdir(repo), unittest.TestCase().assertRaises(owner.TypedPublicationRefusal) as caught:
        owner.publish_typed_pair_v1(owner.discover(CONTROLLER), path, expected)
    return caught.exception.code, swapped, str(caught.exception)


def start_profiles_child(repo, scripts):
    """Real pre-pointer read plus START _initial_profiles in this fresh process."""
    owner = load("typed_claim_start_child", pathlib.Path(scripts) / "claim-run-rotation.py")
    start = load("stage_a_start_child", ROOT / "source-peers/native-runtime/prospective-or/owned_stdio_or_start.py")
    with contextlib.chdir(repo):
        context = owner.discover(CONTROLLER)
        snapshot = owner.resolve_pre_pointer_guards(context)
        start._initial_profiles(owner, context, snapshot["predecessor"])
    print("START_PROFILES_OK")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == START_PROFILES_CHILD:
        start_profiles_child(sys.argv[2], sys.argv[3])
    elif sys.argv[1:] == ["--each-test-in-fresh-process"]:
        # The 64 MiB bound is per claim process (lifetime peak). One interpreter
        # per test keeps that lifetime; a shared one accumulates unrelated claims.
        names = sorted(case.id().split(".", 1)[1] for group in
                       unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
                       for case in group)
        if not names:
            raise SystemExit("typed_publication_test: no tests enumerated")
        fresh_process_tests = load("fresh_process_tests", HERE / "fresh_process_tests.py")
        failed = fresh_process_tests.failures(pathlib.Path(__file__).resolve(), names)
        print(f"typed_publication_test: fresh-process invocations with exit 0: {len(names) - len(failed)}/{len(names)} (includes skips; see individual results)")
        if failed:
            raise SystemExit("typed_publication_test: failed: " + ", ".join(failed))
    else:
        unittest.main()
