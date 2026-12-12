#!/usr/bin/env python3
"""Exercise source custody and the actual standalone install admission boundary.

These disposable Git fixtures use real source identities. Healthy and dirty
artifacts use the product's archive writer and pinned Zopfli compressor, the
subject of the reviewed size limit; rebound transport stays standard DEFLATE.
Two bounded transport controls use a deliberately small, newly committed
fixture package and only the standard-library ZIP writer. They do not measure
the full product's compressed size or replace its writer/install controls.
Full release qualification remains in the existing release-asset tests; no
identity or verifier seam is used here.
"""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import contextmanager

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[2]
ROLES = ("canonical_plugin", "standalone_compatibility")
REFERENCE = Path("skills/implementaudit/references/planning-depth.md")
METADATA = (
    "package/implementaudit-package.json", ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
)

# Load the real callable owner with a previously validated contract. In
# particular, a caller-supplied contract must not bypass source admission.
DIRECT_CALL = """
import importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
root, cached_contract, action, role, target = sys.argv[1:]
root = Path(root)
spec = importlib.util.spec_from_file_location('direct_package_owner', root / 'scripts/package-contract.py')
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
contract = json.loads(Path(cached_contract).read_text())
try:
    if action == 'payload':
        owner.artifact_payload_entries(root, role, contract)
    elif action == 'build':
        owner.build_artifacts(root, Path(target), contract)
    else:
        owner.verify_artifact(root, role, Path(target), contract, require_clean_source=True)
except owner.ContractError as error:
    print(error, file=sys.stderr)
    raise SystemExit(1)
"""


def command(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=True)


def bounded_command(*args, cwd=None, env=None):
    # A FIFO read must be a failure, never a hung suite. Kill the whole installer
    # process group as well as its shell if a regression reaches that read.
    with subprocess.Popen(args, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=(os.name == "posix")) as process:
        try:
            stdout, stderr = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            stdout, stderr = process.communicate()
            raise AssertionError(f"source admission timed out: {args!r}\n{stdout}{stderr}")
        return subprocess.CompletedProcess(args, process.returncode, stdout, stderr)


def snapshot(root):
    if not root.exists():
        return None
    rows = []
    for path in sorted(root.rglob("*")):
        mode = path.lstat().st_mode
        value = os.readlink(path) if stat.S_ISLNK(mode) else (
            hashlib.sha256(path.read_bytes()).hexdigest() if stat.S_ISREG(mode) else None
        )
        rows.append((path.relative_to(root).as_posix(), mode, value))
    return rows


