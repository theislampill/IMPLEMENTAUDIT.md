#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if [ -n "${R0035_RELEASE_ALLOCATION_REQUEST:-}" ]; then
  [ "$#" -eq 0 ] || exit 2
  tmp_parent="$("${R0035_RELEASE_ALLOCATION_PYTHON:?}" scripts/qualify-work-graph-verifier.py release-allocation "$R0035_RELEASE_ALLOCATION_REQUEST")"
else
  tmp_parent="$(mktemp -d)"
fi
stray_file="skills/implementaudit/zz-package-parity-stray-test.txt"
trap 'rm -rf "$tmp_parent"; rm -f "$stray_file"' EXIT

fail() {
  printf 'release-asset.test: %s\n' "$*" >&2
  exit 1
}

# This source-only bank also runs on the canonical default route. Its optional
# selector permits bounded changed-subject qualification before the full identity
# population; it neither builds archives nor changes a real publication ref.
run_forward_history_bank() {
  local forward_py
  if command -v python >/dev/null 2>&1; then forward_py=(python)
  elif command -v python3 >/dev/null 2>&1; then forward_py=(python3)
  else forward_py=(py -3); fi
  "${forward_py[@]}" - "$repo_root" "$tmp_parent" <<'PY'
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

source = Path(sys.argv[1]).resolve()
bank = Path(sys.argv[2]).resolve() / "forward-history"
bank.mkdir()
real_git = shutil.which("git")
builder = source / "scripts/build-release-asset.sh"
builder_sha256 = hashlib.sha256(builder.read_bytes()).hexdigest()
test_sha256 = hashlib.sha256((source / "tests/release-asset.test.sh").read_bytes()).hexdigest()
environment = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="")
results = []


def command(argv, cwd=None, env=None, check=True):
    result = subprocess.run([str(x) for x in argv], cwd=cwd, env=env or environment,
                            text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=30)
    if check and result.returncode:
        raise AssertionError((argv, result.returncode, result.stdout, result.stderr))
    return result


def git(root, *args):
    return command([real_git, "-C", root, *args]).stdout.strip()


