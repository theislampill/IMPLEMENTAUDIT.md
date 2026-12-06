#!/usr/bin/env python3
"""Bounded independent review. Only disposable fixture/evidence writes occur.

No author fixture helper is imported. Standard-DEFLATE transports are test
inputs, not canonical build, compression, installation or release evidence.
"""
import datetime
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
import time
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parents[1] / "IMPLEMENTAUDIT.md"
BASE = "61cd36886d3857f9897f15b4b80185257396834f"
OWNER = "scripts/package-contract.py"
EXPECTED = "8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0"
META = ("package/implementaudit-package.json", ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json")
ROLES = ("canonical_plugin", "standalone_compatibility")
RESULT = {"status": "IN_PROGRESS", "started_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "scope": "independent local real-Git standard-DEFLATE fixture probes; no canonical build or native-host claim",
          "candidate_builder_sha256": EXPECTED, "baseline_commit": BASE, "observations": []}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(value):
    RESULT["observations"].append(value)
    (HERE / "independent-results.json").write_text(json.dumps(RESULT, indent=2) + "\n")


def run(args, cwd=None, timeout=6):
    started = time.monotonic()
    with subprocess.Popen(list(map(str, args)), cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
            return {"exit": process.returncode, "timeout": True, "stdout": stdout,
                    "stderr": stderr, "elapsed": round(time.monotonic()-started, 4)}
    return {"exit": process.returncode, "timeout": False, "stdout": stdout,
            "stderr": stderr, "elapsed": round(time.monotonic()-started, 4)}


def checked(args, cwd=None):
    result = run(args, cwd)
    assert result["exit"] == 0 and not result["timeout"], (list(map(str, args)), result)
    return result["stdout"].strip()


def git(root, *args):
    return checked(["git", "-C", root, *args])


def commit(root):
    git(root, "add", "-A")
    git(root, "-c", "user.name=Independent review fixture", "-c", "user.email=review@example.invalid",
        "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", "commit", "-qm", "Review fixture")


def identity(root):
    return {"commit": git(root, "rev-parse", "HEAD"), "tree": git(root, "rev-parse", "HEAD^{tree}"),
            "worktree_state": "dirty" if git(root, "status", "--porcelain", "--untracked-files=all") else "clean"}


def tree(path):
    if not path.exists():
        return None
    rows = []
    for item in sorted(path.rglob("*")):
        mode = item.lstat().st_mode
        value = os.readlink(item) if stat.S_ISLNK(mode) else digest(item.read_bytes()) if stat.S_ISREG(mode) else None
        rows.append((item.relative_to(path).as_posix(), mode, value))
    return rows


def load(path, label):
    spec = importlib.util.spec_from_file_location(label, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[label] = module
    spec.loader.exec_module(module)
    return module


CALL = r"""
import importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
owner,root,contract,operation,role,asset,target,strict=sys.argv[1:]
spec=importlib.util.spec_from_file_location('independent_called_owner',owner)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
root=Path(root);contract=json.loads(Path(contract).read_text())
try:
 if operation=='verify':m.verify_artifact(root,role,Path(asset),contract,require_clean_source=(strict=='true'))
 elif operation=='payload':m.artifact_payload_entries(root,role,contract)
 elif operation=='build':m.build_artifacts(root,Path(target),contract)
 elif operation=='install':m.install_plugin(root,role,target,asset,contract,False)
except m.ContractError as error:
 print(str(error),file=sys.stderr);raise SystemExit(1)
"""


def invoke(owner, root, contract, action, role="", asset="", target="", strict=True):
    return run([sys.executable, "-c", CALL, owner, root, contract, action, role, asset, target,
                "true" if strict else "false"], root)


def cli(root, *args):
    return run([sys.executable, root / OWNER, "--repo-root", root, *args], root)


def refusal(result, relative, word):
    text = result["stdout"] + result["stderr"]
    assert not result["timeout"] and result["exit"] != 0, (relative, word, result)
    assert "required package metadata" in text and relative in text and word in text, result


def transport(root, contract, entries, output):
    """Independent inventory and ZIP assembly at actual current fixture identity."""
    output.mkdir()
    result = {}
    for role, members in entries.items():
        payload = sorted(members)
        inventory = {"schema": contract["inventory_contract"]["format"], "artifact_role": role,
                     **{key: contract[key] for key in ("package_name", "runtime_version", "release_family",
                                                      "public_governor", "required_skills", "internal_skills")},
                     "source": identity(root),
                     "members": [{"path": name, "bytes": len(data), "sha256": digest(data)} for name, data, _ in payload]}
        path = output / contract["generated_projections"][role]["artifact"]
        all_members = payload + [("IMPLEMENTAUDIT_INVENTORY.json",
                                  (json.dumps(inventory, sort_keys=True, indent=2)+"\n").encode(), 0o644)]
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data, mode in sorted(all_members):
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (stat.S_IFREG | mode) << 16
                archive.writestr(info, data, compresslevel=9)
        with zipfile.ZipFile(path) as archive:
            actual = json.loads(archive.read("IMPLEMENTAUDIT_INVENTORY.json"))
            assert actual["source"] == identity(root)
            assert actual["members"] == [{"path": name, "bytes": len(archive.read(name)),
                                           "sha256": digest(archive.read(name))}
                                          for name in archive.namelist() if name != "IMPLEMENTAUDIT_INVENTORY.json"]
        result[role] = path
    return result


def main():
    current = (CHECKOUT / OWNER).read_bytes()
    assert digest(current) == EXPECTED, "frozen builder changed before review"
    baseline_bytes = subprocess.check_output(["git", "-C", str(CHECKOUT), "show", BASE+":"+OWNER])
    assert digest(baseline_bytes) == "b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f"
    RESULT["baseline_builder_sha256"] = digest(baseline_bytes)
    RESULT["checkout_head"] = git(CHECKOUT, "rev-parse", "HEAD")
    RESULT["python"] = sys.version
    with tempfile.TemporaryDirectory(prefix="independent-metadata-", dir=HERE) as temporary:
        work = Path(temporary)
        root = work / "repo"
        root.mkdir()
        members = git(CHECKOUT, "ls-files", "--", "skills").splitlines()
        members += [*META, OWNER, "scripts/check-package-contract.sh",
                    "scripts/install-codex-from-release.sh", "scripts/install-claude-from-release.sh"]
        for relative in members:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CHECKOUT / relative, path, follow_symlinks=False)
        git(root, "init", "-q")
        git(root, "config", "core.autocrlf", "false")
        commit(root)
        baseline = work / "baseline-owner.py"
        baseline.write_bytes(baseline_bytes)
        candidate = load(root / OWNER, "independent_review_candidate")
        contract = candidate.validate_contract(root)
        cache = work / "contract.json"
        cache.write_text(json.dumps(contract))
        entries = {role: candidate.artifact_payload_entries(root, role, contract) for role in ROLES}
        healthy = transport(root, contract, entries, work / "healthy")
        for role in ROLES:
            result = invoke(root / OWNER, root, cache, "verify", role, healthy[role])
            assert result["exit"] == 0 and not result["timeout"], result
            record({"case": "healthy_real_git_strict", "role": role, "result": result,
                    "source": identity(root), "transport_sha256": digest(healthy[role].read_bytes())})

        for kind in ("symlink", "ignored", "untracked", "directory", "fifo", "missing", "broken_symlink"):
            for number, relative in enumerate(META):
                path = root / relative
                original = path.read_bytes()
                ignore = root / ".gitignore"
                ext = work / (kind + str(number) + ".json")
                if kind in ("symlink", "broken_symlink"):
                    if kind == "symlink":
                        ext.write_bytes(original)
                    path.unlink()
                    path.symlink_to(ext)
                    commit(root)
                elif kind in ("ignored", "untracked"):
                    path.unlink()
                    if kind == "ignored":
                        ignore.write_text("/"+relative+"\n")
                    commit(root)
                    path.write_bytes(original)
                else:
                    path.unlink()
                    if kind == "directory":
                        path.mkdir()
                    elif kind == "fifo":
                        os.mkfifo(path)
                expected = "symlink" if "symlink" in kind else "untracked" if kind in ("ignored", "untracked") else "non-regular"
                before_identity = identity(root)
                before_index = git(root, "ls-files", "-s", "--", *META)
                tracked = relative in git(root, "ls-files", "--", relative).splitlines()
                assert tracked == (kind not in ("ignored", "untracked"))
                assert before_identity["worktree_state"] == ("clean" if kind in ("symlink", "broken_symlink", "ignored") else "dirty")
                assets = transport(root, contract, entries, work / (kind+str(number)+"-transport"))
                row = {"case": kind, "path": relative, "source": before_identity, "index": before_index,
                       "lstat_type": stat.S_IFMT(path.lstat().st_mode) if path.exists() or path.is_symlink() else "missing",
                       "tracked": tracked, "checks": [], "transports": {role: digest(asset.read_bytes()) for role, asset in assets.items()}}
                for role in ROLES:
                    if kind in ("symlink", "ignored"):
                        old = invoke(baseline, root, cache, "verify", role, assets[role])
                        assert old["exit"] == 0 and not old["timeout"], old
                        row["checks"].append({"route": "baseline_strict", "role": role, "result": old})
                    new = invoke(root / OWNER, root, cache, "verify", role, assets[role])
                    refusal(new, relative, expected)
                    row["checks"].append({"route": "candidate_strict", "role": role, "result": new})
                    direct = invoke(root / OWNER, root, cache, "payload", role)
                    refusal(direct, relative, expected)
                    row["checks"].append({"route": "candidate_payload", "role": role, "result": direct})
                    if kind == "untracked":
                        default = invoke(root / OWNER, root, cache, "verify", role, assets[role], strict=False)
                        refusal(default, relative, expected)
                        row["checks"].append({"route": "candidate_default_verify", "role": role, "result": default})
                for existing in (False, True):
                    output = work / (kind+str(number)+"-output-"+str(existing))
                    if existing:
                        output.mkdir()
                        for role in ROLES:
                            (output / contract["generated_projections"][role]["artifact"]).write_bytes(b"Existing artifact bytes.\n")
                    before = tree(output)
                    for route in ("cli", "direct"):
                        observed = cli(root, "--build", output) if route == "cli" else invoke(root / OWNER, root, cache, "build", target=output)
                        refusal(observed, relative, expected)
                        assert tree(output) == before
                        row["checks"].append({"route": route+"_build", "existing_output": existing, "result": observed,
                                              "output_snapshot_unchanged": True})
                if number == 0 and kind in ("symlink", "ignored", "fifo"):
                    for host in ("codex", "claude"):
                        destination = work / (kind+"-"+host+"-destination")
                        destination.mkdir()
                        (destination / ".implementaudit-isolated-host-root").touch()
                        (destination / "keep.txt").write_text("Independent prior host state.\n")
                        before = tree(destination)
                        result = invoke(root / OWNER, root, cache, "install", host, assets["canonical_plugin"], destination)
                        refusal(result, relative, expected)
                        assert tree(destination) == before
                        row["checks"].append({"route": "direct_plugin_install", "host": host, "result": result,
                                              "destination_snapshot_unchanged": True})
                        standalone = work / (kind+"-"+host+"-standalone")
                        standalone.mkdir()
                        (standalone / "keep.txt").write_text("Independent prior standalone state.\n")
                        before = tree(standalone)
                        option = "--codex-home" if host == "codex" else "--claude-skills-dir"
                        result = run(["bash", root / f"scripts/install-{host}-from-release.sh", "--asset",
                                      assets["standalone_compatibility"], option, standalone], root)
                        refusal(result, relative, expected)
                        assert tree(standalone) == before
                        row["checks"].append({"route": "standalone_install", "host": host, "result": result,
                                              "destination_snapshot_unchanged": True})
                assert identity(root) == before_identity and git(root, "ls-files", "-s", "--", *META) == before_index
                row["source_and_index_unchanged_during_attempts"] = True
                record(row)
                print("observed", kind, relative, flush=True)
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    path.unlink(missing_ok=True)
                path.write_bytes(original)
                ignore.unlink(missing_ok=True)
                if identity(root)["worktree_state"] != "clean":
                    commit(root)

        # A dirty tracked metadata input is admitted, while strictness still matters.
        path = root / META[2]
        original = path.read_bytes()
        path.write_bytes(original+b"\n")
        assert identity(root)["worktree_state"] == "dirty"
        candidate.validate_contract(root)
        dirty_entries = {role: candidate.artifact_payload_entries(root, role, contract) for role in ROLES}
        dirty = transport(root, contract, dirty_entries, work / "dirty-tracked")
        for role in ROLES:
            default = invoke(root / OWNER, root, cache, "verify", role, dirty[role], strict=False)
            strict = invoke(root / OWNER, root, cache, "verify", role, dirty[role])
            assert default["exit"] == 0 and not default["timeout"]
            assert strict["exit"] != 0 and "release/install artifact source binding is dirty" in strict["stderr"]
            record({"case": "tracked_dirty_metadata", "path": META[2], "role": role, "default": default, "strict": strict})
        path.write_bytes(original)

        for number, relative in enumerate(META):
            path = root / relative
            original = path.read_bytes()
            doc = json.loads(original)
            doc["description"] += " Independent mismatched control."
            path.write_text(json.dumps(doc))
            output = work / ("mismatch"+str(number))
            result = cli(root, "--build", output)
            assert result["exit"] != 0 and not result["timeout"] and "content: expected" in result["stderr"]
            assert "required package metadata" not in result["stderr"] and tree(output) is None
            record({"case": "admitted_semantic_mismatch", "path": relative, "result": result, "output_absent": True})
            path.write_bytes(original)

        external_readme = work / "readme.md"
        external_readme.write_text("Unrelated external README.\n")
        (root / "README.md").symlink_to(external_readme)
        commit(root)
        readme_entries = {role: candidate.artifact_payload_entries(root, role, contract) for role in ROLES}
        readme = transport(root, contract, readme_entries, work / "readme")
        for role in ROLES:
            assert all(name != "README.md" for name, _, _ in readme_entries[role])
            result = invoke(root / OWNER, root, cache, "verify", role, readme[role])
            assert result["exit"] == 0 and not result["timeout"]
            record({"case": "unrelated_linked_readme", "role": role, "result": result, "readme_excluded": True})

        nongit = work / "semantic-only"
        shutil.copytree(root, nongit, ignore=shutil.ignore_patterns(".git", "README.md"))
        semantic = cli(nongit)
        shipping_output = work / "nongit-output"
        shipping = cli(nongit, "--build", shipping_output)
        assert semantic["exit"] == 0 and not semantic["timeout"]
        assert shipping["exit"] != 0 and "cannot resolve Git source identity" in shipping["stderr"] and tree(shipping_output) is None
        record({"case": "non_git_semantic_only", "semantic": semantic, "shipping": shipping, "shipping_output_absent": True})

    assert digest((CHECKOUT / OWNER).read_bytes()) == EXPECTED, "frozen builder changed during review"
    RESULT["status"] = "PASS"
    RESULT["completed_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    RESULT["counts"] = {"metadata_path_kind_cases": 28, "baseline_strict_acceptances": 16,
                        "candidate_strict_metadata_refusals": 56, "candidate_payload_refusals": 56,
                        "candidate_build_refusals": 112, "candidate_default_untracked_refusals": 8,
                        "destination_preservation_refusals": 12, "healthy_strict_role_passes": 2,
                        "dirty_default_role_passes": 2, "dirty_strict_role_refusals": 2,
                        "semantic_mismatch_refusals": 4, "nonshipping_link_role_passes": 2,
                        "nongit_semantic_pass": 1, "nongit_shipping_refusal": 1}
    (HERE / "independent-results.json").write_text(json.dumps(RESULT, indent=2)+"\n")
    print(json.dumps({"status": RESULT["status"], "counts": RESULT["counts"]}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        RESULT["status"] = "FAILED_OR_INCOMPLETE"
        RESULT["error"] = repr(error)
        (HERE / "independent-results.json").write_text(json.dumps(RESULT, indent=2)+"\n")
        raise