class SourceBoundaryCases(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="implementaudit-source-boundary-")
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.repo = self.work / "source"
        self.repo.mkdir()
        members = command("git", "-C", str(SOURCE), "ls-files", "--", "skills").stdout.splitlines()
        members += [
            "package/budgets/portfolio-v8-owner-approval.md",
            "package/implementaudit-package.json", ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
            "scripts/package-contract.py", "scripts/check-package-contract.sh",
            "scripts/build-release-asset.sh", "scripts/write-release-checksums.sh",
            "scripts/install-codex-from-release.sh", "scripts/install-claude-from-release.sh",
        ]
        for relative in members:
            destination = self.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / relative, destination, follow_symlinks=False)
        command("git", "init", "-q", str(self.repo))
        command("git", "-C", str(self.repo), "config", "core.autocrlf", "false")
        self.commit()
        spec = importlib.util.spec_from_file_location(
            "source_boundary_package_owner", self.repo / "scripts/package-contract.py"
        )
        self.owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.owner)
        self.contract = self.owner.validate_contract(self.repo)
        self.cached_contract = self.work / "validated-contract.json"
        self.cached_contract.write_text(json.dumps(self.contract), encoding="utf-8")
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "clean")

    def commit(self, add_all=True):
        if add_all:
            command("git", "-C", str(self.repo), "add", "--all")
        command("git", "-C", str(self.repo), "-c", "user.name=Package fixture",
                "-c", "user.email=package-fixture@example.invalid", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Source boundary fixture")

    def artifacts(self, label):
        output = self.work / label
        output.mkdir()
        identity = self.owner.source_identity(self.repo)
        result = {}
        # The reviewed size limit governs the final deterministic Zopfli artifact,
        # so write with the product's own archive writer and pinned compressor.
        zopfli_module = self.owner._BuildLocalZopfli(self.owner.require_zopfli())
        try:
            for role in ROLES:
                entries = self.owner.artifact_payload_entries(self.repo, role, self.contract)
                entries.append((self.owner.INVENTORY_NAME,
                                self.owner.inventory_bytes(role, self.contract, identity, entries), 0o644))
                asset = output / self.contract["generated_projections"][role]["artifact"]
                self.owner.write_archive(asset, entries, zopfli_module)
                self.owner.verify_artifact(self.repo, role, asset, self.contract)
                result[role] = asset
        finally:
            zopfli_module.clear()
        return result

    def small_transport_source(self):
        # Create a separate tiny source subject within this disposable fixture.
        # Product source, contract/budgets and verifier/installer bytes stay intact.
        # Preserve the actual selected member names/modes: standalone installers
        # require the existing resource entry set even for a transport fixture.
        members = command("git", "-C", str(self.repo), "ls-files", "--", "skills").stdout.splitlines()
        modes = {relative: stat.S_IMODE((self.repo / relative).stat().st_mode)
                 for relative in members}
        shutil.rmtree(self.repo / "skills")
        for relative in members:
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"Regular source fixture member.\n")
            path.chmod(modes[relative])
        for name in self.contract["required_skills"]:
            path = self.repo / "skills" / name / "SKILL.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f'---\nname: {name}\nmetadata:\n  version: "0.4.1"\n---\n\n'
                f'# {name}\nDisposable source-bound ZIP transport fixture.\n', encoding="utf-8",
            )
        for relative in self.contract["shared_resource_roots"]:
            path = self.repo / relative
            path.mkdir(exist_ok=True)
            (path / "fixture.txt").write_bytes(b"Regular source fixture member.\n")
        # Same source/member bytes produce both the small positive and a valid
        # uncompressed-DEFLATE oversize artifact; only transport encoding differs.
        (self.repo / "skills/implementaudit/references/payload.txt").write_bytes(
            b"Bounded independent ZIP size fixture.\n" * 24000
        )
        self.commit()
        self.assertEqual(self.owner.validate_contract(self.repo), self.contract)
        self.assertEqual(self.fixture_identity()["worktree_state"], "clean")

    def independent_artifacts(self, label, compresslevel):
        # Native owners still derive source membership/inventory. ZIP metadata
        # and compression are authored independently of write_archive/Zopfli.
        output = self.work / label
        output.mkdir()
        result = {}
        for role in ROLES:
            entries = self.owner.artifact_payload_entries(self.repo, role, self.contract)
            entries.append(("IMPLEMENTAUDIT_INVENTORY.json", self.owner.inventory_bytes(
                role, self.contract, self.fixture_identity(), entries), 0o644))
            asset = output / self.contract["generated_projections"][role]["artifact"]
            with zipfile.ZipFile(asset, "w", compression=zipfile.ZIP_DEFLATED,
                                 compresslevel=compresslevel) as archive:
                for name, data, mode in sorted(entries):
                    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | mode) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(info, data, compresslevel=compresslevel)
            result[role] = asset
        return result

    def install(self, consumer, asset, destination):
        if consumer == "codex":
            option = "--codex-home"
        else:
            option = "--claude-skills-dir"
        return bounded_command(
            "bash", str(self.repo / f"scripts/install-{consumer}-from-release.sh"),
            "--asset", str(asset), option, str(destination), cwd=self.repo,
        )

    def cli(self, *args):
        return bounded_command(sys.executable, str(self.repo / "scripts/package-contract.py"),
                               "--repo-root", str(self.repo), *map(str, args), cwd=self.repo)

    def wrapper(self, *args, env=None):
        return bounded_command("bash", str(self.repo / "scripts/build-release-asset.sh"),
                               *map(str, args), cwd=self.repo, env=env)

    def direct(self, action, role="", target=""):
        return bounded_command(sys.executable, "-c", DIRECT_CALL, str(self.repo),
                               str(self.cached_contract), action, role, str(target), cwd=self.repo)

    def fixture_identity(self):
        # Independent Git observation, without an identity or membership mock.
        return {
            "commit": command("git", "-C", str(self.repo), "rev-parse", "HEAD").stdout.strip(),
            "tree": command("git", "-C", str(self.repo), "show", "-s", "--format=%T", "HEAD").stdout.strip(),
            "worktree_state": "dirty" if command(
                "git", "-C", str(self.repo), "status", "--porcelain", "--untracked-files=all"
            ).stdout.strip() else "clean",
        }

    def rebound_artifacts(self, healthy, label, metadata_bytes=None):
        """Adversarial transport: healthy bytes, real new identity, fresh hashes.

        No candidate payload derivation or inventory constructor runs after
        mutation. A stale archive's source mismatch cannot satisfy this oracle.
        """
        output = self.work / label
        output.mkdir()
        identity = self.fixture_identity()
        result = {}
        prepared = {}
        for role, original in healthy.items():
            with zipfile.ZipFile(original) as archive:
                inventory = json.loads(archive.read("IMPLEMENTAUDIT_INVENTORY.json"))
                entries = [(info.filename, archive.read(info.filename),
                            stat.S_IMODE(info.external_attr >> 16)) for info in archive.infolist()
                           if info.filename != "IMPLEMENTAUDIT_INVENTORY.json"]
            if metadata_bytes:
                replacements = dict(metadata_bytes)
                replacements["IMPLEMENTAUDIT_PACKAGE.json"] = replacements.pop(METADATA[0])
                entries = [(name, replacements.get(name, data), mode) for name, data, mode in entries]
            inventory["source"] = identity
            inventory["members"] = [
                {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                for name, data, _mode in entries
            ]
            asset = output / original.name
            entries.append(("IMPLEMENTAUDIT_INVENTORY.json",
                            (json.dumps(inventory, indent=2, sort_keys=True) + "\n").encode(), 0o644))
            prepared[role] = entries
            result[role] = asset

        # Only transport uses the real writer here: no source admission,
        # payload derivation or inventory constructor runs after mutation.
        compressor = self.owner._BuildLocalZopfli(self.owner.require_zopfli())
        try:
            for role, asset in result.items():
                self.owner.write_archive(asset, prepared[role], compressor)
                self.owner.enforce_budget_size(self.contract, role, asset.stat().st_size)
                with zipfile.ZipFile(asset) as archive:
                    observed = json.loads(archive.read("IMPLEMENTAUDIT_INVENTORY.json"))
                    self.assertEqual(observed["source"], self.fixture_identity())
                    self.assertEqual(observed["members"], [
                        {"path": name, "bytes": len(archive.read(name)),
                         "sha256": hashlib.sha256(archive.read(name)).hexdigest()}
                        for name in archive.namelist() if name != "IMPLEMENTAUDIT_INVENTORY.json"
                    ])
        finally:
            compressor.clear()
        return result

    def assert_metadata_refusal(self, result, relative, reason):
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, f"unadmitted metadata accepted: {relative}")
        self.assertIn("required package metadata", output)
        self.assertIn(relative, output)
        self.assertIn(reason, output)

    @contextmanager
    def metadata_mutation(self, relative, kind):
        path = self.repo / relative
        original = path.read_bytes()
        ignore = self.repo / ".gitignore"
        try:
            if kind == "symlink":
                external = self.work / "external-metadata.json"
                external.write_bytes(original)
                path.unlink()
                self.link(path, external)
                self.commit()
            elif kind in {"ignored", "untracked"}:
                command("git", "-C", str(self.repo), "rm", "--cached", "--", relative)
                if kind == "ignored":
                    ignore.write_text(f"/{relative}\n", encoding="utf-8")
                self.commit(add_all=(kind == "ignored"))
            else:
                path.unlink()
                if kind == "directory":
                    path.mkdir()
                else:
                    os.mkfifo(path)
            mode = path.lstat().st_mode
            tracked = command("git", "-C", str(self.repo), "ls-files", "--", relative).stdout.splitlines()
            self.assertEqual(relative in tracked, kind not in {"ignored", "untracked"})
            self.assertEqual(stat.S_ISREG(mode), kind in {"ignored", "untracked"})
            self.assertEqual(stat.S_ISLNK(mode), kind == "symlink")
            self.assertEqual(self.fixture_identity()["worktree_state"],
                             "clean" if kind in {"symlink", "ignored"} else "dirty")
            yield
        finally:
            if path.is_dir() and not path.is_symlink():
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
            path.write_bytes(original)
            if kind == "ignored":
                ignore.unlink(missing_ok=True)
            # Only these disposable fixture repositories are committed.
            if self.fixture_identity()["worktree_state"] != "clean":
                self.commit()

    def check_metadata_population(self, kind):
        reason = "symlink" if kind == "symlink" else (
            "untracked" if kind in {"ignored", "untracked"} else "non-regular"
        )
        for index, relative in enumerate(METADATA):
            with self.subTest(path=relative, kind=kind):
                label = f"{kind}-{index}"
                healthy = self.artifacts(label + "-healthy")
                with self.metadata_mutation(relative, kind):
                    adversarial = self.rebound_artifacts(healthy, label + "-adversarial")
                    for role in ROLES:
                        self.assert_metadata_refusal(self.direct("payload", role), relative, reason)
                        self.assert_metadata_refusal(self.direct("verify", role, adversarial[role]), relative, reason)
                        self.assert_metadata_refusal(self.cli("--require-clean-source", "--verify-artifact",
                                                             role, adversarial[role]), relative, reason)
                    for existing in (False, True):
                        output = self.work / f"{label}-build-{existing}"
                        if existing:
                            output.mkdir()
                            for artifact in self.contract["generated_projections"].values():
                                (output / artifact["artifact"]).write_bytes(b"Previous artifact must survive.\n")
                        before = snapshot(output)
                        for route in ("direct", "cli", "wrapper"):
                            if route == "direct":
                                result = self.direct("build", target=output)
                            elif route == "cli":
                                result = self.cli("--build", output)
                            else:
                                result = self.wrapper(output)
                            self.assert_metadata_refusal(result, relative, reason)
                            self.assertEqual(snapshot(output), before)
                        for consumer in ("codex", "claude"):
                            destination = self.work / f"{label}-{consumer}-{existing}"
                            if existing:
                                destination.mkdir()
                                (destination / "keep.txt").write_text("Prior destination.\n")
                            before = snapshot(destination)
                            self.assert_metadata_refusal(self.install(consumer, adversarial["standalone_compatibility"],
                                                                      destination), relative, reason)
                            self.assertEqual(snapshot(destination), before)
                            plugin_root = self.work / f"{label}-plugin-{consumer}-{existing}"
                            if existing:
                                plugin_root.mkdir()
                                (plugin_root / ".implementaudit-isolated-host-root").touch()
                                (plugin_root / "keep.txt").write_text("Prior plugin destination.\n")
                            before = snapshot(plugin_root)
                            self.assert_metadata_refusal(self.cli("--install-plugin", consumer, plugin_root,
                                                                  adversarial["canonical_plugin"]), relative, reason)
                            self.assertEqual(snapshot(plugin_root), before)
                    temporary_root = self.work / (label + "-check-temporary")
                    temporary_root.mkdir()
                    (temporary_root / "keep.txt").write_text("Unrelated temporary input.\n")
                    before = snapshot(temporary_root), snapshot(self.repo / "dist")
                    result = self.wrapper("--check", env={**os.environ, "TMPDIR": str(temporary_root)})
                    self.assert_metadata_refusal(result, relative, reason)
                    self.assertEqual((snapshot(temporary_root), snapshot(self.repo / "dist")), before)

    def test_each_directly_linked_metadata_input_refuses_shipping(self):
        self.check_metadata_population("symlink")

    def test_each_ignored_regular_metadata_input_refuses_shipping(self):
        self.check_metadata_population("ignored")

    def test_each_untracked_regular_metadata_input_refuses_shipping(self):
        self.check_metadata_population("untracked")

    def test_each_directory_metadata_input_refuses_before_read(self):
        self.check_metadata_population("directory")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO creation is unavailable")
    def test_each_fifo_metadata_input_refuses_before_read(self):
        self.check_metadata_population("fifo")

    def test_coordinated_unbound_metadata_changes_refuse_at_fixed_source(self):
        for kind in ("symlink", "ignored"):
            with self.subTest(kind=kind):
                healthy = self.artifacts(kind + "-combined-healthy")
                original = {relative: (self.repo / relative).read_bytes() for relative in METADATA}
                external = self.work / (kind + "-combined-metadata")
                external.mkdir()
                try:
                    if kind == "symlink":
                        for index, relative in enumerate(METADATA):
                            target = external / f"{index}.json"
                            target.write_bytes(original[relative])
                            (self.repo / relative).unlink()
                            self.link(self.repo / relative, target)
                    else:
                        (self.repo / ".gitignore").write_text(
                            "".join(f"/{relative}\n" for relative in METADATA), encoding="utf-8"
                        )
                        command("git", "-C", str(self.repo), "rm", "--cached", "--", *METADATA)
                    self.commit()
                    identity = self.fixture_identity()
                    self.assertEqual(identity["worktree_state"], "clean")
                    for version in ("original", "changed"):
                        metadata_bytes = dict(original)
                        if version == "changed":
                            for relative, data in original.items():
                                value = json.loads(data)
                                value["description"] += " Coordinated external change."
                                if relative.endswith("marketplace.json"):
                                    value["plugins"][0]["description"] = value["description"]
                                metadata_bytes[relative] = (json.dumps(value, indent=2) + "\n").encode()
                        for relative, data in metadata_bytes.items():
                            (self.repo / relative).write_bytes(data)
                        contract = self.owner.validate_contract(self.repo)
                        self.cached_contract.write_text(json.dumps(contract), encoding="utf-8")
                        self.assertEqual(self.fixture_identity(), identity)
                        label = f"{kind}-combined-{version}"
                        adversarial = self.rebound_artifacts(healthy, label, metadata_bytes)
                        for role in ROLES:
                            self.assert_metadata_refusal(self.direct("verify", role, adversarial[role]),
                                                         METADATA[0], kind if kind == "symlink" else "untracked")
                        output = self.work / (label + "-build")
                        self.assert_metadata_refusal(self.cli("--build", output), METADATA[0],
                                                     kind if kind == "symlink" else "untracked")
                        self.assertIsNone(snapshot(output))
                finally:
                    for relative, data in original.items():
                        (self.repo / relative).unlink()
                        (self.repo / relative).write_bytes(data)
                    (self.repo / ".gitignore").unlink(missing_ok=True)
                    self.cached_contract.write_text(json.dumps(self.contract), encoding="utf-8")
                    if self.fixture_identity()["worktree_state"] != "clean":
                        self.commit()

    def installed_target(self, consumer, destination):
        return destination / "skills/implementaudit" if consumer == "codex" else destination

    def assert_copy(self, asset, target):
        with zipfile.ZipFile(asset) as archive:
            expected = set(archive.namelist())
            observed = {path.relative_to(target).as_posix() for path in target.rglob("*")
                        if path.is_file()}
            self.assertEqual(observed, expected)
            for name in expected:
                self.assertEqual((target / name).read_bytes(), archive.read(name), name)

    def test_regular_sources_and_actual_clean_installers(self):
        artifacts = self.artifacts("regular")
        for role, asset in artifacts.items():
            self.owner.verify_artifact(self.repo, role, asset, self.contract,
                                       require_clean_source=True)
            result = self.cli("--require-clean-source", "--verify-artifact", role, asset)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for consumer in ("codex", "claude"):
            with self.subTest(consumer=consumer):
                destination = self.work / consumer
                installed = self.install(consumer, artifacts["standalone_compatibility"], destination)
                self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
                self.assert_copy(artifacts["standalone_compatibility"],
                                 self.installed_target(consumer, destination))

    def test_small_independent_zip_reaches_verifiers_and_clean_installers(self):
        self.small_transport_source()
        artifacts = self.independent_artifacts("independent-small", compresslevel=9)
        for role, asset in artifacts.items():
            budget = self.contract["budgets"][role]
            self.assertLess(asset.stat().st_size, budget["cap_bytes"] - budget["reserve_bytes"])
            self.owner.verify_artifact(self.repo, role, asset, self.contract,
                                       require_clean_source=True)
            result = self.cli("--require-clean-source", "--verify-artifact", role, asset)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for consumer in ("codex", "claude"):
            with self.subTest(consumer=consumer):
                destination = self.work / ("independent-" + consumer)
                installed = self.install(consumer, artifacts["standalone_compatibility"], destination)
                self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
                self.assert_copy(artifacts["standalone_compatibility"],
                                 self.installed_target(consumer, destination))
                host = self.work / ("independent-plugin-" + consumer)
                host.mkdir()
                (host / ".implementaudit-isolated-host-root").touch()
                installed = self.cli("--install-plugin", consumer, host, artifacts["canonical_plugin"])
                self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
                self.assert_copy(artifacts["canonical_plugin"], host / "plugins/implementaudit")

    def test_structurally_valid_oversize_zip_reaches_actual_size_refusal(self):
        self.small_transport_source()
        small = self.independent_artifacts("independent-small", compresslevel=9)
        oversized = self.independent_artifacts("independent-oversize", compresslevel=0)
        for role in ROLES:
            with self.subTest(role=role):
                self.owner.verify_artifact(self.repo, role, small[role], self.contract,
                                           require_clean_source=True)
                with zipfile.ZipFile(small[role]) as positive, zipfile.ZipFile(oversized[role]) as negative:
                    self.assertIsNone(negative.testzip())
                    self.assertEqual(positive.namelist(), negative.namelist())
                    for name in positive.namelist():
                        self.assertEqual(positive.read(name), negative.read(name), name)
                self.assertGreater(oversized[role].stat().st_size,
                                   self.contract["budgets"][role]["cap_bytes"])
                # This error follows all shape, inventory and source-parity checks
                # and consumes asset.stat().st_size; a numeric mock cannot satisfy it.
                with self.assertRaisesRegex(self.owner.ContractError, "artifact exceeds reviewed cap"):
                    self.owner.verify_artifact(self.repo, role, oversized[role], self.contract,
                                               require_clean_source=True)
                refused = self.cli("--require-clean-source", "--verify-artifact", role, oversized[role])
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("artifact exceeds reviewed cap", refused.stdout + refused.stderr)

    def test_matching_dirty_artifacts_refuse_before_destination_changes(self):
        clean = self.artifacts("clean")
        prior = {}
        for consumer in ("codex", "claude"):
            destination = self.work / (consumer + "-existing")
            installed = self.install(consumer, clean["standalone_compatibility"], destination)
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            prior[consumer] = (destination, snapshot(destination))
        with (self.repo / REFERENCE).open("a", encoding="utf-8") as stream:
            stream.write("\nDisposable source-boundary change.\n")
        for relative in METADATA:
            with (self.repo / relative).open("a", encoding="utf-8") as stream:
                stream.write("\n")
        self.owner.validate_contract(self.repo)
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "dirty")
        dirty = self.artifacts("dirty")  # Default local verification remains available.
        for role, asset in dirty.items():
            result = self.direct("verify", role, asset)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("release/install artifact source binding is dirty", result.stdout + result.stderr)
        for consumer in ("codex", "claude"):
            for existing in (False, True):
                with self.subTest(consumer=consumer, existing=existing):
                    destination, before = prior[consumer] if existing else (
                        self.work / (consumer + "-absent"), None
                    )
                    refused = self.install(consumer, dirty["standalone_compatibility"], destination)
                    self.assertNotEqual(refused.returncode, 0, "matching dirty install passed")
                    self.assertIn("release/install artifact source binding is dirty",
                                  refused.stdout + refused.stderr)
                    self.assertEqual(snapshot(destination), before)

    def test_nonshipping_readme_link_remains_allowed_and_absent(self):
        external = self.work / "external-readme.md"
        external.write_text("Nonshipping external README.\n", encoding="utf-8")
        self.link(self.repo / "README.md", external)
        self.commit()
        for role, asset in self.artifacts("nonshipping-readme").items():
            self.owner.verify_artifact(self.repo, role, asset, self.contract, require_clean_source=True)
            with zipfile.ZipFile(asset) as archive:
                self.assertNotIn("README.md", archive.namelist())

    def test_admitted_metadata_mismatch_still_refuses_before_build(self):
        for index, relative in enumerate(METADATA):
            with self.subTest(path=relative):
                path = self.repo / relative
                original = path.read_bytes()
                changed = json.loads(original)
                changed["description"] += " Mismatched metadata fixture."
                path.write_text(json.dumps(changed), encoding="utf-8")
                try:
                    self.assertTrue(stat.S_ISREG(path.lstat().st_mode))
                    self.assertIn(relative, command("git", "-C", str(self.repo), "ls-files", "--", relative).stdout.splitlines())
                    output = self.work / f"mismatch-{index}"
                    result = self.cli("--build", output)
                    self.assertNotEqual(result.returncode, 0)
                    expected = METADATA[1] if relative == METADATA[0] else relative
                    self.assertIn(f"{expected} content", result.stdout + result.stderr)
                    self.assertIsNone(snapshot(output))
                finally:
                    path.write_bytes(original)

    def link(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"filesystem symlink creation unavailable: {error}")

    def assert_source_link_refused(self):
        for role in ROLES:
            with self.subTest(role=role):
                with self.assertRaisesRegex(self.owner.ContractError, "symlink"):
                    self.owner.artifact_payload_entries(self.repo, role, self.contract)

    def test_committed_file_link_cannot_import_external_bytes(self):
        external = self.work / "external-reference.md"
        external.write_text("External marker absent from Git source.\n", encoding="utf-8")
        source = self.repo / REFERENCE
        source.unlink()
        self.link(source, external)
        self.commit()
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "clean")
        self.assert_source_link_refused()

    def test_committed_broken_link_cannot_silently_drop_member(self):
        source = self.repo / REFERENCE
        source.unlink()
        self.link(source, self.work / "absent-reference.md")
        self.commit()
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "clean")
        self.assert_source_link_refused()

    def test_committed_directory_link_cannot_silently_drop_descendants(self):
        source = self.repo / "skills/implementaudit/references"
        external = self.work / "external-references"
        source.rename(external)
        self.link(source, external, directory=True)
        self.commit()
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "clean")
        self.assert_source_link_refused()

    def test_governor_root_alias_refuses_at_collection(self):
        source = self.repo / "skills/implementaudit"
        external = self.work / "external-governor"
        source.rename(external)
        self.link(source, external, directory=True)
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "dirty")
        self.assert_source_link_refused()


if __name__ == "__main__":
    unittest.main(verbosity=2)