def commit(root, message):
    git(root, "add", ".")
    git(root, "-c", "commit.gpgsign=false", "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def write_utf8(path, text):
    # Preserve the supplied LF bytes on every host without text-mode newline
    # translation or a dependency on a newer Path.write_text newline argument.
    path.write_bytes(text.encode("utf-8"))


def runtime(root, value):
    write_utf8(root / ".claude-plugin/plugin.json", json.dumps({"version": value}) + "\n")
    write_utf8(root / "skills/implementaudit/SKILL.md",
        '---\nmetadata:\n  version: "' + value + '"\n---\n')


def history(latest="0.3.3", older="0.3.2"):
    return (f"# Changelog\n\n## [v{latest}] - 2026-08-01\n"
            "- Published boundary record.\n\n"
            f"## [v{older}] - 2026-07-18\n- Original publication record.\n")


def seed(name, latest="0.3.3", older="0.3.2", text=None, labels=None, absent=False):
    root = bank / name
    (root / ".claude-plugin").mkdir(parents=True)
    (root / "skills/implementaudit").mkdir(parents=True)
    runtime(root, ".".join(latest.split(".")[:3]))
    if not absent:
        write_utf8(root / "CHANGELOG.md", history(latest, older) if text is None else text)
    write_utf8(root / "payload.txt", "original payload\n")
    git(root, "init", "-q")
    for key, value in (("user.email", "t@example.invalid"), ("user.name", "t"),
                       ("core.autocrlf", "false"), ("gc.auto", "0"), ("tag.gpgsign", "false")):
        git(root, "config", key, value)
    boundary = commit(root, "fixture published boundary")
    for label in (["v" + latest, "v" + older] if labels is None else labels):
        git(root, "tag", label, boundary)
    return root, boundary


def add_heading(text, value):
    first = re.search(r"(?m)^## \[v?[0-9]", text)
    offset = first.start() if first else len(text)
    return (text[:offset] + f"## [v{value}] - 2026-09-01\n"
            "- Prepared new runtime family; no replacement pair.\n\n" + text[offset:])


def prepare(root, value="0.3.4", heading=True):
    runtime(root, value)
    path = root / "CHANGELOG.md"
    if not path.exists():
        write_utf8(path, history())
    if heading:
        write_utf8(path, add_heading(path.read_text(encoding="utf-8"), value))
    write_utf8(root / "payload.txt", "candidate payload\n")
    return commit(root, "fixture forward candidate")


def receive(name, root, previous="0.3.3", marker=None, release="HEAD", env=None):
    result = command(["bash", builder, "--check-release-identity", "forward", previous,
                      release, root], env=env, check=False)
    output = result.stdout + result.stderr
    passed = (result.returncode == 0 and "received source-history boundary" in output
              if marker is None else result.returncode != 0 and marker in output)
    record = dict(case=name, expected="PASS" if marker is None else "REFUSE",
                  exit=result.returncode, matched=passed, stdout=result.stdout.strip(),
                  stderr=result.stderr.strip())
    results.append(record)
    print("forward-history " + json.dumps(record, sort_keys=True), flush=True)


def shim_environment(shim_dir):
    # Only the selected builder child receives this import hook. Native Python
    # on Windows does not execute extensionless shebang files through PATH.
    python_path = str(shim_dir)
    if "PYTHONPATH" in environment:
        python_path += os.pathsep + environment["PYTHONPATH"]
    child = dict(environment, PYTHONPATH=python_path)
    assert child.get("PATH") == environment.get("PATH")
    return child


reuse = "reuses a retained published/history family"
unqualified = "forward publication history is unqualified: "
preservation = "historical publication dateline, record or correction context changed"
for name, latest, older, candidate, marker in (
        ("original-fresh", "0.3.3", "0.3.2", "0.3.4", None),
        ("original-older-reuse", "0.3.3", "0.3.2", "0.3.2", reuse),
        ("independent-fresh", "0.7.2", "0.6.9", "0.7.3", None),
        ("independent-older-reuse", "0.7.2", "0.6.9", "0.6.9", reuse),
        ("latest-reuse", "0.3.3", "0.3.2", "0.3.3", reuse),
        ("leading-zero-reuse", "0.3.3", "0.3.2", "00.03.002", reuse),
        ("numeric-nine-to-ten", "0.3.9", "0.3.2", "0.3.10", None),
        ("nonmonotonic-fresh", "0.3.3", "0.3.2", "0.2.7", None)):
    root, _ = seed(name, latest, older)
    prepare(root, candidate)
    receive(name, root, latest, marker)

root, _ = seed("latest-reuse-false-older-caller")
prepare(root, "0.3.3")
receive(root.name, root, "0.3.2", "published CHANGELOG authority '0.3.3'")
root, _ = seed("fresh-without-new-heading")
prepare(root, heading=False)
receive(root.name, root)

for order in ("heading-first", "runtime-first"):
    root, _ = seed(order)
    if order == "heading-first":
        path = root / "CHANGELOG.md"
        write_utf8(path, add_heading(path.read_text(encoding="utf-8"), "0.3.4"))
        commit(root, "prepare heading independently")
        prepare(root, heading=False)
    else:
        prepare(root, heading=False)
        path = root / "CHANGELOG.md"
        write_utf8(path, add_heading(path.read_text(encoding="utf-8"), "0.3.4"))
        commit(root, "finish heading after runtime")
    receive(order, root)

for shape in ("same-tree-ancestor", "same-tree-merge", "different-tree", "unrelated-same-tree"):
    root, boundary = seed(shape)
    release = prepare(root)
    tree = git(root, "rev-parse", "HEAD^{tree}")
    marker = None
    if shape == "same-tree-ancestor":
        git(root, "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "metadata only")
    elif shape == "same-tree-merge":
        side = git(root, "commit-tree", tree, "-p", boundary, "-m", "independent metadata parent")
        merge = git(root, "commit-tree", tree, "-p", side, "-p", release, "-m", "same-tree metadata merge")
        git(root, "update-ref", "HEAD", merge)
    elif shape == "different-tree":
        write_utf8(root / "payload.txt", "changed after named release commit\n")
        commit(root, "different tree")
        marker = "release identity commit tree must equal current HEAD tree"
    else:
        release = git(root, "commit-tree", tree, "-m", "unrelated same-tree commit")
        marker = "release identity commit must be an ancestor of current HEAD"
    receive(shape, root, marker=marker, release=release)

root, boundary = seed("numeric-zero-alias-reuse", text=history("0.3.3.0", "0.3.2.0"),
                      labels=["v0.3.3.0", "v0.3.2.0"])
prepare(root, "0.3.2")
receive(root.name, root, marker=reuse)
root, boundary = seed("same-target-aliases-fresh")
git(root, "tag", "0.03.003.0", boundary)
prepare(root)
receive(root.name, root, previous="00.03.003")
root, _ = seed("nonzero-fourth-family-reserved", older="0.2.4.5")
prepare(root, "0.2.4")
receive(root.name, root, marker=reuse)
root, _ = seed("withdrawn-history-only-family", older="0.2.6", labels=["v0.3.3"])
prepare(root, "0.2.6")
receive(root.name, root, marker=reuse)
root, _ = seed("nonzero-fourth-predecessor", latest="0.3.3.3")
prepare(root)
receive(root.name, root, marker="nonzero fourth-component predecessor requires the family-aware route")

a, b, c = "a" * 64, "b" * 64, "c" * 64
first_correction = ("## [v0.3.2 correction] - 2026-07-20\n"
                    "Release id 123; tag target " + "1" * 40 + ".\n"
                    f"- `IMPLEMENTAUDIT.skill`: superseded `{a}` (100 bytes) ->\n"
                    f"  superseding `{b}` (101 bytes).\n\n")
second_correction = ("## [v0.3.2 correction] - 2026-07-19\n"
                     "Original publication on 2026-07-18; asset id 456.\n"
                     f"- `IMPLEMENTAUDIT.skill`: superseded `{c}` (99 bytes) ->\n"
                     f"  superseding `{a}` (100 bytes).\n\n")
records = ("# Changelog\n\n## [v0.3.3] - 2026-08-01\n- Published boundary.\n\n"
           + first_correction + second_correction
           + "## [v0.3.2] - 2026-07-18\n- Original public release and its retained context.\n")
for change in ("preserve", "insert-annotation", "drop-duplicate", "reorder-duplicates",
               "delete-pair", "rewrite-pair", "rewrite-date", "rewrite-release-id"):
    root, _ = seed("records-" + change, text=records)
    current = records
    if change == "insert-annotation":
        current = current.replace("Release id 123;", "A later explanatory annotation.\nRelease id 123;")
    elif change == "drop-duplicate":
        current = current.replace(second_correction, "")
    elif change == "reorder-duplicates":
        current = current.replace(first_correction + second_correction, second_correction + first_correction)
    elif change == "delete-pair":
        current = current.replace(f"  superseding `{b}` (101 bytes).\n", "")
    elif change == "rewrite-pair":
        current = current.replace(f"`{b}` (101 bytes)", f"`{b}` (102 bytes)")
    elif change == "rewrite-date":
        current = current.replace("## [v0.3.2] - 2026-07-18", "## [v0.3.2] - 2026-07-17")
    elif change == "rewrite-release-id":
        current = current.replace("Release id 123;", "Release id 124;")
    write_utf8(root / "CHANGELOG.md", current)
    prepare(root)
    marker = (None if change in {"preserve", "insert-annotation"} else
              "historical heading occurrence/order" if change == "drop-duplicate" else preservation)
    receive(root.name, root, marker=marker)

leading_receipt = history().replace("- Published boundary record.",
    f"prepublication candidate\n- `IMPLEMENTAUDIT.skill`: superseded `{a}` (100 bytes) -> superseding `{b}` (101 bytes).")
root, _ = seed("prospective-word-does-not-waive-old-receipt", text=leading_receipt)
write_utf8(root / "CHANGELOG.md", leading_receipt.replace("2026-08-01", "2026-08-02", 1))
prepare(root)
receive(root.name, root, marker=preservation)

# The real retained source/publication dateline transition is a positive input,
# imported as exact bytes into a small fixture rather than rebuilt or published.
tagged_history = command([real_git, "-C", source, "show",
                          "4414d897d40298bc3e0a7778b7ca1b05ca680621:CHANGELOG.md"]).stdout
accepted_history = command([real_git, "-C", source, "show",
                            "1d0c64bf25bd2b01094f64353e06713198288133:CHANGELOG.md"]).stdout
assert hashlib.sha256(tagged_history.encode()).hexdigest() == "5bff2bfe3c69a94dd278187e8316cd17bfbc13a8738fb78a5a373e9e9ef1d8fb"
assert "## [v0.4.0.0] - 2026-08-13" in tagged_history
assert "## [v0.4.0.0] - 2026-08-16" in accepted_history
for change in ("accepted-date-transition", "older-publication-date-rewrite", "old-pair-rewrite"):
    root, _ = seed("actual-history-" + change, latest="0.4.0", text=tagged_history,
                   labels=["v0.4.0.0"])
    current = accepted_history
    if change == "older-publication-date-rewrite":
        old_heading = "## [v0.3.2.0] - 2026-07-18"
        assert current.count(old_heading) == 1
        current = current.replace(old_heading, "## [v0.3.2.0] - 2026-07-17", 1)
    elif change == "old-pair-rewrite":
        old = "bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536"
        assert old in current and old in tagged_history
        current = current.replace(old, "f" * 64, 1)
    write_utf8(root / "CHANGELOG.md", current)
    prepare(root, "0.4.1", heading=False)
    receive(root.name, root, previous="0.4.0",
            marker=None if change == "accepted-date-transition" else preservation)

for defect in ("absent-tags", "unsupported-tag", "noncommit-tag", "unavailable-tag-object",
               "missing-boundary-changelog", "missing-tag-heading", "wrong-first-boundary-heading",
               "malformed-boundary-heading", "malformed-current-heading", "conflicting-alias",
               "incompatible-boundary", "incomparable-tag-tips", "shallow-history"):
    options = {}
    if defect == "absent-tags":
        options["labels"] = []
    elif defect == "missing-boundary-changelog":
        options.update(absent=True, labels=["v0.3.3"])
    elif defect == "wrong-first-boundary-heading":
        options["labels"] = ["v0.3.2"]
    elif defect == "malformed-boundary-heading":
        options["text"] = history() + "\n## [v0.2] - 2026-07-01\n"
    root, boundary = seed(defect, **options)
    prepare(root)
    reason = {
        "absent-tags": "no independently received release tags",
        "unsupported-tag": "unsupported release-shaped tag",
        "noncommit-tag": "required local Git history is unavailable",
        "unavailable-tag-object": "required local Git history is unavailable",
        "missing-boundary-changelog": "required local Git history is unavailable",
        "missing-tag-heading": "boundary CHANGELOG omits a received release-tag identity",
        "wrong-first-boundary-heading": "first boundary heading does not identify its tagged publication",
        "malformed-boundary-heading": "missing or unsupported release headings",
        "malformed-current-heading": "missing or unsupported release headings",
        "conflicting-alias": "conflicting numeric aliases",
        "incompatible-boundary": "publication boundary is not an ancestor",
        "incomparable-tag-tips": "release tags have no unique descendant-most publication boundary",
        "shallow-history": "shallow ancestry cannot establish the publication boundary",
    }[defect]
    if defect == "unsupported-tag":
        git(root, "tag", "v0.3", boundary)
    elif defect == "noncommit-tag":
        git(root, "tag", "v0.2.8", git(root, "rev-parse", "HEAD:payload.txt"))
    elif defect == "unavailable-tag-object":
        write_utf8(root / ".git/refs/tags/v0.2.8", "f" * 40 + "\n")
    elif defect == "missing-tag-heading":
        git(root, "tag", "v0.2.8", boundary)
    elif defect == "malformed-current-heading":
        with (root / "CHANGELOG.md").open("ab") as stream:
            stream.write(b"\n## [v0.2] - 2026-07-01\n")
        commit(root, "unsupported committed heading")
    elif defect == "conflicting-alias":
        git(root, "tag", "0.03.003.0", "HEAD")
    elif defect == "incompatible-boundary":
        tree = git(root, "rev-parse", "HEAD^{tree}")
        future = git(root, "commit-tree", tree, "-p", "HEAD", "-m", "unselected later publication")
        git(root, "tag", "v0.3.5", future)
    elif defect == "incomparable-tag-tips":
        tree = git(root, "rev-parse", "HEAD^{tree}")
        for label in ("v0.3.5", "v0.3.6"):
            side = git(root, "commit-tree", tree, "-p", boundary, "-m", label)
            git(root, "tag", label, side)
    elif defect == "shallow-history":
        write_utf8(root / ".git/shallow", boundary + "\n")
    receive(defect, root, marker=unqualified + reason)

root, boundary = seed("unrelated-tag-namespace")
git(root, "tag", "research/snapshot", boundary)
prepare(root)
receive(root.name, root)
root, _ = seed("unavailable-release-ref")
prepare(root)
receive(root.name, root, release="absent-release-ref", marker="release identity commit does not resolve")
for owner in (".claude-plugin/plugin.json", "skills/implementaudit/SKILL.md", "CHANGELOG.md"):
    root, _ = seed("dirty-owner-" + Path(owner).name)
    prepare(root)
    with (root / owner).open("ab") as stream:
        stream.write(b"\n")
    receive(root.name, root, marker="does not match release commit")

# The initial worktree parse must not decide novelty after a different committed
# owner has passed the equality check. Restore only fixture files at the first
# release-commit resolution, with both a fresh positive and contrary negatives.
for shape, committed, initial, marker in (
        ("committed-reuse", "0.3.2", "0.4.1", reuse),
        ("committed-fresh", "0.4.1", "0.3.2", None),
        ("committed-disagreement", "0.3.4", "0.4.1", "forward committed version owners must agree"),
        ("committed-four-component", "0.3.4.1", "0.4.1", "forward committed version owners must agree")):
    root, _ = seed("runtime-race-" + shape)
    prepare(root, committed, heading=False)
    if shape == "committed-disagreement":
        path = root / "skills/implementaudit/SKILL.md"
        write_utf8(path, path.read_text(encoding="utf-8").replace('version: "0.3.4"', 'version: "0.3.5"'))
        commit(root, "committed runtime-owner disagreement")
    owners = {name: (root / name).read_text(encoding="utf-8") for name in
              (".claude-plugin/plugin.json", "skills/implementaudit/SKILL.md")}
    runtime(root, initial)
    shim_dir = bank / ("git-shim-runtime-" + shape)
    shim_dir.mkdir()
    marker_file = shim_dir / "restored"
    write_utf8(shim_dir / "sitecustomize.py", "\n".join([
        "import subprocess", "from pathlib import Path",
        f"real_git = {real_git!r}", f"root = {str(root)!r}", f"owners = {owners!r}",
        f"marker = Path({str(marker_file)!r})", "original_run = subprocess.run",
        "def fixture_run(*popenargs, **kwargs):",
        "    result = original_run(*popenargs, **kwargs)",
        "    unchanged = (result.args, result.stdout, result.stderr, result.returncode)",
        "    argv = popenargs[0] if popenargs else kwargs.get('args')",
        "    is_git = isinstance(argv, (list, tuple)) and argv and argv[0] in ('git', real_git)",
        "    if (is_git and list(argv[1:]) == ['-C', root, 'rev-parse', '--verify', 'HEAD^{commit}']",
        "            and not marker.exists()):",
        "        for name, text in owners.items(): (Path(root) / name).write_bytes(text.encode('utf-8'))",
        "        marker.write_bytes(b'restored committed owners')",
        "    assert unchanged == (result.args, result.stdout, result.stderr, result.returncode)",
        "    return result",
        "subprocess.run = fixture_run", ""]))
    receive(root.name, root, marker=marker,
            env=shim_environment(shim_dir))
    assert marker_file.exists(), "runtime restoration did not cross the shared owner-check boundary"
    assert all((root / name).read_text(encoding="utf-8") == text for name, text in owners.items())

# The import hook changes only its disposable fixture, after the first actual
# enumeration returns and before its unchanged result reaches the builder.
# Immutable reads must still reach a final full population recheck. The
# no-change control rejects generic hook breakage.
for mutation in ("none", "add", "delete", "retarget", "alias",
                 "restore-current-control", "restore-committed-date-rewrite"):
    root, boundary = seed("snapshot-" + mutation)
    prepare(root)
    restoration = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if mutation == "restore-committed-date-rewrite":
        write_utf8(root / "CHANGELOG.md", restoration.replace(
            "## [v0.3.2] - 2026-07-18", "## [v0.3.2] - 2026-07-17", 1))
        commit(root, "committed old-date rewrite")
    shim_dir = bank / ("git-shim-" + mutation)
    shim_dir.mkdir()
    counter = shim_dir / "enumerations"
    write_utf8(shim_dir / "sitecustomize.py", "\n".join([
        "import subprocess",
        "from pathlib import Path",
        f"real_git = {real_git!r}", f"root = {str(root)!r}",
        f"boundary = {boundary!r}", f"mode = {mutation!r}",
        f"restoration = {restoration!r}",
        f"counter = Path({str(counter)!r})", "original_run = subprocess.run",
        "expected_args = ['--no-replace-objects', '-C', root, 'for-each-ref',",
        "                 '--format=%(refname)%00%(objectname)', 'refs/tags']",
        "def fixture_run(*popenargs, **kwargs):",
        "    result = original_run(*popenargs, **kwargs)",
        "    unchanged = (result.args, result.stdout, result.stderr, result.returncode)",
        "    argv = popenargs[0] if popenargs else kwargs.get('args')",
        "    is_git = isinstance(argv, (list, tuple)) and argv and argv[0] in ('git', real_git)",
        "    if is_git and list(argv[1:]) == expected_args:",
        "        count = int(counter.read_text(encoding='utf-8')) + 1 if counter.exists() else 1",
        "        counter.write_bytes(str(count).encode('utf-8'))",
        "        if count == 1 and result.returncode == 0 and mode != 'none':",
        "            if mode.startswith('restore-'):",
        "                (Path(root) / 'CHANGELOG.md').write_bytes(restoration.encode('utf-8'))",
        "            else:",
        "                changes = {'add': ['tag', 'v0.2.8', boundary],",
        "                           'delete': ['tag', '-d', 'v0.3.2'],",
        "                           'retarget': ['tag', '-f', 'v0.3.2', 'HEAD'],",
        "                           'alias': ['tag', 'v00.03.003.0', boundary]}",
        "                original_run([real_git, '-C', root, *changes[mode]], check=True, stdout=subprocess.DEVNULL)",
        "    assert unchanged == (result.args, result.stdout, result.stderr, result.returncode)",
        "    return result",
        "subprocess.run = fixture_run", ""]))
    marker = (None if mutation in {"none", "restore-current-control"} else preservation
              if mutation == "restore-committed-date-rewrite" else
              "release-tag population changed during qualification")
    receive(root.name, root, env=shim_environment(shim_dir),
            marker=marker)
    expected_enumerations = "1" if mutation == "restore-committed-date-rewrite" else "2"
    if not counter.exists() or counter.read_text(encoding="utf-8") != expected_enumerations:
        raise AssertionError((mutation, "wrong number of exact release-ref enumerations"))

failed = [row["case"] for row in results if not row["matched"]]
assert hashlib.sha256(builder.read_bytes()).hexdigest() == builder_sha256, "builder changed during focused bank"
print("forward-history summary " + json.dumps(dict(cases=len(results), failed=failed,
      scope="DISPOSABLE_SOURCE_HISTORY_CONTROLS_NO_PUBLICATION", builder_sha256=builder_sha256,
      test_sha256=test_sha256), sort_keys=True))
if failed:
    raise SystemExit("forward history discriminators failed: " + ", ".join(failed))
PY
}

run_forward_history_bank
if [ "${1:-}" = "--forward-history-only" ]; then
  [ "$#" -eq 1 ] || fail '--forward-history-only accepts no additional arguments'
  printf 'release-asset.test: forward-history-only ok\n'
  exit 0
fi

if [ "${1:-}" = "--identity-only" ]; then
  canonical_receipt='fixtures/release-identity/current-public-v0.3.3.3.json'
  [ -f "$canonical_receipt" ] \
    || fail 'canonical current-public receipt is absent from the real worktree'
  git show "HEAD^:$canonical_receipt" > "$tmp_parent/parent-current-public-receipt.json" \
    || fail 'canonical current-public receipt is absent from the real first parent'
  git show "HEAD:$canonical_receipt" > "$tmp_parent/head-current-public-receipt.json" \
    || fail 'canonical current-public receipt is absent from the real HEAD'
  cmp -s "$tmp_parent/parent-current-public-receipt.json" "$canonical_receipt" \
    || fail 'canonical current-public receipt differs between first parent and worktree'
  cmp -s "$tmp_parent/head-current-public-receipt.json" "$canonical_receipt" \
    || fail 'canonical current-public receipt differs between HEAD and worktree'
  grep -Fq -- '--check-release-identity' scripts/build-release-asset.sh \
    || fail 'release-identity checker mode is missing'
  grep -Fq -- '--check-stale-artifact' scripts/build-release-asset.sh \
    || fail 'stale-artifact checker mode is missing'
  grep -Fq -- '--check-stale-release-set' scripts/build-release-asset.sh \
    || fail 'dual-artifact stale release-set checker mode is missing'
  a_digest='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  b_digest='bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'

  write_public_receipt() {
    local path="$1" tag="$2" digest="$3" bytes="$4" release_id="$5" asset_id="$6"
    printf '%s\n' \
      '{' \
      '  "schema_version": 1,' \
      '  "kind": "implementaudit-public-release-asset-readback",' \
      "  \"release_tag\": \"$tag\"," \
      "  \"release_id\": $release_id," \
      '  "asset_name": "IMPLEMENTAUDIT.skill",' \
      "  \"asset_id\": $asset_id," \
      "  \"api_bytes\": $bytes," \
      "  \"api_digest\": \"sha256:$digest\"," \
      "  \"download_bytes\": $bytes," \
      "  \"download_sha256\": \"$digest\"" \
      '}' > "$path"
  }

  make_fixture() {
    local root="$1" version="$2" previous_tag="${3:-v0.3.2.0}"
    mkdir -p "$root/.claude-plugin" "$root/skills/implementaudit"
    printf '{"version":"%s"}\n' "$version" > "$root/.claude-plugin/plugin.json"
    printf '%s\n' '---' 'metadata:' "  version: \"$version\"" '---' > "$root/skills/implementaudit/SKILL.md"
    printf '# Changelog\n\n## [%s] - 2026-07-18\n' "$previous_tag" > "$root/CHANGELOG.md"
    printf 'original payload\n' > "$root/payload.txt"
    printf 'original package\n' > "$root/IMPLEMENTAUDIT.skill"
    git -C "$root" init -q
    git -C "$root" config user.email t@example.invalid
    git -C "$root" config user.name t
    git -C "$root" add .
    git -C "$root" -c user.email=t@example.invalid -c user.name=t commit -qm initial
    # The independent history owner is explicit in this disposable source
    # fixture. This tag is not a hosted publication or a real repository tag.
    git -C "$root" tag "$previous_tag"
  }

  make_family_forward_fixture() {
    local root="$1" runtime_version="$2" previous_tag="$3" candidate_tag="$4"
    local site_milestone="${5:-$candidate_tag}"
    local ledger_milestone="${6:-$site_milestone}"
    local ledger_name="${7:-${ledger_milestone}-release-report.md}"
    make_fixture "$root" "$runtime_version" "$previous_tag"
    mkdir -p "$root/docs/portal"
    printf '{"release":{"milestone":"%s","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/%s"}}\n' \
      "$site_milestone" "$ledger_name" > "$root/docs/portal/site.json"
    printf 'changed payload\n' > "$root/payload.txt"
    {
      printf '# Changelog\n\n## [%s] - 2026-08-10\n- Corrective and completion release.\n\n' "$candidate_tag"
      tail -n +3 "$root/CHANGELOG.md"
    } > "$root/CHANGELOG.md.next"
    mv "$root/CHANGELOG.md.next" "$root/CHANGELOG.md"
    git -C "$root" add payload.txt CHANGELOG.md docs/portal/site.json
    git -C "$root" -c user.email=t@example.invalid -c user.name=t commit -qm family-forward
  }

  make_cross_family_forward_fixture() {
    local root="$1" previous_runtime="$2" previous_tag="$3" candidate_runtime="$4" candidate_tag="$5"
    local site_milestone="${6:-$candidate_tag}"
    local ledger_name="${7:-${site_milestone}-release-report.md}"
    make_fixture "$root" "$previous_runtime" "$previous_tag"
    mkdir -p "$root/docs/portal"
    printf '{"version":"%s"}\n' "$candidate_runtime" > "$root/.claude-plugin/plugin.json"
    sed -i "s/version: \"$previous_runtime\"/version: \"$candidate_runtime\"/" \
      "$root/skills/implementaudit/SKILL.md"
    printf '{"release":{"milestone":"%s","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/%s"}}\n' \
      "$site_milestone" "$ledger_name" > "$root/docs/portal/site.json"
    printf 'changed payload\n' > "$root/payload.txt"
    {
      printf '# Changelog\n\n## [%s] - 2026-08-13\n- Atomic public and runtime family transition.\n\n' "$candidate_tag"
      tail -n +3 "$root/CHANGELOG.md"
    } > "$root/CHANGELOG.md.next"
    mv "$root/CHANGELOG.md.next" "$root/CHANGELOG.md"
    git -C "$root" add .claude-plugin/plugin.json skills/implementaudit/SKILL.md \
      payload.txt CHANGELOG.md docs/portal/site.json
    git -C "$root" -c user.email=t@example.invalid -c user.name=t commit -qm cross-family-forward
  }

  make_same_tag_correction_fixture() {
    local root="$1"
    local runtime_version="${2:-0.3.3}"
    local public_tag="${3:-v0.3.3.3}"
    local site_milestone="${4:-$public_tag}"
    local ledger_name="${5:-${site_milestone}-release-report.md}"
    local pair_count="${6:-1}"
    local old_digest='bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536'
    make_fixture "$root" "$runtime_version" v0.3.3.0
    mkdir -p "$root/fixtures/release-identity"
    write_public_receipt "$root/fixtures/release-identity/current-public-v0.3.3.3.json" "$public_tag" \
      "$old_digest" 227995 368332810 509660798
    git -C "$root" add fixtures/release-identity/current-public-v0.3.3.3.json
    git -C "$root" -c user.email=t@example.invalid -c user.name=t \
      commit -qm retain-current-public-receipt
    mkdir -p "$root/docs/portal"
    printf '{"release":{"milestone":"%s","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/%s"}}\n' \
      "$site_milestone" "$ledger_name" > "$root/docs/portal/site.json"
    printf 'corrected package bytes\n' > "$root/IMPLEMENTAUDIT.skill"
    local candidate_digest candidate_bytes
    candidate_digest="$(sha256sum "$root/IMPLEMENTAUDIT.skill" | awk '{print $1}')"
    candidate_bytes="$(wc -c < "$root/IMPLEMENTAUDIT.skill" | tr -d '[:space:]')"
    {
      printf '# Changelog\n\n## [%s] - 2026-08-11\n' "$public_tag"
      for _ in $(seq 1 "$pair_count"); do
        printf '\n- same-tag correction for `%s` `IMPLEMENTAUDIT.skill`: prematurely published `%s` (227,995 bytes) -> final `%s` (%s bytes).\n' \
          "$public_tag" "$old_digest" "$candidate_digest" "$candidate_bytes"
      done
      printf '\n'
      tail -n +3 "$root/CHANGELOG.md"
    } > "$root/CHANGELOG.md.next"
    mv "$root/CHANGELOG.md.next" "$root/CHANGELOG.md"
    git -C "$root" add .
    git -C "$root" -c user.email=t@example.invalid -c user.name=t commit -qm same-tag-correction
  }

  make_same_tag_merge_fixture() {
    local root="$1"
    make_same_tag_correction_fixture "$root"
    local correction_commit base_commit
    correction_commit="$(git -C "$root" rev-parse HEAD)"
    base_commit="$(git -C "$root" rev-parse HEAD^)"
    git -C "$root" switch -q -c main-side "$base_commit"
    printf 'main-side merge marker\n' > "$root/main-side.txt"
    git -C "$root" add main-side.txt
    git -C "$root" commit -qm main-side
    git -C "$root" merge -q --no-ff -m merge-correction "$correction_commit"
  }

  make_repeated_same_tag_correction_fixture() {
    local root="$1" pair_count="${2:-1}"
    local current_digest="${3:-151cb5400d248e3e41a30750ba690d8c46bbe907294ba82a0a5a627536ad563e}"
    local current_bytes="${4:-227999}"
    local history_action="${5:-preserve}" grammar="${6:-current}"
    make_fixture "$root" 0.3.3 v0.3.3.0
    mkdir -p "$root/fixtures/release-identity" "$root/docs/portal"
    cp fixtures/release-identity/current-public-v0.3.3.3.json \
      "$root/fixtures/release-identity/current-public-v0.3.3.3.json"
    printf '%s\n' \
      '{"release":{"milestone":"v0.3.3.3","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/v0.3.3.3-release-report.md"}}' \
      > "$root/docs/portal/site.json"
    {
      printf '# Changelog\n\n## [v0.3.3.3] - 2026-08-11\n\n'
      printf -- '- same-tag correction for `v0.3.3.3` `IMPLEMENTAUDIT.skill`: prematurely published `%s` (227,995 bytes) -> final `%s` (%s bytes).\n\n' \
        'bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536' \
        "$current_digest" "$current_bytes"
      tail -n +3 "$root/CHANGELOG.md"
    } > "$root/CHANGELOG.md.next"
    mv "$root/CHANGELOG.md.next" "$root/CHANGELOG.md"
    git -C "$root" add .
    git -C "$root" commit -qm first-public-correction

    printf 'repeated corrected package bytes\n' > "$root/IMPLEMENTAUDIT.skill"
    local candidate_digest candidate_bytes
    candidate_digest="$(sha256sum "$root/IMPLEMENTAUDIT.skill" | awk '{print $1}')"
    candidate_bytes="$(wc -c < "$root/IMPLEMENTAUDIT.skill" | tr -d '[:space:]')"
    [ "$history_action" = preserve ] || sed -i '/prematurely published/d' "$root/CHANGELOG.md"
    for _ in $(seq 1 "$pair_count"); do
      if [ "$grammar" = historical ]; then
        printf '\n- same-tag correction for `v0.3.3.3` `IMPLEMENTAUDIT.skill`: prematurely published `%s` (%s bytes) -> final `%s` (%s bytes).\n' \
          "$current_digest" "$current_bytes" "$candidate_digest" "$candidate_bytes" >> "$root/CHANGELOG.md"
      else
        printf '\n- same-tag correction for `v0.3.3.3` `IMPLEMENTAUDIT.skill`: current public `%s` (%s bytes) -> candidate `%s` (%s bytes).\n' \
          "$current_digest" "$current_bytes" "$candidate_digest" "$candidate_bytes" >> "$root/CHANGELOG.md"
      fi
    done
    git -C "$root" add IMPLEMENTAUDIT.skill CHANGELOG.md
    git -C "$root" commit -qm repeated-same-tag-correction
  }

  same_tag_correction="$tmp_parent/same-tag-correction"
  make_same_tag_correction_fixture "$same_tag_correction"
  bash scripts/build-release-asset.sh --check-release-identity \
    same-tag-correction v0.3.3.3 "$same_tag_correction/fixtures/release-identity/current-public-v0.3.3.3.json" \
    HEAD "$same_tag_correction" >/dev/null \
    || fail 'valid v0.3.3.3 same-tag correction was rejected'

  same_tag_merge="$tmp_parent/same-tag-merge"
  make_same_tag_merge_fixture "$same_tag_merge"
  bash scripts/build-release-asset.sh --check-release-identity \
    same-tag-correction v0.3.3.3 "$same_tag_merge/fixtures/release-identity/current-public-v0.3.3.3.json" \
    HEAD "$same_tag_merge" >/dev/null \
    || fail 'valid same-tag correction merged through a pull request was rejected'

  repeated_same_tag="$tmp_parent/repeated-same-tag"
  make_repeated_same_tag_correction_fixture "$repeated_same_tag"
  bash scripts/build-release-asset.sh --check-release-identity \
    same-tag-correction v0.3.3.3 "$repeated_same_tag/fixtures/release-identity/current-public-v0.3.3.3.json" \
    HEAD "$repeated_same_tag" >/dev/null \
    || fail 'valid repeated v0.3.3.3 correction bound to current public receipt was rejected'
  [ "$(grep -c 'same-tag correction for `v0.3.3.3`' "$repeated_same_tag/CHANGELOG.md")" -eq 2 ] \
    || fail 'repeated correction did not preserve the earlier same-tag pair as chronology'

  repeated_deleted_history="$tmp_parent/repeated-deleted-history"
  make_repeated_same_tag_correction_fixture "$repeated_deleted_history" 1 \
    151cb5400d248e3e41a30750ba690d8c46bbe907294ba82a0a5a627536ad563e 227999 delete

  repeated_fake_receipt="$tmp_parent/repeated-fake-receipt"
  make_repeated_same_tag_correction_fixture "$repeated_fake_receipt" 1 "$a_digest" 123
  write_public_receipt "$repeated_fake_receipt/untracked-self-authored-receipt.json" \
    v0.3.3.3 "$a_digest" 123 1 1

  repeated_historical_grammar="$tmp_parent/repeated-historical-grammar"
  make_repeated_same_tag_correction_fixture "$repeated_historical_grammar" 1 \
    151cb5400d248e3e41a30750ba690d8c46bbe907294ba82a0a5a627536ad563e 227999 preserve historical

  accepted_heldouts=()
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_deleted_history/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_deleted_history" >/dev/null 2>&1; then
    accepted_heldouts+=(deleted-history)
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_fake_receipt/untracked-self-authored-receipt.json" \
      HEAD "$repeated_fake_receipt" >/dev/null 2>&1; then
    accepted_heldouts+=(untracked-self-authored-receipt)
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_historical_grammar/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_historical_grammar" >/dev/null 2>&1; then
    accepted_heldouts+=(repeated-historical-grammar)
  fi
  [ "${#accepted_heldouts[@]}" -eq 0 ] \
    || fail "same-tag correction accepted held-outs: ${accepted_heldouts[*]}"

  repeated_stale_receipt="$tmp_parent/repeated-stale-receipt"
  make_repeated_same_tag_correction_fixture "$repeated_stale_receipt"
  sed -i \
    -e 's/151cb5400d248e3e41a30750ba690d8c46bbe907294ba82a0a5a627536ad563e/bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536/g' \
    -e 's/227999/227995/g' \
    "$repeated_stale_receipt/fixtures/release-identity/current-public-v0.3.3.3.json"
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_stale_receipt/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_stale_receipt" >/dev/null 2>&1; then
    fail 'repeated correction accepted a stale first-publication receipt as the current preimage'
  fi

  repeated_disagreeing_receipt="$tmp_parent/repeated-disagreeing-receipt"
  make_repeated_same_tag_correction_fixture "$repeated_disagreeing_receipt"
  sed -i \
    's/"download_sha256": "[0-9a-f]*"/"download_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"/' \
    "$repeated_disagreeing_receipt/fixtures/release-identity/current-public-v0.3.3.3.json"
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_disagreeing_receipt/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_disagreeing_receipt" >/dev/null 2>&1; then
    fail 'repeated correction accepted disagreeing API and download readbacks'
  fi

  repeated_wrong_tag_receipt="$tmp_parent/repeated-wrong-tag-receipt"
  make_repeated_same_tag_correction_fixture "$repeated_wrong_tag_receipt"
  sed -i 's/"release_tag": "v0.3.3.3"/"release_tag": "v0.3.3.2"/' \
    "$repeated_wrong_tag_receipt/fixtures/release-identity/current-public-v0.3.3.3.json"
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_wrong_tag_receipt/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_wrong_tag_receipt" >/dev/null 2>&1; then
    fail 'repeated correction accepted a current-public receipt for another tag'
  fi

  repeated_missing_pair="$tmp_parent/repeated-missing-pair"
  make_repeated_same_tag_correction_fixture "$repeated_missing_pair"
  sed -i '/current public/d' "$repeated_missing_pair/CHANGELOG.md"
  git -C "$repeated_missing_pair" add CHANGELOG.md
  git -C "$repeated_missing_pair" commit -qm repeated-missing-pair
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_missing_pair/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_missing_pair" >/dev/null 2>&1; then
    fail 'repeated correction accepted a release commit without a new current-to-candidate pair'
  fi

  repeated_duplicate_pair="$tmp_parent/repeated-duplicate-pair"
  make_repeated_same_tag_correction_fixture "$repeated_duplicate_pair" 2
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_duplicate_pair/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_duplicate_pair" >/dev/null 2>&1; then
    fail 'repeated correction accepted duplicate current-to-candidate pairs'
  fi

  repeated_unchanged_digest="$tmp_parent/repeated-unchanged-digest"
  make_repeated_same_tag_correction_fixture "$repeated_unchanged_digest"
  sed -i -E \
    '/current public/s/(candidate `)[0-9a-f]{64}/\1151cb5400d248e3e41a30750ba690d8c46bbe907294ba82a0a5a627536ad563e/' \
    "$repeated_unchanged_digest/CHANGELOG.md"
  git -C "$repeated_unchanged_digest" add CHANGELOG.md
  git -C "$repeated_unchanged_digest" commit -qm repeated-unchanged-digest
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_unchanged_digest/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_unchanged_digest" >/dev/null 2>&1; then
    fail 'repeated correction accepted an unchanged current-public digest'
  fi

  repeated_wrong_candidate="$tmp_parent/repeated-wrong-candidate"
  make_repeated_same_tag_correction_fixture "$repeated_wrong_candidate"
  sed -i -E \
    '/current public/s/(candidate `)[0-9a-f]{64}/\1bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/' \
    "$repeated_wrong_candidate/CHANGELOG.md"
  git -C "$repeated_wrong_candidate" add CHANGELOG.md
  git -C "$repeated_wrong_candidate" commit -qm repeated-wrong-candidate
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_wrong_candidate/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_wrong_candidate" >/dev/null 2>&1; then
    fail 'repeated correction accepted a candidate digest that does not match the asset'
  fi

  repeated_wrong_candidate_bytes="$tmp_parent/repeated-wrong-candidate-bytes"
  make_repeated_same_tag_correction_fixture "$repeated_wrong_candidate_bytes"
  sed -i -E '/current public/s/(candidate `[^`]+` \()[0-9,]+/\1999/' \
    "$repeated_wrong_candidate_bytes/CHANGELOG.md"
  git -C "$repeated_wrong_candidate_bytes" add CHANGELOG.md
  git -C "$repeated_wrong_candidate_bytes" commit -qm repeated-wrong-candidate-bytes
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_wrong_candidate_bytes/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_wrong_candidate_bytes" >/dev/null 2>&1; then
    fail 'repeated correction accepted candidate bytes that do not match the asset'
  fi

  repeated_dirty_owner="$tmp_parent/repeated-dirty-owner"
  make_repeated_same_tag_correction_fixture "$repeated_dirty_owner"
  printf '\n' >> "$repeated_dirty_owner/docs/portal/site.json"
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_dirty_owner/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$repeated_dirty_owner" >/dev/null 2>&1; then
    fail 'repeated correction accepted a dirty release identity owner'
  fi

  repeated_non_head="$tmp_parent/repeated-non-head"
  make_repeated_same_tag_correction_fixture "$repeated_non_head"
  repeated_release_commit="$(git -C "$repeated_non_head" rev-parse HEAD)"
  printf 'later repeated tree\n' >> "$repeated_non_head/payload.txt"
  git -C "$repeated_non_head" add payload.txt
  git -C "$repeated_non_head" commit -qm repeated-later-tree
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$repeated_non_head/fixtures/release-identity/current-public-v0.3.3.3.json" \
      "$repeated_release_commit" "$repeated_non_head" >/dev/null 2>&1; then
    fail 'repeated correction accepted a non-HEAD release commit/tree'
  fi

  if bash scripts/build-release-asset.sh --check-release-identity \
      forward 0.3.3.3 HEAD "$repeated_same_tag" >/dev/null 2>&1; then
    fail 'forward substituted for a repeated same-tag correction'
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.3 HEAD "$repeated_same_tag" >/dev/null 2>&1; then
    fail 'republish substituted for a repeated same-tag correction'
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$repeated_same_tag" >/dev/null 2>&1; then
    fail 'family-forward substituted for a repeated same-tag correction'
  fi

  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.2 "$same_tag_correction/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_correction" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a different public tag'
  fi

  same_tag_missing_pair="$tmp_parent/same-tag-missing-pair"
  make_same_tag_correction_fixture "$same_tag_missing_pair"
  sed -i '/same-tag correction for/d' "$same_tag_missing_pair/CHANGELOG.md"
  git -C "$same_tag_missing_pair" add CHANGELOG.md
  git -C "$same_tag_missing_pair" commit -qm remove-pair
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_missing_pair/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_missing_pair" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a commit without the replacement pair'
  fi

  same_tag_duplicate_pair="$tmp_parent/same-tag-duplicate-pair"
  make_same_tag_correction_fixture "$same_tag_duplicate_pair" \
    0.3.3 v0.3.3.3 v0.3.3.3 v0.3.3.3-release-report.md 2
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_duplicate_pair/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_duplicate_pair" >/dev/null 2>&1; then
    fail 'same-tag correction accepted duplicate replacement pairs'
  fi

  same_tag_unchanged_digest="$tmp_parent/same-tag-unchanged-digest"
  make_same_tag_correction_fixture "$same_tag_unchanged_digest"
  sed -i -E \
    's/(-> final `)[0-9a-f]{64}(`)/\1bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536\2/' \
    "$same_tag_unchanged_digest/CHANGELOG.md"
  git -C "$same_tag_unchanged_digest" add CHANGELOG.md
  git -C "$same_tag_unchanged_digest" commit -qm unchanged-digest
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_unchanged_digest/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_unchanged_digest" >/dev/null 2>&1; then
    fail 'same-tag correction accepted an unchanged package digest'
  fi

  same_tag_wrong_old_digest="$tmp_parent/same-tag-wrong-old-digest"
  make_same_tag_correction_fixture "$same_tag_wrong_old_digest"
  sed -i \
    's/bfe323853fcb814530c9f58e078ef09d4e930419d99005af26c9135f936e3536/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/' \
    "$same_tag_wrong_old_digest/CHANGELOG.md"
  git -C "$same_tag_wrong_old_digest" add CHANGELOG.md
  git -C "$same_tag_wrong_old_digest" commit -qm wrong-old-digest
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_old_digest/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_old_digest" >/dev/null 2>&1; then
    fail 'same-tag correction accepted the wrong premature package digest'
  fi

  same_tag_wrong_old_bytes="$tmp_parent/same-tag-wrong-old-bytes"
  make_same_tag_correction_fixture "$same_tag_wrong_old_bytes"
  sed -i 's/(227,995 bytes)/(227,994 bytes)/' "$same_tag_wrong_old_bytes/CHANGELOG.md"
  git -C "$same_tag_wrong_old_bytes" add CHANGELOG.md
  git -C "$same_tag_wrong_old_bytes" commit -qm wrong-old-bytes
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_old_bytes/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_old_bytes" >/dev/null 2>&1; then
    fail 'same-tag correction accepted the wrong premature package byte count'
  fi

  same_tag_wrong_new_digest="$tmp_parent/same-tag-wrong-new-digest"
  make_same_tag_correction_fixture "$same_tag_wrong_new_digest"
  sed -i -E \
    's/(-> final `)[0-9a-f]{64}(`)/\1bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\2/' \
    "$same_tag_wrong_new_digest/CHANGELOG.md"
  git -C "$same_tag_wrong_new_digest" add CHANGELOG.md
  git -C "$same_tag_wrong_new_digest" commit -qm wrong-new-digest
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_new_digest/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_new_digest" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a replacement digest that does not match the candidate'
  fi

  same_tag_wrong_new_bytes="$tmp_parent/same-tag-wrong-new-bytes"
  make_same_tag_correction_fixture "$same_tag_wrong_new_bytes"
  sed -i -E 's/(-> final `[^`]+` \()[0-9,]+( bytes\))/\1999\2/' \
    "$same_tag_wrong_new_bytes/CHANGELOG.md"
  git -C "$same_tag_wrong_new_bytes" add CHANGELOG.md
  git -C "$same_tag_wrong_new_bytes" commit -qm wrong-new-bytes
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_new_bytes/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_new_bytes" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a replacement byte count that does not match the candidate'
  fi

  for dirty_owner in \
      .claude-plugin/plugin.json \
      skills/implementaudit/SKILL.md \
      CHANGELOG.md \
      docs/portal/site.json; do
    owner_slug="$(printf '%s' "$dirty_owner" | tr '/.' '--')"
    dirty_owner_root="$tmp_parent/same-tag-dirty-owner-$owner_slug"
    make_same_tag_correction_fixture "$dirty_owner_root"
    printf '\n' >> "$dirty_owner_root/$dirty_owner"
    if bash scripts/build-release-asset.sh --check-release-identity \
        same-tag-correction v0.3.3.3 "$dirty_owner_root/fixtures/release-identity/current-public-v0.3.3.3.json" \
        HEAD "$dirty_owner_root" >/dev/null 2>&1; then
      fail "same-tag correction accepted dirty release identity owner $dirty_owner"
    fi
  done

  same_tag_wrong_portal="$tmp_parent/same-tag-wrong-portal"
  make_same_tag_correction_fixture "$same_tag_wrong_portal" 0.3.3 v0.3.3.3 v0.3.3.2
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_portal/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_portal" >/dev/null 2>&1; then
    fail 'same-tag correction accepted the wrong portal milestone'
  fi

  same_tag_wrong_ledger="$tmp_parent/same-tag-wrong-ledger"
  make_same_tag_correction_fixture "$same_tag_wrong_ledger" 0.3.3 v0.3.3.3 v0.3.3.3 v0.3.3.2-release-report.md
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_ledger/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_ledger" >/dev/null 2>&1; then
    fail 'same-tag correction accepted the wrong release ledger'
  fi

  same_tag_wrong_runtime="$tmp_parent/same-tag-wrong-runtime"
  make_same_tag_correction_fixture "$same_tag_wrong_runtime" 0.3.2
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_wrong_runtime/fixtures/release-identity/current-public-v0.3.3.3.json" \
      HEAD "$same_tag_wrong_runtime" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a runtime outside 0.3.3'
  fi

  same_tag_non_head="$tmp_parent/same-tag-non-head"
  make_same_tag_correction_fixture "$same_tag_non_head"
  same_tag_release_commit="$(git -C "$same_tag_non_head" rev-parse HEAD)"
  printf 'later tree\n' >> "$same_tag_non_head/payload.txt"
  git -C "$same_tag_non_head" add payload.txt
  git -C "$same_tag_non_head" commit -qm later-tree
  if bash scripts/build-release-asset.sh --check-release-identity \
      same-tag-correction v0.3.3.3 "$same_tag_non_head/fixtures/release-identity/current-public-v0.3.3.3.json" \
      "$same_tag_release_commit" "$same_tag_non_head" >/dev/null 2>&1; then
    fail 'same-tag correction accepted a non-HEAD release commit/tree'
  fi

  # Enumerate every accepted prospective mode against the correction fixture:
  # same-tag-correction passes above; every ordinary mode must reject it.
  if bash scripts/build-release-asset.sh --check-release-identity \
      forward 0.3.3.3 HEAD "$same_tag_correction" >/dev/null 2>&1; then
    fail 'forward accepted a four-component public tag as a prior runtime version and substituted for same-tag correction'
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.3 HEAD "$same_tag_correction" >/dev/null 2>&1; then
    fail 'ordinary republish substituted for same-tag correction'
  fi
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$same_tag_correction" >/dev/null 2>&1; then
    fail 'real-shape family-forward substituted for same-tag correction without enforcing its asset pair'
  fi
  verify_same_tag_output="$(bash scripts/verify-package.sh \
    --release-identity same-tag-correction 2>&1 || true)"
  case "$verify_same_tag_output" in
    *"--release-identity same-tag-correction requires <public-tag> <current-public-receipt> <release-commit>"*) : ;;
    *) fail 'verify-package.sh did not expose same-tag-correction identity mode' ;;
  esac

  no_record="$tmp_parent/republish-no-record"
  make_fixture "$no_record" 0.3.2
  printf 'changed payload\n' > "$no_record/payload.txt"
  printf 'changed package\n' > "$no_record/IMPLEMENTAUDIT.skill"
  git -C "$no_record" add payload.txt IMPLEMENTAUDIT.skill
  git -C "$no_record" -c user.email=t@example.invalid -c user.name=t commit -qm republish
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.2 HEAD "$no_record" >/dev/null 2>&1; then
    fail 'same-version republication without a digest pair was accepted'
  fi

  fabricated="$tmp_parent/republish-fabricated-pair"
  make_fixture "$fabricated" 0.3.2
  printf 'changed payload\n' > "$fabricated/payload.txt"
  printf 'real package bytes\n' > "$fabricated/IMPLEMENTAUDIT.skill"
  printf '\n## [v0.3.2.0 corrected re-release] - 2026-08-04\n- `IMPLEMENTAUDIT.skill`: superseded `%s` (1 byte) -> superseding `%s` (888 bytes).\n' \
    "$a_digest" "$b_digest" >> "$fabricated/CHANGELOG.md"
  git -C "$fabricated" add .
  git -C "$fabricated" commit -qm republish
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.2 HEAD "$fabricated" >/dev/null 2>&1; then
    fail 'fabricated package digest and byte count were accepted'
  fi

  preexisting="$tmp_parent/republish-preexisting-pair"
  make_fixture "$preexisting" 0.3.2
  printf '\n- `IMPLEMENTAUDIT.skill`: superseded `%s` (1 byte) -> superseding `%s` (2 bytes).\n' \
    "$a_digest" "$b_digest" >> "$preexisting/CHANGELOG.md"
  git -C "$preexisting" add CHANGELOG.md
  git -C "$preexisting" -c user.email=t@example.invalid -c user.name=t commit -qm record
  printf 'changed payload\n' > "$preexisting/payload.txt"
  git -C "$preexisting" add payload.txt
  git -C "$preexisting" -c user.email=t@example.invalid -c user.name=t commit -qm republish
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.2 HEAD "$preexisting" >/dev/null 2>&1; then
    fail 'digest pair from an earlier commit was accepted for republication'
  fi

  with_pair="$tmp_parent/republish-with-pair"
  make_fixture "$with_pair" 0.3.2
  printf 'changed payload\n' > "$with_pair/payload.txt"
  printf 'changed package\n' > "$with_pair/IMPLEMENTAUDIT.skill"
  candidate_digest="$(sha256sum "$with_pair/IMPLEMENTAUDIT.skill" | awk '{print $1}')"
  candidate_bytes="$(wc -c < "$with_pair/IMPLEMENTAUDIT.skill" | tr -d '[:space:]')"
  printf '\n## [v0.3.2.0 corrected re-release] - 2026-08-04\n- `IMPLEMENTAUDIT.skill`: superseded `%s` (1 byte) -> superseding `%s` (%s bytes).\n' \
    "$a_digest" "$candidate_digest" "$candidate_bytes" >> "$with_pair/CHANGELOG.md"
  git -C "$with_pair" add payload.txt IMPLEMENTAUDIT.skill CHANGELOG.md
  git -C "$with_pair" -c user.email=t@example.invalid -c user.name=t commit -qm republish
  bash scripts/build-release-asset.sh --check-release-identity \
    republish 0.3.2 HEAD "$with_pair" >/dev/null \
    || fail 'same-version republication with a same-commit digest pair was rejected'

  cross_artifact="$tmp_parent/republish-cross-artifact"
  make_fixture "$cross_artifact" 0.3.2
  printf 'changed package\n' > "$cross_artifact/IMPLEMENTAUDIT.skill"
  cross_digest="$(sha256sum "$cross_artifact/IMPLEMENTAUDIT.skill" | awk '{print $1}')"
  cross_bytes="$(wc -c < "$cross_artifact/IMPLEMENTAUDIT.skill" | tr -d '[:space:]')"
  printf '\n## [v0.3.2.0 corrected re-release] - 2026-08-04\n- `CHECKSUMS.txt`: IMPLEMENTAUDIT.skill superseded `%s` (1 byte) -> superseding `%s` (%s bytes).\n' \
    "$a_digest" "$cross_digest" "$cross_bytes" >> "$cross_artifact/CHANGELOG.md"
  git -C "$cross_artifact" add .
  git -C "$cross_artifact" commit -qm republish
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.2 HEAD "$cross_artifact" >/dev/null 2>&1; then
    fail 'digest pair for another artifact was accepted as IMPLEMENTAUDIT.skill identity'
  fi

  same_tree="$(git -C "$with_pair" write-tree)"
  orphan="$(printf 'unrelated same-tree record\n' | git -C "$with_pair" commit-tree "$same_tree")"
  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.2 "$orphan" "$with_pair" >/dev/null 2>&1; then
    fail 'unrelated same-tree commit was accepted as release authority'
  fi

  forward="$tmp_parent/normal-version-bump"
  make_fixture "$forward" 0.3.2
  printf '{"version":"0.3.3"}\n' > "$forward/.claude-plugin/plugin.json"
  sed -i 's/version: "0.3.2"/version: "0.3.3"/' "$forward/skills/implementaudit/SKILL.md"
  printf 'changed payload\n' > "$forward/payload.txt"
  git -C "$forward" add .
  git -C "$forward" -c user.email=t@example.invalid -c user.name=t commit -qm forward
  bash scripts/build-release-asset.sh --check-release-identity \
    forward 0.3.2 HEAD "$forward" >/dev/null \
    || fail 'normal forward version bump gained a digest-pair obligation'
  if bash scripts/build-release-asset.sh --check-release-identity \
      forward 0.2.0 HEAD "$forward" >/dev/null 2>&1; then
    fail 'caller-supplied non-current previous version bypassed CHANGELOG authority'
  fi

  family_forward="$tmp_parent/family-forward"
  make_family_forward_fixture "$family_forward" 0.3.3 v0.3.3.0 v0.3.3.3
  bash scripts/build-release-asset.sh --check-release-identity \
    family-forward v0.3.3.0 v0.3.3.3 HEAD "$family_forward" >/dev/null \
    || fail 'valid v0.3.3.3 public identity for runtime 0.3.3 was rejected'

  cross_family_forward="$tmp_parent/cross-family-forward"
  make_cross_family_forward_fixture \
    "$cross_family_forward" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0
  bash scripts/build-release-asset.sh --check-release-identity \
    cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_forward" >/dev/null \
    || fail 'valid v0.3.3.3/0.3.3 to v0.4.0.0/0.4.0 transition was rejected'

  cross_family_stale_previous="$tmp_parent/cross-family-stale-previous"
  make_cross_family_forward_fixture \
    "$cross_family_stale_previous" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.2 v0.4.0.0 HEAD "$cross_family_stale_previous" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted a stale predecessor public tag'
  fi

  cross_family_wrong_previous_runtime="$tmp_parent/cross-family-wrong-previous-runtime"
  make_cross_family_forward_fixture \
    "$cross_family_wrong_previous_runtime" 0.3.2 v0.3.3.3 0.4.0 v0.4.0.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_wrong_previous_runtime" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted predecessor runtime 0.3.2 for v0.3.3.3'
  fi

  cross_family_wrong_candidate_runtime="$tmp_parent/cross-family-wrong-candidate-runtime"
  make_cross_family_forward_fixture \
    "$cross_family_wrong_candidate_runtime" 0.3.3 v0.3.3.3 0.4.1 v0.4.0.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_wrong_candidate_runtime" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted candidate runtime 0.4.1 for v0.4.0.0'
  fi

  cross_family_wrong_portal="$tmp_parent/cross-family-wrong-portal"
  make_cross_family_forward_fixture \
    "$cross_family_wrong_portal" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0 v0.4.0.1
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_wrong_portal" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted a candidate tag different from the portal milestone'
  fi

  cross_family_wrong_ledger="$tmp_parent/cross-family-wrong-ledger"
  make_cross_family_forward_fixture \
    "$cross_family_wrong_ledger" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0 v0.4.0.0 v0.3.3.3-release-report.md
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_wrong_ledger" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted the predecessor release ledger'
  fi

  cross_family_history_rewrite="$tmp_parent/cross-family-history-rewrite"
  make_cross_family_forward_fixture \
    "$cross_family_history_rewrite" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0
  sed -i '/## \[v0.3.3.3\]/,$d' "$cross_family_history_rewrite/CHANGELOG.md"
  git -C "$cross_family_history_rewrite" add CHANGELOG.md
  git -C "$cross_family_history_rewrite" commit -qm rewrite-history
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$cross_family_history_rewrite" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted removal of predecessor CHANGELOG authority'
  fi

  cross_family_backward="$tmp_parent/cross-family-backward"
  make_cross_family_forward_fixture \
    "$cross_family_backward" 0.4.0 v0.4.0.3 0.3.9 v0.3.9.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.4.0.3 v0.3.9.0 HEAD "$cross_family_backward" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted a backward runtime-family transition'
  fi

  for dirty_owner in \
      .claude-plugin/plugin.json \
      skills/implementaudit/SKILL.md \
      CHANGELOG.md \
      docs/portal/site.json; do
    owner_slug="$(printf '%s' "$dirty_owner" | tr '/.' '--')"
    dirty_owner_root="$tmp_parent/cross-family-dirty-owner-$owner_slug"
    make_cross_family_forward_fixture \
      "$dirty_owner_root" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0
    printf '\n' >> "$dirty_owner_root/$dirty_owner"
    if bash scripts/build-release-asset.sh --check-release-identity \
        cross-family-forward v0.3.3.3 v0.4.0.0 HEAD "$dirty_owner_root" >/dev/null 2>&1; then
      fail "cross-family-forward accepted dirty release identity owner $dirty_owner"
    fi
  done

  cross_family_commit="$(git -C "$cross_family_forward" rev-parse HEAD)"
  printf 'moved head\n' >> "$cross_family_forward/payload.txt"
  git -C "$cross_family_forward" add payload.txt
  git -C "$cross_family_forward" commit -qm moved-head
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 "$cross_family_commit" "$cross_family_forward" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted a candidate commit after HEAD moved'
  fi

  cross_family_same_tree_head="$tmp_parent/cross-family-same-tree-head"
  make_cross_family_forward_fixture \
    "$cross_family_same_tree_head" 0.3.3 v0.3.3.3 0.4.0 v0.4.0.0
  cross_family_same_tree_commit="$(git -C "$cross_family_same_tree_head" rev-parse HEAD)"
  git -C "$cross_family_same_tree_head" \
    -c user.email=t@example.invalid -c user.name=t commit --allow-empty -qm moved-head-same-tree
  if bash scripts/build-release-asset.sh --check-release-identity \
      cross-family-forward v0.3.3.3 v0.4.0.0 "$cross_family_same_tree_commit" \
      "$cross_family_same_tree_head" >/dev/null 2>&1; then
    fail 'cross-family-forward accepted a named release commit after HEAD moved to an empty same-tree commit'
  fi

  dirty_candidate_owners="$tmp_parent/family-forward-dirty-candidate-owners"
  make_fixture "$dirty_candidate_owners" 0.3.3 v0.3.3.0
  printf '\n' >> "$dirty_candidate_owners/.claude-plugin/plugin.json"
  printf '\n' >> "$dirty_candidate_owners/skills/implementaudit/SKILL.md"
  mkdir -p "$dirty_candidate_owners/docs/portal"
  printf '{"release":{"milestone":"v0.3.3.3","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/v0.3.3.3-release-report.md"}}\n' \
    > "$dirty_candidate_owners/docs/portal/site.json"
  {
    printf '# Changelog\n\n## [v0.3.3.3] - 2026-08-10\n- Corrective and completion release.\n\n'
    tail -n +3 "$dirty_candidate_owners/CHANGELOG.md"
  } > "$dirty_candidate_owners/CHANGELOG.md.next"
  mv "$dirty_candidate_owners/CHANGELOG.md.next" "$dirty_candidate_owners/CHANGELOG.md"
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$dirty_candidate_owners" >/dev/null 2>&1; then
    fail 'family-forward accepted dirty candidate owners absent from the v0.3.3.0 release commit'
  fi

  for dirty_owner in \
      .claude-plugin/plugin.json \
      skills/implementaudit/SKILL.md \
      CHANGELOG.md \
      docs/portal/site.json; do
    owner_slug="$(printf '%s' "$dirty_owner" | tr '/.' '--')"
    dirty_owner_root="$tmp_parent/family-forward-dirty-owner-$owner_slug"
    make_family_forward_fixture "$dirty_owner_root" 0.3.3 v0.3.3.0 v0.3.3.3
    printf '\n' >> "$dirty_owner_root/$dirty_owner"
    if bash scripts/build-release-asset.sh --check-release-identity \
        family-forward v0.3.3.0 v0.3.3.3 HEAD "$dirty_owner_root" >/dev/null 2>&1; then
      fail "family-forward accepted dirty release identity owner $dirty_owner"
    fi
  done

  backward_9_to_3="$tmp_parent/family-forward-backward-9-to-3"
  make_family_forward_fixture "$backward_9_to_3" 0.3.3 v0.3.3.9 v0.3.3.3
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.9 v0.3.3.3 HEAD "$backward_9_to_3" >/dev/null 2>&1; then
    fail 'family-forward accepted v0.3.3.9 -> v0.3.3.3 rollback'
  fi

  backward_3_to_2="$tmp_parent/family-forward-backward-3-to-2"
  make_family_forward_fixture "$backward_3_to_2" 0.3.3 v0.3.3.3 v0.3.3.2
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.3 v0.3.3.2 HEAD "$backward_3_to_2" >/dev/null 2>&1; then
    fail 'family-forward accepted v0.3.3.3 -> v0.3.3.2 rollback'
  fi

  site_mismatch="$tmp_parent/family-forward-site-mismatch"
  make_family_forward_fixture "$site_mismatch" 0.3.3 v0.3.3.0 v0.3.3.3 v0.3.3.2
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$site_mismatch" >/dev/null 2>&1; then
    fail 'family-forward accepted a candidate tag different from docs/portal/site.json milestone'
  fi

  stale_ledger="$tmp_parent/family-forward-stale-ledger"
  make_family_forward_fixture "$stale_ledger" 0.3.3 v0.3.3.0 v0.3.3.3 v0.3.3.3 v0.3.3.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$stale_ledger" >/dev/null 2>&1; then
    fail 'family-forward accepted a v0.3.3.0 audit ledger for v0.3.3.3'
  fi

  prefix_collision_ledger="$tmp_parent/family-forward-prefix-collision-ledger"
  make_family_forward_fixture "$prefix_collision_ledger" 0.3.3 v0.3.3.0 v0.3.3.3 v0.3.3.3 v0.3.3.30
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$prefix_collision_ledger" >/dev/null 2>&1; then
    fail 'family-forward accepted a v0.3.3.30 audit ledger for v0.3.3.3'
  fi

  exact_tag_placeholder_ledger="$tmp_parent/family-forward-exact-tag-placeholder-ledger"
  make_family_forward_fixture "$exact_tag_placeholder_ledger" 0.3.3 v0.3.3.0 v0.3.3.3 \
    v0.3.3.3 v0.3.3.3 placeholder-v0.3.3.3-TBD.md
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$exact_tag_placeholder_ledger" >/dev/null 2>&1; then
    fail 'family-forward accepted placeholder-v0.3.3.3-TBD.md instead of the canonical ledger basename'
  fi

  wrong_family="$tmp_parent/family-forward-wrong-family"
  make_family_forward_fixture "$wrong_family" 0.3.3 v0.3.3.0 v0.3.4.3
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.4.3 HEAD "$wrong_family" >/dev/null 2>&1; then
    fail 'family-forward accepted a candidate tag outside runtime 0.3.3'
  fi

  zero_suffix="$tmp_parent/family-forward-zero-suffix"
  make_family_forward_fixture "$zero_suffix" 0.3.3 v0.3.3.2 v0.3.3.0
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.2 v0.3.3.0 HEAD "$zero_suffix" >/dev/null 2>&1; then
    fail 'family-forward accepted a zero fourth-component candidate tag'
  fi

  equal_tag="$tmp_parent/family-forward-equal-tag"
  make_family_forward_fixture "$equal_tag" 0.3.3 v0.3.3.3 v0.3.3.3
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.3 v0.3.3.3 HEAD "$equal_tag" >/dev/null 2>&1; then
    fail 'family-forward accepted an unchanged public tag'
  fi

  missing_heading="$tmp_parent/family-forward-missing-heading"
  make_fixture "$missing_heading" 0.3.3 v0.3.3.0
  printf 'changed payload\n' > "$missing_heading/payload.txt"
  git -C "$missing_heading" add payload.txt
  git -C "$missing_heading" -c user.email=t@example.invalid -c user.name=t commit -qm family-forward
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$missing_heading" >/dev/null 2>&1; then
    fail 'family-forward accepted a candidate without an exact CHANGELOG heading'
  fi

  four_component_runtime="$tmp_parent/family-forward-four-component-runtime"
  make_family_forward_fixture "$four_component_runtime" 0.3.3.3 v0.3.3.0 v0.3.3.3
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD "$four_component_runtime" >/dev/null 2>&1; then
    fail 'family-forward accepted a four-component runtime version'
  fi

  if bash scripts/build-release-asset.sh --check-release-identity \
      republish 0.3.3 HEAD "$family_forward" >/dev/null 2>&1; then
    fail 'republish substituted for a family-forward release'
  fi

  family_forward_commit="$(git -C "$family_forward" rev-parse HEAD)"
  printf 'moved head\n' >> "$family_forward/payload.txt"
  git -C "$family_forward" add payload.txt
  git -C "$family_forward" -c user.email=t@example.invalid -c user.name=t commit -qm moved-head
  if bash scripts/build-release-asset.sh --check-release-identity \
      family-forward v0.3.3.0 v0.3.3.3 "$family_forward_commit" "$family_forward" >/dev/null 2>&1; then
    fail 'family-forward accepted a candidate commit after HEAD moved'
  fi

  verify_family_forward="$tmp_parent/verify-family-forward"
  mkdir -p "$verify_family_forward"
  git archive HEAD | tar -x -C "$verify_family_forward"
  git -C "$verify_family_forward" init -q
  git -C "$verify_family_forward" config user.email t@example.invalid
  git -C "$verify_family_forward" config user.name t
  printf '%s\n' \
    '{"release":{"milestone":"v0.3.3.0","audit_ledger_url":"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/main/docs/audits/archive/v0.3.3.0-release-report.md"}}' \
    > "$verify_family_forward/docs/portal/site.json"
  git -C "$verify_family_forward" add .
  git -C "$verify_family_forward" -c user.email=t@example.invalid \
    -c user.name=t commit -qm verify-family-forward
  verify_output="$(cd "$verify_family_forward" && \
    bash scripts/verify-package.sh --release-identity \
      family-forward v0.3.3.0 v0.3.3.3 HEAD 2>&1 || true)"
  case "$verify_output" in
    *"family-forward candidate tag 'v0.3.3.3' != docs/portal/site.json milestone 'v0.3.3.0'"*) : ;;
    *) fail 'verify-package.sh did not expose family-forward identity mode' ;;
  esac

  # Reuse the existing archived caller fixture for the ordinary history route.
  # A sentinel after its identity dispatch prevents a guard regression from
  # starting a nested full canonical bank; only the native history refusal wins.
  verify_runtime="$(python -c 'import json; print(json.load(open(".claude-plugin/plugin.json"))["version"])')"
  git -C "$verify_family_forward" tag "v${verify_runtime}.0"
  rm "$verify_family_forward/scripts/check-public-claim-boundaries.sh"
  verify_status=0
  verify_output="$(cd "$verify_family_forward" && \
    bash scripts/verify-package.sh --release-identity forward 0.3.3 HEAD 2>&1)" \
    || verify_status=$?
  [ "$verify_status" -ne 0 ] || fail 'verify-package.sh accepted an older ordinary predecessor'
  case "$verify_output" in
    *"declared previous identity '0.3.3' != published CHANGELOG authority '$verify_runtime'"*) : ;;
    *) fail 'verify-package.sh did not consume the independently tagged ordinary history boundary' ;;
  esac

  real_record_commit="$(git log -1 --format=%H -S 'This entry is the one retroactive application' -- CHANGELOG.md)"
  [ -n "$real_record_commit" ] || fail 'real #96 retroactive digest-pair commit not found'
  if bash scripts/build-release-asset.sh --check-release-identity \
      retroactive 0.3.2 "$real_record_commit" "$repo_root" >/dev/null 2>&1; then
    fail 'historical retroactive record remained available for prospective qualification'
  fi
  bash scripts/build-release-asset.sh --check-historical-release-record "$repo_root" >/dev/null \
    || fail 'separate nonqualifying historical #96 record check was rejected'
  if grep -Fq 'retroactive' scripts/verify-package.sh; then
    fail 'package verifier still exposes retroactive mode as prospective qualification'
  fi

  stale_root="$tmp_parent/stale-artifact"
  mkdir -p "$stale_root/dist"
  printf 'withdrawn bytes\n' > "$stale_root/dist/pkg.skill"
  stale_digest="$(sha256sum "$stale_root/dist/pkg.skill" | awk '{print $1}')"
  printf '# Changelog\n- asset: superseded `%s` -> superseding `%s`.\n' \
    "$stale_digest" "$b_digest" > "$stale_root/CHANGELOG.md"
  if bash scripts/build-release-asset.sh --check-stale-artifact \
      package "$stale_root/dist/pkg.skill" "$stale_root/CHANGELOG.md" >/dev/null 2>&1; then
    fail 'withdrawn ignored package artifact was accepted'
  fi
  bash scripts/build-release-asset.sh --check-stale-artifact \
    source "$stale_root/dist/pkg.skill" "$stale_root/CHANGELOG.md" >/dev/null \
    || fail 'source-only run was subjected to package/release stale-artifact policy'
  printf 'current bytes\n' > "$stale_root/dist/pkg.skill"
  bash scripts/build-release-asset.sh --check-stale-artifact \
    package "$stale_root/dist/pkg.skill" "$stale_root/CHANGELOG.md" >/dev/null \
    || fail 'non-superseded package artifact was rejected'

  printf 'withdrawn primary plugin bytes\n' > "$stale_root/dist/IMPLEMENTAUDIT.plugin.zip"
  printf 'current compatibility bytes\n' > "$stale_root/dist/IMPLEMENTAUDIT.skill"
  stale_plugin_digest="$(sha256sum "$stale_root/dist/IMPLEMENTAUDIT.plugin.zip" | awk '{print $1}')"
  printf '# Changelog\n- plugin: superseded `%s` -> superseding `%s`.\n' \
    "$stale_plugin_digest" "$b_digest" > "$stale_root/CHANGELOG.md"
  if bash scripts/build-release-asset.sh --check-stale-release-set \
      package "$stale_root/dist" "$stale_root/CHANGELOG.md" >/dev/null 2>&1; then
    fail 'release-set stale check ignored a withdrawn primary plugin artifact'
  fi
  printf 'current primary plugin bytes\n' > "$stale_root/dist/IMPLEMENTAUDIT.plugin.zip"
  bash scripts/build-release-asset.sh --check-stale-release-set \
    package "$stale_root/dist" "$stale_root/CHANGELOG.md" >/dev/null \
    || fail 'non-superseded dual-artifact release set was rejected'

  printf 'release-asset.test: identity-only ok\n'
  exit 0
