#!/usr/bin/env python3
"""Finite strict-delivery capture controls; no lifecycle or installed-selection credit."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    owner = load("capture_package_owner", ROOT / "scripts/package-contract.py")
    contract = owner.validate_contract(ROOT)
    base_entries = owner.artifact_payload_entries(ROOT, "standalone_compatibility", contract)
    results = []

    def check(name, value):
        assert value, name
        results.append(name)

    def refused(name, operation, message):
        try:
            operation()
        except SystemExit as exc:
            check(name, message in str(exc))
        else:
            raise AssertionError(name + ": unexpectedly accepted")

    with tempfile.TemporaryDirectory(prefix="resolver-capture-") as temporary:
        base = Path(temporary)
        target = base / "skills" / "skill-selected-capture"

        def fixture(changes=None, extra=()):
            if target.exists():
                shutil.rmtree(target)
            changes = changes or {}
            entries = [(name, changes.get(name, raw), mode) for name, raw, mode in base_entries]
            entries.extend(extra)
            # Expected selection is a producer input, received before target creation.
            inventory = owner.inventory_bytes("standalone_compatibility", contract,
                                               owner.source_identity(ROOT), entries)
            expected = hashlib.sha256(inventory).hexdigest()
            for name, raw, mode in [*entries, (owner.INVENTORY_NAME, inventory, 0o644)]:
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            module = load("selected_capture_resolver", target / "scripts/resolve-internal-skill.py")
            return module, expected

        resolver, expected = fixture()
        governor = target / "SKILL.md"
        for child in resolver.CHILDREN:
            capture = resolver.capture_package_layout(governor, expected, child)
            value = resolver.capture_wire(capture)
            resolver.close_package_capture(capture)
            check("complete-child-capture-" + child,
                  capture[4] == (target / "internal-procedures" / (child + ".md")).read_bytes()
                  and value["pin"] == expected and value["standalone"] is True)
        capture = resolver.capture_package_layout(governor, expected)
        resolver.close_package_capture(capture)
        check("package-only-has-no-child-bytes", capture[2:5] == (None, None, None))
        refused("strict-alias-needs-selection", lambda: resolver.capture_package_layout(governor),
                "requires --expected-inventory-sha256")
        refused("strict-unknown-child", lambda: resolver.capture_package_layout(governor, expected, "other"),
                "outside the closed population")

        original = {name: data for name, data, _ in base_entries}
        changed_package = json.loads(original[owner.PACKAGE_NAME])
        changed_package["extra_public_metadata"] = "accepted by existing public verifier"
        version = json.loads(original[owner.PACKAGE_NAME])["runtime_version"]
        cases = [
            ("exact-package-key-domain", {owner.PACKAGE_NAME: json.dumps(changed_package).encode()}, (),
             "schema or role is not exact"),
            ("governor-name-identity", {"SKILL.md": original["SKILL.md"].replace(
                b"name: implementaudit\n", b"name: other\n", 1)}, (), "disagrees with the executing governor"),
            ("governor-version-identity", {"SKILL.md": original["SKILL.md"].replace(
                ('version: "' + version + '"').encode(), b'version: "0.0.1"', 1)}, (),
             "disagrees with the executing governor"),
            ("standalone-frontmatter-absence", {"internal-procedures/audit-state.md":
                b"---\nname: audit-state\n---\n" + original["internal-procedures/audit-state.md"]}, (),
             "retains discoverable YAML frontmatter"),
            ("standalone-utf8-bytes", {"internal-procedures/audit-state.md": b"\xff"}, (), "UTF8"),
            ("casefold-member-domain", {}, (("templates/case.txt", b"a", 0o644),
                ("templates/CASE.txt", b"b", 0o644)), "path/bytes/digest is not exact"),
        ]
        for name, changes, extra, message in cases:
            resolver, expected = fixture(changes, extra)
            check("public-verifier-keeps-" + name,
                  set(resolver.verify_package_layout(governor, expected)) == set(resolver.CHILDREN))
            if message == "UTF8":
                try:
                    resolver.capture_package_layout(governor, expected, "audit-state")
                except UnicodeError:
                    check("strict-delivery-refuses-" + name, True)
                else:
                    raise AssertionError(name + ": invalid UTF8 accepted")
            else:
                refused("strict-delivery-refuses-" + name,
                        lambda: resolver.capture_package_layout(governor, expected, "audit-state"), message)

        for name, relative in (("child", "internal-procedures/audit-state.md"),
                               ("package", owner.PACKAGE_NAME),
                               ("resolver", "scripts/resolve-internal-skill.py")):
            resolver, expected = fixture()
            capture = resolver.capture_package_layout(governor, expected, "audit-state")
            path = target / relative
            raw = path.read_bytes()
            replacement = path.with_name(path.name + ".replacement")
            replacement.write_bytes(raw)
            replacement.replace(path)
            refused("closing-retains-original-" + name + "-inode",
                    lambda: resolver.close_package_capture(capture), "changed before delivery")

        for name, peer in (("canonical", target.parent / "implementaudit"),
                           ("plugin", base / "plugins/implementaudit")):
            resolver, expected = fixture()
            capture = resolver.capture_package_layout(governor, expected)
            peer.mkdir(parents=True)
            try:
                refused("closing-detects-reserved-" + name + "-peer",
                        lambda: resolver.close_package_capture(capture), "ambiguous aliased standalone")
            finally:
                peer.rmdir()
        resolver, expected = fixture()
        capture = resolver.capture_package_layout(governor, expected)
        extra = target / "temporary-added-member"
        extra.write_bytes(b"temporary")
        extra.unlink()
        refused("closing-keeps-original-directory-observation",
                lambda: resolver.close_package_capture(capture), "directory population changed")

        # Canonical selection keeps its own source domain; it receives no
        # standalone inventory provenance merely because that API exists.
        shutil.rmtree(target)
        canonical = base / "canonical" / "skills"
        governor = canonical / "implementaudit/SKILL.md"
        for child in ("implementaudit", *resolver.CHILDREN):
            destination = canonical / child / "SKILL.md"
            destination.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / "skills" / child / "SKILL.md", destination)
        script = governor.parent / "scripts/resolve-internal-skill.py"
        script.parent.mkdir()
        shutil.copyfile(ROOT / "skills/implementaudit/scripts/resolve-internal-skill.py", script)
        resolver = load("canonical_capture_resolver", script)
        for child in resolver.CHILDREN:
            capture = resolver.capture_package_layout(governor, None, child)
            resolver.close_package_capture(capture)
            check("canonical-capture-no-standalone-provenance-" + child,
                  capture[-1] is False and capture[1] is None
                  and set(dict(capture[6])) == {"SKILL.md", "resolve-internal-skill.py"})

    print(json.dumps({"scope": "CONTROLLED_STRICT_CAPTURE_COMPONENT_ONLY", "controls": len(results),
                      "passed": results, "installed_selection": False, "native_authority": False}, sort_keys=True))


if __name__ == "__main__":
    main()
