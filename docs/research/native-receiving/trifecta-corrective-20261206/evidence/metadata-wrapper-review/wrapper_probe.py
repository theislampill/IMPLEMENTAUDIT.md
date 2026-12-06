#!/usr/bin/env python3
"""Independent old/new actual-wrapper probes; disposable Git source only."""
import datetime
import hashlib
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

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parents[1] / "IMPLEMENTAUDIT.md"
BASE = "61cd36886d3857f9897f15b4b80185257396834f"
OWNER = "scripts/package-contract.py"
WRAPPER = "scripts/build-release-asset.sh"
OLD_SHA = "ff22936cb014647e3ea6884e88de65c6cd97a1d9930171fdae205be300adf708"
NEW_SHA = "af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909"
OWNER_SHA = "8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0"
META = ("package/implementaudit-package.json", ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json")
RESULT = {"status": "IN_PROGRESS", "started_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "scope": "Actual release-wrapper call-order delta; isolated Linux/POSIX real Git; no canonical builds or acceptance",
          "source_base": BASE, "old_wrapper_sha256": OLD_SHA, "candidate_wrapper_sha256": NEW_SHA,
          "candidate_builder_sha256": OWNER_SHA, "observations": []}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save():
    (HERE / "wrapper-results.json").write_text(json.dumps(RESULT, indent=2) + "\n")


def run(args, cwd=None, env=None, timeout=3):
    started = time.monotonic()
    with subprocess.Popen(list(map(str, args)), cwd=cwd, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
            timed_out = True
    return {"exit": proc.returncode, "timeout": timed_out, "stdout": stdout, "stderr": stderr,
            "elapsed_seconds": round(time.monotonic() - started, 4)}


def checked(args, cwd=None):
    result = run(args, cwd)
    assert result["exit"] == 0 and not result["timeout"], (args, result)
    return result["stdout"].strip()


def git(root, *args):
    return checked(["git", "-C", root, *args])


def snapshot(path):
    if not path.exists():
        return None
    rows = [{"path": ".", "mode": path.lstat().st_mode}]
    for item in sorted(path.rglob("*")):
        mode = item.lstat().st_mode
        value = os.readlink(item) if stat.S_ISLNK(mode) else sha(item.read_bytes()) if stat.S_ISREG(mode) else None
        rows.append({"path": item.relative_to(path).as_posix(), "mode": mode, "value": value})
    return rows


def identity(root):
    return {"commit": git(root, "rev-parse", "HEAD"), "tree": git(root, "rev-parse", "HEAD^{tree}"),
            "status": git(root, "status", "--porcelain", "--untracked-files=all"),
            "metadata_index": git(root, "ls-files", "--stage", "--", *META)}


def refusal(result, relative, reason):
    assert not result["timeout"] and result["exit"] != 0, result
    output = result["stdout"] + result["stderr"]
    assert "required package metadata" in output and relative in output and reason in output, result


def exercise(root, work, relative, kind, version, route):
    label = f"{version}-{META.index(relative)}-{kind}-{route}"
    outputs = work / label
    outputs.mkdir()
    requested = outputs / "requested"
    tempbase = outputs / "temp"
    tempbase.mkdir()
    if route == "existing":
        requested.mkdir()
        (requested / "sentinel.txt").write_text("existing output must remain intact\n")
        (requested / "IMPLEMENTAUDIT.plugin.zip").write_bytes(b"old package sentinel\n")
    args = ["bash", "-x", root / WRAPPER, "--check" if route == "check" else requested]
    env = dict(os.environ)
    env["TMPDIR"] = str(tempbase)
    before = {"requested": snapshot(requested), "temp": snapshot(tempbase), "dist": snapshot(root / "dist")}
    source_before = identity(root)
    outcome = run(args, cwd=root, env=env)
    after = {"requested": snapshot(requested), "temp": snapshot(tempbase), "dist": snapshot(root / "dist")}
    source_after = identity(root)
    row = {"wrapper": version, "metadata_path": relative, "kind": kind, "route": route,
           "command": [str(a).replace(str(work), "<fixture>") for a in args],
           "source_before": source_before, "source_after": source_after,
           "before": before, "after": after, "outcome": outcome}
    RESULT["observations"].append(row)
    save()
    assert source_before == source_after, row
    if version == "old":
        if kind == "fifo":
            assert outcome["timeout"], row
            assert "+ bash scripts/check-package-contract.sh" in outcome["stderr"], row
            assert "scripts/package-contract.py --build " not in outcome["stderr"], row
        else:
            refusal(outcome, relative, "symlink" if kind == "symlink" else "untracked")
        if route == "absent":
            assert before["requested"] is None and after["requested"] is not None, row
            assert len(after["requested"]) == 1, row
        else:
            assert route == "check" and kind == "fifo" and len(after["temp"]) == 2, row
    else:
        refusal(outcome, relative, {"symlink": "symlink", "untracked": "untracked", "ignored": "untracked",
                                   "directory": "non-regular", "fifo": "non-regular"}[kind])
        assert before == after, row
        assert "+ bash scripts/check-package-contract.sh" not in outcome["stderr"], row
        assert "scripts/package-contract.py --build " in outcome["stderr"], row
        assert "write-release-checksums.sh" not in outcome["stderr"], row
    print(f"{label}: {'old gap observed' if version == 'old' else 'candidate refusal and unchanged outputs'}", flush=True)


def main():
    old = subprocess.check_output(["git", "-C", str(CHECKOUT), "show", f"{BASE}:{WRAPPER}"])
    new = (CHECKOUT / WRAPPER).read_bytes()
    owner = (CHECKOUT / OWNER).read_bytes()
    assert sha(old) == OLD_SHA and sha(new) == NEW_SHA and sha(owner) == OWNER_SHA
    RESULT["checkout_head_observed"] = git(CHECKOUT, "rev-parse", "HEAD")
    RESULT["source_files"] = [{"path": name, "bytes": len((CHECKOUT/name).read_bytes()),
                               "sha256": sha((CHECKOUT/name).read_bytes())}
                              for name in (WRAPPER, OWNER, "fixtures/package-contract/source_boundary_test.py",
                                           "scripts/check-package-contract.sh", "scripts/write-release-checksums.sh")]
    with tempfile.TemporaryDirectory(prefix="wrapper-fixture-", dir=HERE) as directory:
        work = Path(directory)
        root = work / "repo"
        root.mkdir()
        members = git(CHECKOUT, "ls-files", "--", "skills").splitlines() + list(META) + [
            OWNER, WRAPPER, "scripts/check-package-contract.sh", "scripts/write-release-checksums.sh"]
        for name in members:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CHECKOUT / name, path)
        (root / ".gitignore").write_text("/dist/\n")
        (root / "CHANGELOG.md").write_text("# Independent fixture changelog\nNo withdrawn artifact recorded.\n")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "-c", "user.name=Independent wrapper fixture", "-c", "user.email=review@example.invalid",
            "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", "commit", "-qm", "Wrapper fixture")
        RESULT["healthy_fixture_identity"] = identity(root)
        semantic = run(["bash", root / "scripts/check-package-contract.sh"], cwd=root)
        RESULT["healthy_semantic_control"] = semantic
        assert semantic["exit"] == 0 and not semantic["timeout"], semantic
        dist = root / "dist"
        dist.mkdir()
        for name in ("IMPLEMENTAUDIT.plugin.zip", "IMPLEMENTAUDIT.skill", "CHECKSUMS.txt"):
            (dist/name).write_bytes(("retained existing artifact: " + name + "\n").encode())
        for relative in META:
            for kind in ("symlink", "ignored", "untracked", "directory", "fifo"):
                git(root, "reset", "--hard", "-q", "HEAD")
                path = root / relative
                data = path.read_bytes()
                if kind == "symlink":
                    external = work / ("external-" + str(META.index(relative)))
                    external.write_bytes(data)
                    path.unlink()
                    path.symlink_to(external)
                elif kind in ("ignored", "untracked"):
                    git(root, "rm", "--cached", "--", relative)
                    if kind == "ignored":
                        with (root / ".gitignore").open("a") as handle:
                            handle.write("/" + relative + "\n")
                    assert relative not in git(root, "ls-files", "--", relative).splitlines()
                elif kind == "directory":
                    path.unlink()
                    path.mkdir()
                else:
                    path.unlink()
                    os.mkfifo(path)
                if kind in ("symlink", "ignored", "fifo"):
                    (root/WRAPPER).write_bytes(old)
                    exercise(root, work, relative, kind, "old", "absent")
                    if kind == "fifo":
                        exercise(root, work, relative, kind, "old", "check")
                (root/WRAPPER).write_bytes(new)
                for route in ("absent", "existing", "check"):
                    exercise(root, work, relative, kind, "candidate", route)
                if path.is_symlink() or kind == "fifo":
                    path.unlink()
                elif kind == "directory":
                    path.rmdir()
        RESULT["disposable_fixture_removed_at_exit"] = str(work)
    assert sha((CHECKOUT/WRAPPER).read_bytes()) == NEW_SHA
    assert sha((CHECKOUT/OWNER).read_bytes()) == OWNER_SHA
    RESULT["status"] = "PASS_SUCCESSOR_WRAPPER_WITH_PRESERVED_ORIGINAL_GAP"
    RESULT["finished_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    RESULT["counts"] = {"old_gap_observations": sum(o["wrapper"] == "old" for o in RESULT["observations"]),
                        "candidate_refusals": sum(o["wrapper"] == "candidate" for o in RESULT["observations"])}
    save()
    print(json.dumps({"status": RESULT["status"], "counts": RESULT["counts"]}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        RESULT["status"] = "INDEPENDENT_PROBE_FAILED"
        RESULT["failure_type"] = type(error).__name__
        save()
        raise