fi

# Hosted validation must exercise the candidate diff and must delegate the
# registered validation population to the canonical verifier exactly once.
workflow=.github/workflows/validate.yml
if ! grep -Fq 'run: git diff --check HEAD^ HEAD' "$workflow"; then
  printf 'release-asset.test: hosted whitespace check does not inspect the candidate diff\n' >&2
  exit 1
fi
if ! grep -Fq 'run: bash scripts/verify-package.sh' "$workflow"; then
  printf 'release-asset.test: hosted workflow does not invoke the canonical verifier\n' >&2
  exit 1
fi
direct_registered_tests="$(grep -Ec '^[[:space:]]+bash tests/.*\.sh' "$workflow" || :)"
if [ "$direct_registered_tests" -ne 0 ]; then
  printf 'release-asset.test: hosted workflow duplicates %s registered test invocation(s)\n' "$direct_registered_tests" >&2
  exit 1
fi
direct_verifier_scripts="$(grep -Ec '^[[:space:]]+(run:[[:space:]]+)?bash scripts/.*\.sh' "$workflow" || :)"
if [ "$direct_verifier_scripts" -ne 1 ]; then
  printf 'release-asset.test: hosted workflow has %s verifier script invocation(s), expected one canonical entrypoint\n' "$direct_verifier_scripts" >&2
  exit 1
