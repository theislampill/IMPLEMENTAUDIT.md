#!/usr/bin/env python3
"""Exercise source custody and the actual standalone install admission boundary.

These disposable Git fixtures use real source identities and pinned canonical
DEFLATE transport through the package owner's bounded compression provider.
Full release qualification remains in the existing release-asset tests; no
identity, budget or verifier seam is used here.
"""

import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[2]
ROLES = ("canonical_plugin", "standalone_compatibility")
REFERENCE = Path("skills/implementaudit/references/planning-depth.md")


def command(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=True)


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
    compression = None

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="implementaudit-source-boundary-")
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.repo = self.work / "source"
        self.repo.mkdir()
        members = command("git", "-C", str(SOURCE), "ls-files", "--", "skills").stdout.splitlines()
        members += [
            "package/implementaudit-package.json", ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
            "scripts/package-contract.py", "scripts/check-package-contract.sh",
            "scripts/install-codex-from-release.sh", "scripts/install-claude-from-release.sh",
            # The package owner derives its ordinary route from exactly these
            # received source peers. Populate them before testing link custody
            # and install admission, without importing unrelated native peers.
            "source-peers/route-graph/SOURCE_MANIFEST.json",
            "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py",
            "source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py",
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
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "clean")

    def commit(self):
        command("git", "-C", str(self.repo), "add", "--all")
        command("git", "-C", str(self.repo), "-c", "user.name=Package fixture",
                "-c", "user.email=package-fixture@example.invalid", "-c", "commit.gpgsign=false",
                "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Source boundary fixture")

    def artifacts(self, label):
        output = self.work / label
        output.mkdir()
        if type(self).compression is None:
            # Keep the real build owner's bounded byte-keyed reuse within this
            # finite fixture process; all archives still use canonical options
            # and pass the unchanged source, inventory and budget verifier.
            type(self).compression = self.owner._BuildLocalZopfli(self.owner.require_zopfli())
            type(self).addClassCleanup(type(self).compression.clear)
        identity = self.owner.source_identity(self.repo)
        result = {}
        for role in ROLES:
            entries = self.owner.artifact_payload_entries(self.repo, role, self.contract)
            entries.append((self.owner.INVENTORY_NAME,
                            self.owner.inventory_bytes(role, self.contract, identity, entries), 0o644))
            asset = output / self.contract["generated_projections"][role]["artifact"]
            self.owner.write_archive(asset, entries, type(self).compression)
            self.owner.verify_artifact(self.repo, role, asset, self.contract)
            result[role] = asset
        return result

    def install(self, consumer, asset, destination):
        if consumer == "codex":
            option = "--codex-home"
        else:
            option = "--claude-skills-dir"
        return subprocess.run(
            ["bash", str(self.repo / f"scripts/install-{consumer}-from-release.sh"),
             "--asset", str(asset), option, str(destination)],
            cwd=self.repo, text=True, capture_output=True,
        )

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
        for consumer in ("codex", "claude"):
            with self.subTest(consumer=consumer):
                destination = self.work / consumer
                installed = self.install(consumer, artifacts["standalone_compatibility"], destination)
                self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
                self.assert_copy(artifacts["standalone_compatibility"],
                                 self.installed_target(consumer, destination))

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
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "dirty")
        dirty = self.artifacts("dirty")  # Default local verification remains available.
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

    def link(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"filesystem symlink creation unavailable: {error}")

    def assert_source_link_refused(self, diagnostic="symlink"):
        for role in ROLES:
            with self.subTest(role=role):
                with self.assertRaisesRegex(self.owner.ContractError, diagnostic):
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
        # The regular collection comparator distinguishes this physical-root
        # alias guard from missing inputs or an unrelated projection refusal.
        for role in ROLES:
            self.assertTrue(self.owner.artifact_payload_entries(self.repo, role, self.contract))
        source = self.repo / "skills/implementaudit"
        external = self.work / "external-governor"
        source.rename(external)
        self.link(source, external, directory=True)
        self.assertEqual(self.owner.source_identity(self.repo)["worktree_state"], "dirty")
        self.assert_source_link_refused("ordinary generated source directory traverses an alias")


if __name__ == "__main__":
    unittest.main(verbosity=2)
