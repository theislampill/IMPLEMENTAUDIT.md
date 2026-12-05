#!/usr/bin/env python3
"""Exercise complete standalone alias selection through the actual resolver CLI.

The template uses the canonical projection. Its expected inventory digest is
frozen BEFORE each tamper/foreign-source stimulus. Separately repinned malformed
inputs test schema/physical-file safety only, never independent provenance.
No case claims host selection, child LOAD, continuity or native authority.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
CHILDREN = ("audit-state", "audit-assess", "audit-implement", "audit-andon")
INVENTORY = "IMPLEMENTAUDIT_INVENTORY.json"
RESOLVER = "scripts/resolve-internal-skill.py"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    specification = importlib.util.spec_from_file_location("alias_package_owner", ROOT / "scripts/package-contract.py")
    owner = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(owner)
    contract = owner.validate_contract(ROOT)
    entries = owner.artifact_payload_entries(ROOT, "standalone_compatibility", contract)
    inventory_raw = owner.inventory_bytes("standalone_compatibility", contract, owner.source_identity(ROOT), entries)
    expected_pin = digest(inventory_raw)
    expected_children = {name: data for name, data, _ in entries if name.startswith("internal-procedures/")}
    results = []
    with tempfile.TemporaryDirectory(prefix="standalone-alias-") as temporary:
        base = Path(temporary)
        template = base / "template"
        template.mkdir()
        for name, data, mode in entries:
            destination = template / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            destination.chmod(mode)
        (template / INVENTORY).write_bytes(inventory_raw)
        previous_fixture = None

        def fixture(name, canonical=False, under_skills=False, remote=False):
            nonlocal previous_fixture
            # Each case has finished before the next fixture is requested.
            # Keep complete independent copies without accumulating dozens of
            # whole packages on constrained ordinary engineering hosts.
            if previous_fixture is not None:
                shutil.rmtree(previous_fixture)
            previous_fixture = base / name
            parent = base / name
            if remote:
                parent /= "skills/remote-skills"
            elif under_skills:
                parent /= "skills"
            selected = parent / ("implementaudit" if canonical else "skill-host-allocated-identity")
            shutil.copytree(template, selected)
            return selected

        def check(name, selected, *, allowed=False, child="audit-state", pin=expected_pin,
                  executing=None, expected_error=None, layer="fixed-selection-cli", interleave=None):
            argv = [sys.executable, "-I", "-B", str(executing or selected / RESOLVER),
                    "--governor", str(selected / "SKILL.md"), "--child", child]
            if pin is not None:
                argv.extend(["--expected-inventory-sha256", pin])
            if interleave is not None:
                # A controlled filesystem change between capture and final
                # recheck, not an authentic host event or concurrent lease.
                harness = '''import importlib.util, sys
from pathlib import Path
kind, script, *args = sys.argv[1:]
spec = importlib.util.spec_from_file_location("selected_resolver", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = module.package_population
calls = 0
def changed(root, expected):
    global calls
    calls += 1
    if calls == 2:
        if kind == "member":
            (root / "internal-procedures/audit-state.md").write_bytes(b"changed after capture")
        else:
            (root / "unexpected-after-capture").write_bytes(b"extra")
    return original(root, expected)
module.package_population = changed
raise SystemExit(module.main(args))
'''
                argv = [sys.executable, "-I", "-B", "-c", harness, interleave, *argv[3:]]
            call = subprocess.run(argv, capture_output=True, text=True, timeout=10)
            good = (call.returncode == 0) == allowed
            if allowed:
                path = selected / "internal-procedures" / (child + ".md")
                good = good and call.stdout == str(path) + "\n" and path.read_bytes() == expected_children["internal-procedures/" + child + ".md"]
            else:
                good = good and not call.stdout and (expected_error is None or expected_error in call.stderr)
            results.append({"case": name, "layer": layer, "expected": "RESOLVE" if allowed else "REFUSE",
                            "exit": call.returncode, "passed": bool(good), "stderr": call.stderr.strip()})

        def rewrite_inventory(selected, transform):
            value = json.loads((selected / INVENTORY).read_bytes())
            transform(value)
            raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
            (selected / INVENTORY).write_bytes(raw)
            return digest(raw)

        for child in CHILDREN:
            check("complete-alias-" + child, fixture(child), child=child, allowed=True)
        check("pinned-canonical-standalone", fixture("canonical", canonical=True), allowed=True)
        check("pinned-canonical-at-advertised-host-depth", fixture("remote-canonical", canonical=True, remote=True), allowed=True)
        check("existing-unpinned-canonical-standalone", fixture("canonical-old", canonical=True), pin=None, allowed=True)
        selected = fixture("host-modes")
        for path in (selected / "scripts").rglob("*"):
            if path.is_file():
                path.chmod(0o644)
        check("content-identity-with-nonexecutable-host-modes", selected, allowed=True)
        selected = fixture("unrelated")
        (selected.parent / "another-user-skill").mkdir()
        (selected.parent / "another-user-skill/SKILL.md").write_text("unrelated\n")
        check("unrelated-sibling-is-not-a-package-input", selected, allowed=True)
        check("alias-needs-independent-pin", fixture("no-pin"), pin=None, expected_error="requires --expected-inventory-sha256")
        check("wrong-fixed-pin", fixture("wrong-pin"), pin="0" * 64, expected_error="independently received selection")
        check("malformed-pin", fixture("bad-pin"), pin="not-a-digest", expected_error="64 lowercase")
        for path in (INVENTORY, "IMPLEMENTAUDIT_PACKAGE.json", "scripts/claim-run.sh",
                     *("internal-procedures/" + child + ".md" for child in CHILDREN)):
            selected = fixture("missing-" + path.replace("/", "-"))
            (selected / path).unlink()
            check("missing-" + path, selected)
        for path in ("internal-procedures/audit-state.md", "scripts/claim-run.sh"):
            selected = fixture("tamper-" + path.replace("/", "-"))
            (selected / path).write_bytes(b"different historical or foreign bytes\n")
            check("changed-member-" + path, selected, expected_error="differs from the selected inventory")
            new_body = (selected / path).read_bytes()
            rewrite_inventory(selected, lambda value: [member.update(bytes=len(new_body), sha256=digest(new_body))
                              for member in value["members"] if member["path"] == path])
            check("local-inventory-repin-" + path, selected, expected_error="independently received selection")
        selected = fixture("foreign-source")
        rewrite_inventory(selected, lambda value: value["source"].update(commit="1" * 40, tree="2" * 40))
        check("same-version-foreign-source-under-original-pin", selected, expected_error="independently received selection")
        for path in ("internal-procedures/audit-extra.md", "agents/openai.yaml"):
            selected = fixture("extra-" + path.replace("/", "-"))
            (selected / path).parent.mkdir(parents=True, exist_ok=True)
            (selected / path).write_text("undeclared host or child member\n")
            check("undeclared-" + path, selected, expected_error="undeclared")
        selected = fixture("empty-extra-directory")
        (selected / "undeclared-empty").mkdir()
        check("undeclared-empty-directory", selected, expected_error="undeclared directory")
        selected = fixture("module-shadow")
        marker = selected.parent / "shadow-executed"
        (selected / "scripts/hashlib.py").write_text(
            "from pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('executed')\n")
        check("isolated-caller-does-not-import-package-shadow", selected, expected_error="undeclared member")
        results[-1]["shadow_executed"] = marker.exists()
        results[-1]["passed"] = results[-1]["passed"] and not marker.exists()
        selected = fixture("checkout-fallback")
        check("checkout-resolver-cannot-verify-another-package", selected,
              executing=ROOT / "skills/implementaudit/scripts/resolve-internal-skill.py",
              expected_error="executing resolver is not in")
        check("pin-is-not-ignored-on-canonical-source", ROOT / "skills/implementaudit")
        for name in ("implementaudit", "audit-state"):
            selected = fixture("reserved-peer-" + name)
            (selected.parent / name).mkdir()
            check("reserved-peer-" + name, selected, expected_error="ambiguous aliased standalone")
        selected = fixture("plugin-peer", under_skills=True)
        (selected.parent.parent / "plugins/implementaudit").mkdir(parents=True)
        check("canonical-plugin-peer", selected, expected_error="canonical plugin precedence")
        check("complete-alias-at-advertised-host-depth", fixture("remote-healthy", remote=True), allowed=True)
        for name in ("skills/implementaudit", "skills/audit-state", "plugins/implementaudit"):
            selected = fixture("remote-peer-" + name.replace("/", "-"), remote=True)
            (selected.parent.parent.parent / name).mkdir(parents=True)
            check("advertised-host-depth-peer-" + name, selected, expected_error="ambiguous aliased standalone")
        selected = fixture("remote-canonical-peer", canonical=True, remote=True)
        (selected.parent.parent / "implementaudit").mkdir()
        check("pinned-canonical-at-host-depth-refuses-canonical-peer", selected, expected_error="ambiguous aliased standalone")
        check("member-drift-after-capture", fixture("member-drift"), interleave="member",
              expected_error="changed after capture", layer="controlled-interleaving-only")
        check("population-drift-after-capture", fixture("population-drift"), interleave="population",
              expected_error="undeclared member", layer="controlled-interleaving-only")
        if os.name == "posix":
            if os.geteuid() != 0:
                for name, message in (("undeclared", "undeclared directory"), ("references", "cannot be inspected")):
                    selected = fixture("unreadable-" + name)
                    directory = selected / name
                    directory.mkdir(exist_ok=True)
                    directory.chmod(0)
                    try:
                        check("unreadable-" + name, selected, expected_error=message)
                    finally:
                        directory.chmod(0o755)
            else:
                results.append({"case": "unreadable-directory-controls", "layer": "platform-limit",
                                "expected": "NOT_APPLICABLE", "exit": None, "passed": True,
                                "stderr": "UID 0 bypasses POSIX discretionary read permissions"})
            for path in (INVENTORY, "internal-procedures/audit-state.md"):
                selected = fixture("symlink-" + path.replace("/", "-"))
                member = selected / path
                foreign = base / ("foreign-" + path.replace("/", "-"))
                member.rename(foreign)
                member.symlink_to(foreign)
                check("symlink-" + path, selected, expected_error="unsafe")
            selected = fixture("hardlink")
            os.link(selected / "internal-procedures/audit-state.md", base / "hardlinked-child")
            check("hardlinked-child", selected, expected_error="unsafe")
            selected = fixture("fifo")
            (selected / "internal-procedures/audit-state.md").unlink()
            os.mkfifo(selected / "internal-procedures/audit-state.md")
            check("fifo-child-does-not-block", selected, expected_error="unsafe")
            selected = fixture("ancestor-link")
            alias = base / "linked-parent"
            alias.symlink_to(selected.parent, target_is_directory=True)
            check("symlinked-ancestor", alias / selected.name, expected_error="physical directory")
            selected = fixture("directory-link")
            original = selected / "references"
            foreign = base / "foreign-references"
            original.rename(foreign)
            original.symlink_to(foreign, target_is_directory=True)
            check("symlinked-package-directory", selected, expected_error="directory is aliased")
        else:
            results.append({"case": "posix-physical-controls", "layer": "platform-limit",
                            "expected": "NOT_APPLICABLE", "exit": None, "passed": True,
                            "stderr": "POSIX symlink/hardlink/FIFO controls not executed on this platform"})

        # Repinned malformed fixtures test defensive parsing only. They are not
        # the fixed-oracle source/tamper controls above.
        mutations = [
            ("duplicate-member", lambda v: v["members"].append(copy.deepcopy(v["members"][0])), "unsafe or duplicated"),
            ("traversal-member", lambda v: v["members"][0].update(path="../outside"), "unsafe or duplicated"),
            ("absolute-member", lambda v: v["members"][0].update(path="/outside"), "unsafe or duplicated"),
            ("backslash-member", lambda v: v["members"][0].update(path="references\\outside"), "unsafe or duplicated"),
            ("boolean-byte-count", lambda v: v["members"][0].update(bytes=True), "identity is invalid"),
            ("unbounded-byte-count", lambda v: v["members"][0].update(bytes=2 ** 40), "identity is invalid"),
            ("wrong-artifact-role", lambda v: v.update(artifact_role="canonical_plugin"), "not a standalone"),
            ("missing-source-binding", lambda v: v.pop("source"), "source binding is incomplete"),
            ("missing-required-child-row", lambda v: v.update(members=[m for m in v["members"] if m["path"] != "internal-procedures/audit-state.md"]), "omits a required"),
        ]
        for name, transform, message in mutations:
            selected = fixture("schema-" + name)
            pin = rewrite_inventory(selected, transform)
            check(name, selected, pin=pin, expected_error=message, layer="repinned-schema-control-only")
        for path in ("skills/audit-extra/SKILL.md", ".codex-plugin/plugin.json", "internal-procedures/nested/audit-extra.md"):
            selected = fixture("declared-foreign-" + path.replace("/", "-"))
            destination = selected / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(b"foreign topology")
            pin = rewrite_inventory(selected, lambda value: value["members"].append(
                {"path": path, "bytes": 16, "sha256": digest(b"foreign topology")}))
            check("declared-foreign-" + path, selected, pin=pin, expected_error="foreign layout or child",
                  layer="repinned-schema-control-only")
        selected = fixture("numeric-child-policy")
        package = json.loads((selected / "IMPLEMENTAUDIT_PACKAGE.json").read_bytes())
        for row in package["internal_skills"]:
            row["maintainer_only"] = int(row["maintainer_only"])
            row["directly_invocable"] = int(row["directly_invocable"])
        package_raw = (json.dumps(package, indent=2, sort_keys=True) + "\n").encode()
        (selected / "IMPLEMENTAUDIT_PACKAGE.json").write_bytes(package_raw)
        def numeric_policy(value):
            value["internal_skills"] = package["internal_skills"]
            for member in value["members"]:
                if member["path"] == "IMPLEMENTAUDIT_PACKAGE.json":
                    member.update(bytes=len(package_raw), sha256=digest(package_raw))
        pin = rewrite_inventory(selected, numeric_policy)
        check("numeric-child-policy", selected, pin=pin, expected_error="child entry policy is not canonical",
              layer="repinned-schema-control-only")
        selected = fixture("duplicate-json-key")
        raw = inventory_raw.replace(b'{\n', b'{\n  "schema": "duplicate",\n', 1)
        (selected / INVENTORY).write_bytes(raw)
        check("duplicate-json-key", selected, pin=digest(raw), expected_error="duplicate standalone metadata key",
              layer="repinned-schema-control-only")
    failed = [row for row in results if not row["passed"]]
    print(json.dumps({"scope": "CONTROLLED_STANDALONE_SELECTION_ONLY", "inventory_sha256": expected_pin,
                      "controls": len(results), "failed": len(failed), "results": results,
                      "actual_host_selection": "UNPROVED", "child_delivery": "UNPROVED",
                      "native_authority": False}, sort_keys=True))
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