fi

# Package parity: a stray file under skills/implementaudit/ must fail the build, because it
# would otherwise ship without a deliberate manifest update.
printf 'stray payload parity probe\n' > "$stray_file"
if bash scripts/build-release-asset.sh --check >/dev/null 2>&1; then
  printf 'release-asset.test: expected stray skills/implementaudit/ file to fail package parity\n' >&2
  exit 1
fi
rm -f "$stray_file"

out_dir="$tmp_parent/path with spaces"
mkdir -p "$out_dir"

bash scripts/build-release-asset.sh "$out_dir"

plugin_asset="$out_dir/IMPLEMENTAUDIT.plugin.zip"
asset="$out_dir/IMPLEMENTAUDIT.skill"
checksums="$out_dir/CHECKSUMS.txt"
for required in "$plugin_asset" "$asset" "$checksums"; do
  [ -f "$required" ] || {
    printf 'release-asset.test: missing release-set member %s\n' "$required" >&2
    exit 1
  }
done

bash scripts/write-release-checksums.sh --check --all "$out_dir" "$checksums"
[ "$(wc -l < "$checksums" | tr -d '[:space:]')" -eq 2 ] \
  || fail 'canonical checksum manifest does not have exactly two entries'
expected_checksum_names="$(printf '%s\n' IMPLEMENTAUDIT.plugin.zip IMPLEMENTAUDIT.skill)"
actual_checksum_names="$(awk '{print $3}' "$checksums")"
[ "$actual_checksum_names" = "$expected_checksum_names" ] \
  || fail 'canonical checksum manifest is not the sorted dual-artifact set'

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  printf 'release-asset.test: python, python3, or py -3 is required\n' >&2
  exit 1
fi

"${py_cmd[@]}" - "$asset" <<'PY'
import json
import struct
import sys
import tempfile
import zipfile
from importlib.metadata import version
from pathlib import Path

import zopfli.zlib

asset = Path(sys.argv[1])

# Skill content must be at archive root (no skills/ prefix) for Claude import.
required = {
    "SKILL.md",
    "references/planning-depth.md",
    "references/phase-design.md",
    "references/goal-format.md",
    "references/transcript-contract.md",
    "references/continuity.md",
    "references/routing.md",
    "references/repo-state-comparison.md",
    "references/sidecars.md",
    "references/child-agents.md",
    "references/lean-operating-discipline.md",
    "references/audit-category-matrix.md",
    "references/audit-playbook.md",
    "references/plan-lifecycle.md",
    "references/terminology-integration.md",
    "scripts/check-respec-impact-set.sh",
    "scripts/check-duplication-parity.sh",
    "scripts/claim-run.sh",
    "scripts/detect-env.sh",
    "scripts/detect-stack.sh",
    "scripts/map-pin-chain.sh",
    "scripts/repo-state.sh",
    "scripts/summarize-repo.sh",
    "scripts/validate-audit-spec.sh",
    "scripts/validate-phase.sh",
    "scripts/validate-run-root.sh",
    "scripts/custody-append.sh",
    "scripts/lane-survivor-inventory.sh",
    "templates/ROADMAP.md",
    "templates/STATE.md",
    "templates/THINKING.md",
    "templates/phase-goal.txt",
    "templates/child-agent-report.md",
    "templates/final-report.md",
    "templates/read-only-plan.md",
    "templates/PROTOCOL.md",
    "templates/host-notes.md",
    "templates/respec-impact-set.md",
    "templates/sidecars.md",
    "templates/tools.md",
    "templates/context.md",
    "IMPLEMENTAUDIT_PACKAGE.json",
    "IMPLEMENTAUDIT_INVENTORY.json",
    "internal-procedures/audit-state.md",
    "internal-procedures/audit-assess.md",
    "internal-procedures/audit-implement.md",
    "internal-procedures/audit-andon.md",
}
blocked_parts = {
    ".git",
    ".IMPLEMENTAUDIT",
    "graphify-out",
    ".graphify",
    ".activegraph",
    "tmp",
    "temp",
    "dist",
}
blocked_names = {
    "graph.json",
    "quickstart_demo_run.db",
}
# Positive whitelist: only these top-level names are allowed at archive root.
# Anything else (repo scripts/, docs/, fixtures/, tests/, README.md, etc.) is rejected.
allowed_top_level = {
    "SKILL.md", "references", "scripts", "templates", "internal-procedures",
    "IMPLEMENTAUDIT_PACKAGE.json", "IMPLEMENTAUDIT_INVENTORY.json",
}

with zipfile.ZipFile(asset) as zf:
    names = set(zf.namelist())

    if version("zopfli") != "0.2.3.post1":
        raise SystemExit("canonical release build requires zopfli 0.2.3.post1")

    archive_bytes = asset.read_bytes()
    for info in zf.infolist():
        if info.compress_type != zipfile.ZIP_DEFLATED:
            raise SystemExit(f"non-DEFLATE package member: {info.filename}")
        header = archive_bytes[info.header_offset:info.header_offset + 30]
        if len(header) != 30 or header[:4] != b"PK\x03\x04":
            raise SystemExit(f"invalid local ZIP header: {info.filename}")
        filename_len, extra_len = struct.unpack_from("<HH", header, 26)
        payload_offset = info.header_offset + 30 + filename_len + extra_len
        observed = archive_bytes[payload_offset:payload_offset + info.compress_size]
        expected = zopfli.zlib.compress(
            zf.read(info.filename),
            numiterations=15,
            blocksplitting=1,
            blocksplittinglast=0,
            blocksplittingmax=15,
        )[2:-4]
        if observed != expected:
            raise SystemExit(
                f"member is not canonical Zopfli DEFLATE: {info.filename}"
            )

    # Regression guard: skills/implementaudit/SKILL.md must NOT be in the archive.
    # Claude import requires SKILL.md at archive root.
    if "skills/implementaudit/SKILL.md" in names:
        raise SystemExit(
            "REGRESSION: archive has skills/implementaudit/SKILL.md at nested path; "
            "SKILL.md must be at archive root for Claude import"
        )

    missing = sorted(required - names)
    if missing:
        raise SystemExit("missing asset entries: " + ", ".join(missing))

    top_level = {Path(name).parts[0] for name in names if Path(name).parts}
    unexpected = sorted(top_level - allowed_top_level)
    if unexpected:
        raise SystemExit("unexpected top-level paths in archive: " + ", ".join(unexpected))

    for name in names:
        parts = set(Path(name).parts)
        if parts & blocked_parts:
            raise SystemExit(f"blocked path included: {name}")
        if Path(name).name in blocked_names:
            raise SystemExit(f"blocked sidecar artifact included: {name}")
        if name.endswith((".log", ".tmp", ".db", ".sqlite", ".sqlite3", ".jsonl")):
            raise SystemExit(f"blocked suffix included: {name}")
        if name.startswith(".env"):
            raise SystemExit(f"environment file included: {name}")

    # Compression regression guard: every non-empty entry must be ZIP_DEFLATED.
    # ZipInfo defaults to compress_type=ZIP_STORED (0), which silently overrides
    # the ZipFile-level ZIP_DEFLATED default when writestr() receives a ZipInfo
    # object.  If build-release-asset.sh ever loses the explicit
    # `info.compress_type = zipfile.ZIP_DEFLATED` assignment, all entries revert
    # to stored and the asset bloats from ~60 KB to ~155 KB with no error raised.
    stored_entries = [
        info.filename
        for info in zf.infolist()
        if info.compress_type == zipfile.ZIP_STORED and info.file_size > 0
    ]
    if stored_entries:
        sample = ", ".join(stored_entries[:5])
        tail = " ..." if len(stored_entries) > 5 else ""
        raise SystemExit(
            f"compression regression: {len(stored_entries)} non-empty entries are "
            "ZIP_STORED (uncompressed). build-release-asset.sh must set "
            "info.compress_type = zipfile.ZIP_DEFLATED on each ZipInfo before "
            f"calling writestr(). Stored: {sample}{tail}"
        )

    # Total asset size guard: catches accidental ZIP_STORED regressions and
    # unintentional payload bloat.  Update this threshold only after confirming
    # entries remain ZIP_DEFLATED (the check above) and the payload growth is
    # intentional.  History: 120_000 set at v0.2.6.0 (~60 KB deflated payload,
    # ~2x headroom); raised to 130_000 for #48 (IA-ACTION-DEPTH) after the
    # v0.3.2.0 review-set integration plus the action-selection contract grew
    # the deflated asset to ~121 KB — growth verified intentional and deflated.
    # Raised to 140_000 for #35 (context-epoch continuity): the new packaged
    # references/continuity.md plus PROTOCOL/STATE contract text grew the
    # deflated asset to ~131 KB — growth verified intentional and deflated.
    asset_bytes = asset.stat().st_size
    # History: R002D revision 1 enforced the pre-implementation R0021 cap of
    # 327680 bytes, with MIN_HEADROOM_BYTES=0 in this legacy guard. Its prior
    # measurements and failures retain that historical declaration.
    # R0039 revision 2 retained 393216 bytes and the 2000-byte reserve.
    # R003A revision 3 selected 458752 with that reserve unchanged.
    # Approved PR255 revision 4 selects 589824 prospectively; history stays bound.
    # Final bytes cannot select or raise their own cap.
    package_budget = json.loads(zf.read("IMPLEMENTAUDIT_PACKAGE.json"))
    declared_budget = package_budget["budgets"]["standalone_compatibility"]
    if package_budget["budget_revision"]["revision"] != 11:
        raise SystemExit("standalone budget is not prospective DG18 revision 11")
    if (declared_budget["cap_bytes"], declared_budget["reserve_bytes"], declared_budget["owner"]) != (917504, 2000, "DG18"):
        raise SystemExit("standalone declaration differs from the approved DG18 revision 11 budget")
    historical_budget = package_budget["budget_history"]["3"]["standalone_compatibility"]
    if (historical_budget["cap_bytes"], historical_budget["reserve_bytes"]) != (458752, 2000):
        raise SystemExit("historical R003A revision 3 budget changed")
    HISTORICAL_R003A_OUTER_BOUND_BYTES = historical_budget["cap_bytes"]
    # The archive declaration above must match the independent, literal
    # revision 11 allocation before the calibration checks can consume it.
    OWNER_OUTER_BOUND_BYTES = 917504
    MIN_HEADROOM_BYTES = 2_000
    CALIBRATION_QUANTUM_BYTES = 65_536
    CURRENT_CALIBRATION_AUTHORITY = "owner"
    ALLOWED_CALIBRATION_AUTHORITIES = {
        "owner", "dedicated-calibration-lane",
    }
    if CURRENT_CALIBRATION_AUTHORITY != "owner":
        raise SystemExit(
            "current calibration authority must name the owner-authorised fold-in"
        )

    MAX_ASSET_BYTES = OWNER_OUTER_BOUND_BYTES
    CURRENT_CALIBRATION_ASSET_BYTES = asset_bytes
    N06_BASELINE_ASSET_BYTES = 206_584
    N06_FINAL_P7_ASSET_BYTES = 215_126
    FULL_W1_FORECAST_BYTES = 144_730
    N02_EVIDENCE_CENSUS_FORECAST_BYTES = 151_898
    ISSUE_75_77_84_TRAIN_FORECAST_BYTES = 161_007
    N04_IDENTITY_INTEGRITY_FORECAST_BYTES = 202_593
    N05_CALIBRATION_MAIN_ASSET_BYTES = 202_679
    N05_FINAL_MEASURED_FORECAST_BYTES = 206_159
    MAX_ACCEPTED_BYTES = MAX_ASSET_BYTES - MIN_HEADROOM_BYTES
    FIRST_REJECTED_BYTES = MAX_ACCEPTED_BYTES + 1

    def enforce_asset_budget_policy(max_bytes, measured_bytes, authority, *,
                                    owner_outer_bound_bytes=OWNER_OUTER_BOUND_BYTES):
        if max_bytes > owner_outer_bound_bytes:
            raise SystemExit(
                f"hard ceiling {max_bytes:,} bytes exceeds owner outer bound "
                f"{owner_outer_bound_bytes:,} bytes"
            )
        if max_bytes % CALIBRATION_QUANTUM_BYTES:
            raise SystemExit(
                f"hard ceiling must use {CALIBRATION_QUANTUM_BYTES:,}-byte quantum"
            )
        headroom_bytes = max_bytes - measured_bytes
        if headroom_bytes < MIN_HEADROOM_BYTES:
            raise SystemExit(
                f"minimum headroom {MIN_HEADROOM_BYTES:,} bytes not met: "
                f"{headroom_bytes:,} bytes"
            )
        if authority not in ALLOWED_CALIBRATION_AUTHORITIES:
            raise SystemExit(
                f"calibration authority rejected: {authority!r}"
            )

    def enforce_calibrated_asset_policy(
            max_bytes, configured_measured_bytes, actual_bytes, authority):
        if configured_measured_bytes != actual_bytes:
            raise SystemExit(
                "configured measurement does not match actual asset bytes: "
                f"configured {configured_measured_bytes:,}, "
                f"actual {actual_bytes:,}"
            )
        if max_bytes != MAX_ASSET_BYTES:
            raise SystemExit(
                "hard ceiling differs from the approved prospective DG18 cap: "
                f"got {max_bytes:,}"
            )
        enforce_asset_budget_policy(max_bytes, actual_bytes, authority)

    def expect_policy_rejection(fragment, values, **policy):
        try:
            enforce_asset_budget_policy(*values, **policy)
        except SystemExit as exc:
            assert fragment in str(exc), exc
        else:
            raise SystemExit(f"budget policy accepted {fragment}")

    tenth = package_budget["budget_history"]["10"]["standalone_compatibility"]
    if (tenth["cap_bytes"], tenth["reserve_bytes"], tenth["owner"]) != (851_968, 2_000, "DG18"):
        raise SystemExit("historical DG18 revision 10 budget changed")
    expect_policy_rejection(
        "minimum headroom", (tenth["cap_bytes"], 906_438, "owner"),
        owner_outer_bound_bytes=tenth["cap_bytes"],
    )
    ninth = package_budget["budget_history"]["9"]["standalone_compatibility"]
    if (ninth["cap_bytes"], ninth["reserve_bytes"], ninth["owner"]) != (786_432, 2_000, "DG18"):
        raise SystemExit("historical DG18 revision 9 budget changed")
    expect_policy_rejection(
        "minimum headroom", (ninth["cap_bytes"], 785_368, "owner"),
        owner_outer_bound_bytes=ninth["cap_bytes"],
    )
    previous = package_budget["budget_history"]["8"]["standalone_compatibility"]
    if (previous["cap_bytes"], previous["reserve_bytes"], previous["owner"]) != (786_432, 2_000, "DG18"):
        raise SystemExit("historical DG18 revision 8 budget changed")
    # The revision 7 failure retains its own ceiling and measured size.
    prior = package_budget["budget_history"]["7"]["standalone_compatibility"]
    if (prior["cap_bytes"], prior["reserve_bytes"], prior["owner"]) != (720_896, 2_000, "DG18"):
        raise SystemExit("historical DG18 revision 7 budget changed")
    expect_policy_rejection(
        "minimum headroom", (prior["cap_bytes"], 720_624, "owner"),
        owner_outer_bound_bytes=prior["cap_bytes"],
    )
    # Preserve the original revision3 outer-bound negative at its own bound.
    expect_policy_rejection(
        "outer bound", (524_288, N06_BASELINE_ASSET_BYTES, "owner"),
        owner_outer_bound_bytes=HISTORICAL_R003A_OUTER_BOUND_BYTES,
    )
    for fragment, values in (
        ("outer bound", (MAX_ASSET_BYTES + CALIBRATION_QUANTUM_BYTES,
                         N06_BASELINE_ASSET_BYTES, "owner")),
        ("minimum headroom", (196_608, N06_BASELINE_ASSET_BYTES, "owner")),
        ("calibration authority", (
            MAX_ASSET_BYTES, N06_BASELINE_ASSET_BYTES, "implementation-lane")),
    ):
        expect_policy_rejection(fragment, values)

    def expect_calibration_proxy_rejection(fragment, values):
        try:
            enforce_calibrated_asset_policy(*values)
        except SystemExit as exc:
            assert fragment in str(exc), exc
        else:
            raise SystemExit(f"calibration proxy accepted {fragment}")

    for fragment, values in (
        ("configured measurement", (
            MAX_ASSET_BYTES, CURRENT_CALIBRATION_ASSET_BYTES, 224_000,
            "owner")),
        ("configured measurement", (
            MAX_ASSET_BYTES, 224_000, asset_bytes, "owner")),
        ("configured measurement", (
            230_000, 227_500, asset_bytes, "owner")),
        ("approved prospective DG18 cap", (
            MAX_ASSET_BYTES - CALIBRATION_QUANTUM_BYTES,
            asset_bytes, asset_bytes, "owner")),
    ):
        expect_calibration_proxy_rejection(fragment, values)
    for authority in ALLOWED_CALIBRATION_AUTHORITIES:
        enforce_asset_budget_policy(
            MAX_ASSET_BYTES, N06_BASELINE_ASSET_BYTES, authority)

    def enforce_asset_budget(candidate_bytes):
        if candidate_bytes <= MAX_ACCEPTED_BYTES:
            return
        raise SystemExit(
            f"asset size {candidate_bytes:,} bytes exceeds the {MAX_ACCEPTED_BYTES:,}-byte "
            f"accepting maximum: the {MAX_ASSET_BYTES:,}-byte owner-approved cap "
            f"requires {MIN_HEADROOM_BYTES:,} bytes of reserve. Any budget amendment "
            "requires a new prospective owner decision."
        )

    # Historical probes, the N05 calibration main asset, the measured final N05
    # stack, and the accepting maximum must be admitted. The next byte, the cap
    # with no reserve, and the first byte above the cap must remain rejected.
    # The actual artifact must satisfy both the approved policy and reserve.
    enforce_asset_budget(FULL_W1_FORECAST_BYTES)
    enforce_asset_budget(N02_EVIDENCE_CENSUS_FORECAST_BYTES)
    enforce_asset_budget(ISSUE_75_77_84_TRAIN_FORECAST_BYTES)
    enforce_asset_budget(N04_IDENTITY_INTEGRITY_FORECAST_BYTES)
    enforce_asset_budget(N05_CALIBRATION_MAIN_ASSET_BYTES)
    enforce_asset_budget(N05_FINAL_MEASURED_FORECAST_BYTES)
    enforce_asset_budget(N06_FINAL_P7_ASSET_BYTES)
    enforce_asset_budget(MAX_ACCEPTED_BYTES)
    for rejected_bytes in (FIRST_REJECTED_BYTES, MAX_ASSET_BYTES, MAX_ASSET_BYTES + 1):
        try:
            enforce_asset_budget(rejected_bytes)
        except SystemExit:
            pass
        else:
            raise SystemExit(f"asset above MAX_ACCEPTED_BYTES was accepted: {rejected_bytes}")

    enforce_calibrated_asset_policy(
        MAX_ASSET_BYTES, CURRENT_CALIBRATION_ASSET_BYTES, asset_bytes,
        CURRENT_CALIBRATION_AUTHORITY
    )
    enforce_asset_budget(asset_bytes)
    print(
        "RELEASE_ASSET_BUDGET_POLICY=PASS "
        f"outer={OWNER_OUTER_BOUND_BYTES} ceiling={MAX_ASSET_BYTES} "
        f"minimum_headroom={MIN_HEADROOM_BYTES} measured={asset_bytes} "
        f"headroom={MAX_ASSET_BYTES - asset_bytes}"
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        zf.extractall(temp_dir)
        root = Path(temp_dir)

        # SKILL.md must be at archive root.
        if not (root / "SKILL.md").is_file():
            raise SystemExit("SKILL.md must be at archive root")

        # skills/ subdirectory must not exist at archive root.
        if (root / "skills").exists():
            raise SystemExit(
                "REGRESSION: skills/ subdirectory at archive root; "
                "skill content must be at archive root for Claude import"
            )

        package = json.loads((root / "IMPLEMENTAUDIT_PACKAGE.json").read_text())
        if package.get("runtime_version") != "0.4.1":
            raise SystemExit("expected package runtime version 0.4.1")
        expected_required = ["implementaudit", "audit-state", "audit-assess", "audit-implement", "audit-andon"]
        expected_internal = [
            {"name": "audit-state", "maintainer_only": False, "directly_invocable": False},
            {"name": "audit-assess", "maintainer_only": False, "directly_invocable": False},
            {"name": "audit-implement", "maintainer_only": True, "directly_invocable": False},
            {"name": "audit-andon", "maintainer_only": False, "directly_invocable": True},
        ]
        if package.get("public_governor") != "implementaudit":
            raise SystemExit("standalone package must retain the implementaudit governor")
        if package.get("required_skills") != expected_required:
            raise SystemExit("standalone package must bind the exact five-skill population")
        if package.get("internal_skills") != expected_internal:
            raise SystemExit("standalone package must bind the exact four-child population")
        skill_documents = [path for path in root.rglob("SKILL.md") if path.is_file()]
        if skill_documents != [root / "SKILL.md"]:
            raise SystemExit("standalone package must expose exactly one public SKILL.md")
        if (root / "IMPLEMENTAUDIT.md").exists():
            raise SystemExit("root IMPLEMENTAUDIT.md must not be included")

print("release-asset.test: ok")
PY

# Prospective first-node evidence only. Raw diagnostics and the actual consumer
# above remain unchanged; the existing owner snapshots the targets before EXIT
# removes this allocation. Capture-off retains the original path.
if [ -n "${R0035_RELEASE_ALLOCATION_REQUEST:-}" ]; then
  "$R0035_RELEASE_ALLOCATION_PYTHON" scripts/qualify-work-graph-verifier.py \
    release-targets "$R0035_RELEASE_ALLOCATION_REQUEST"
fi
