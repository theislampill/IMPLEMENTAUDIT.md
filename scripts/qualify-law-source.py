#!/usr/bin/env python3
"""Bounded PR328 source observations, never package or native acceptance.

Only plan, prepare, observe and finalize are public operations. The original
registry owns commands; this route owns external capture and source bookends.
"""

import os
import sys

# Keep this admission block identical to the workflow's pre-checkout block.
FORBIDDEN_PREFIXES = (
    "IMPLEMENTAUDIT_", "R0035_", "R0039_", "R36_", "SHELL_CUSTODY_",
    "SHELL_OBSERVER_", "SHELL_BINDER_", "SHELL_CAPTURE_", "BASH_FUNC_",
    "GIT_", "LD_", "DYLD_", "REPRO_", "C5_CASE_",
)
FORBIDDEN_NAMES = (
    "PYTHON", "BASH_ENV", "ENV", "BASHOPTS", "SHELLOPTS", "CDPATH",
    "BASH_XTRACEFD", "CODEX_SESSION_ID", "PLUGIN_ROOT", "PLUGIN_DATA",
    "GCONV_PATH", "PAGER", "FIXTURE_CAPTURE_SENTINEL",
    "COLOREDLOGS_AUTO_INSTALL", "CODEX_THREAD_ID",
)
PYTHON_SUPPRESSION = ("PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE")


def _admit_environment():
    refused = sorted(
        name for name, value in os.environ.items()
        if name in FORBIDDEN_NAMES or name.startswith(FORBIDDEN_PREFIXES)
        or (name.startswith("PYTHON")
            and (name not in PYTHON_SUPPRESSION or value != "1"))
    )
    if refused:
        print("qualify-law-source: refused ambient names: " + ", ".join(refused),
              file=sys.stderr)
        raise SystemExit(2)


_admit_environment()
# END EARLY ADMISSION: no other import, allocation or subprocess precedes it.
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import selectors
import shutil
import signal
import stat
import subprocess
import tempfile
import time

try:
    import fcntl
    import resource
except ImportError:
    fcntl = resource = None


ORDINALS = (20, 40, 41, 69, 72, 73, 83, 85, 89, 90)
REGISTRY = "scripts/verify-package.sh"
OBSERVER = "skills/implementaudit/scripts/repo-state.sh"
CHECKER = "skills/implementaudit/scripts/check-evidence-anchor.sh"
SETUP = "scripts/qualify-work-graph-c5-setup.py"
HELPER = "scripts/qualify-law-source.py"
SCOPE = "PARTIAL_SOURCE_OBSERVATIONS_NO_PACKAGE_NATIVE_C5_OR_CLOSURE_CREDIT"
FD73_NEW = 2197
FD73_BASIS = (
    "tests/work-graph-audit-retention-cases.py:38-87",
    "tests/work-graph-audit-object-contract-cases.py:119-175",
    "scripts/qualify-work-graph-verifier.py:2964-3025",
)


class Refusal(RuntimeError):
    pass


def _need(condition, message):
    if not condition:
        raise Refusal(message)


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _physical(path, *, directory=False):
    """Reject lexical aliases and every symlink component before use."""
    raw = os.fspath(path)
    _need(os.path.isabs(raw) and not raw.startswith("//") and raw == os.path.normpath(raw),
          "noncanonical absolute path")
    parts = Path(raw).parts
    current = Path(parts[0])
    for index, part in enumerate(parts):
        if index:
            current /= part
        mode = current.lstat().st_mode
        _need(not stat.S_ISLNK(mode), "symlink path component")
        if index < len(parts) - 1 or directory:
            _need(stat.S_ISDIR(mode), "non-directory path component")
        else:
            _need(stat.S_ISREG(mode), "nonregular file")
    return Path(raw)


def _disjoint(first, second):
    common = os.path.commonpath((str(first), str(second)))
    _need(common not in (str(first), str(second)), "source/output ancestor overlap")


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _file_receipt(path):
    path = _physical(path)
    before = path.lstat()
    _need(before.st_nlink == 1, "aliased file")
    digest = hashlib.sha256()
    size = 0
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(descriptor, "rb") as stream:
        _need(_identity(os.fstat(stream.fileno())) == _identity(before), "file changed at open")
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
            size += len(block)
        _need(_identity(os.fstat(stream.fileno())) == _identity(before), "file changed during read")
    _need(_identity(path.lstat()) == _identity(before), "file changed at readback")
    return {"bytes": size, "sha256": digest.hexdigest()}


def _write_all(stream, data):
    view = memoryview(data)
    while view:
        count = stream.write(view)
        _need(type(count) is int and 0 < count <= len(view), "capture write did not advance")
        view = view[count:]


def _open_sink(path):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    return os.fdopen(descriptor, "wb", buffering=0)


def _sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _publish(partial, final):
    # link is an exclusive publication, unlike rename's replacement semantics.
    os.link(partial, final, follow_symlinks=False)
    os.unlink(partial)


def _store_bytes(path, raw, *, durable=False):
    """Publish only completely written, closed and independently read-back bytes."""
    path = Path(path)
    partial = path.with_name(path.name + ".partial")
    stream = _open_sink(partial)
    try:
        _write_all(stream, raw)
        stream.flush()
        if durable:
            os.fsync(stream.fileno())
        stream.close()
    except BaseException:
        try:
            stream.close()
        except BaseException:
            pass
        raise
    receipt = _file_receipt(partial)
    _need(receipt == {"bytes": len(raw), "sha256": _sha(raw)}, "record readback mismatch")
    _publish(partial, path)
    if durable:
        _sync_directory(path.parent)
    return dict(receipt, path=path.name)


def _store_json(path, value, *, durable=False):
    return _store_bytes(path, _json_bytes(value), durable=durable)


def _child_environment(scratch=None, *, trusted=True):
    # This is not a recursive fixture filter. Authored children keep their inputs.
    environment = os.environ.copy()
    environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    if trusted:
        environment["PATH"] = "/usr/bin:/bin:" + environment.get("PATH", "")
    if scratch is not None:
        environment.update(TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch))
    return environment


def _git(repo, *arguments):
    environment = _child_environment()
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    result = subprocess.run(["git", "-C", str(repo), *arguments], env=environment,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    _need(result.returncode == 0, "read-only Git observation failed: " + arguments[0])
    return result.stdout


def _tracked(repo):
    result = {}
    for entry in _git(repo, "ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, _blob, stage = metadata.split(b" ")
        name = name.decode("utf-8", "strict")
        _need(stage == b"0" and name not in result, "unmerged or duplicate index entry")
        result[name] = mode.decode("ascii")
    return result


def _relative_file(repo, relative, tracked):
    _need(re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", relative) is not None
          and all(part not in (".", "..") for part in relative.split("/")), "unsafe relative source path")
    _need(tracked.get(relative) in ("100644", "100755"), "missing or nonregular tracked source")
    return _file_receipt(repo / relative)


def _ordinals(raw):
    _need(re.fullmatch(r"[1-9][0-9]*(?:,[1-9][0-9]*)*", raw) is not None, "noncanonical ordinals")
    selected = tuple(int(value) for value in raw.split(","))
    _need(selected == ORDINALS, "selection must be the reviewed ordered ten ordinals")
    return selected


def _derive_selection(repo, expected_head, registry_sha256, ordinal_text):
    _need(re.fullmatch(r"[0-9a-f]{40}", expected_head) is not None, "invalid expected head")
    _need(re.fullmatch(r"[0-9a-f]{64}", registry_sha256) is not None, "invalid registry digest")
    selected = _ordinals(ordinal_text)
    repo = _physical(repo, directory=True)
    _need(_git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo), "repository path alias")
    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    tree = _git(repo, "rev-parse", "HEAD^{tree}").decode().strip()
    _need(head == expected_head, "actual HEAD differs from requested PR head")
    tracked = _tracked(repo)
    registry_receipt = _relative_file(repo, REGISTRY, tracked)
    _need(registry_receipt["sha256"] == registry_sha256, "registry byte identity differs")
    raw = (repo / REGISTRY).read_bytes()
    _need(_sha(raw) == registry_sha256, "registry changed before strict parsing")
    lines = raw.decode("utf-8", "strict").split("\n")
    wrappers = []
    for line_number, line in enumerate(lines, 1):
        match = re.fullmatch(r"bash (tests/[^\s]+\.test\.sh)", line)
        if match:
            relative = match.group(1)
            identity = _relative_file(repo, relative, tracked)
            wrappers.append(dict(ordinal=len(wrappers) + 1, registry_line=line_number,
                                 path=relative, argv=["bash", relative], **identity))
        elif re.match(r"\s*(?:bash|sh)\s+.*(?:tests/|\.test\.sh)", line):
            raise Refusal("noncanonical test invocation in registry")
    _need(len(wrappers) == 91 and len({row["path"] for row in wrappers}) == 91,
          "registry must contain 91 unique wrapper paths")
    _need(max(selected) <= len(wrappers), "ordinal exceeds registry")
    return dict(schema="law-source-selection-v1", scope=SCOPE, repository=str(repo),
                head=head, tree=tree, registry=dict(path=REGISTRY, **registry_receipt),
                helper=dict(path=HELPER, **_relative_file(repo, HELPER, tracked)),
                ordinal_text=ordinal_text, population=91,
                rows=[wrappers[number - 1] for number in selected])


def _source_state(repo, selection):
    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    tree = _git(repo, "rev-parse", "HEAD^{tree}").decode().strip()
    normal = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    ignored = _git(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "-z")
    index_name = _git(repo, "rev-parse", "--git-path", "index").decode().strip()
    index = Path(index_name) if os.path.isabs(index_name) else repo / index_name
    index_receipt = _file_receipt(index)
    index_raw = index.read_bytes()
    _need(index_receipt == {"bytes": len(index_raw), "sha256": _sha(index_raw)}, "index changed while receiving")
    tracked = _tracked(repo)
    source_paths = [REGISTRY, HELPER, OBSERVER, CHECKER, SETUP,
                    "tests/work-graph-continuity-cases.py", "requirements-release.txt",
                    ".github/workflows/qualify-law-source.yml",
                    ".github/workflows/validate.yml", "scripts/check-validation-registry.sh"]
    source_paths.extend(row["path"] for row in selection["rows"])
    identities = {name: _relative_file(repo, name, tracked) for name in source_paths}
    state = dict(head=head, tree=tree, index=index_receipt, source=identities,
                 normal={"bytes": len(normal), "sha256": _sha(normal)},
                 ignored={"bytes": len(ignored), "sha256": _sha(ignored)},
                 host_claim_fixture_absent=not os.path.lexists(repo / ".host-claim-fixture.md"))
    return state, {"index.bin": index_raw, "normal.nul": normal, "ignored.nul": ignored}


def _require_clean(state, selection):
    _need(state["head"] == selection["head"] and state["tree"] == selection["tree"], "source HEAD/tree moved")
    _need(state["normal"]["bytes"] == state["ignored"]["bytes"] == 0, "ordinary or ignored source debris")
    _need(state["host_claim_fixture_absent"], "root claim fixture remains at source bookend")
    _need(state["source"][REGISTRY]["sha256"] == selection["registry"]["sha256"], "registry source drift")
    for row in selection["rows"]:
        _need(state["source"][row["path"]] == {key: row[key] for key in ("bytes", "sha256")}, "selected wrapper drift")


def _save_state(directory, label, state, raw):
    for name, data in raw.items():
        _store_bytes(directory / (label + "-" + name), data)
    return _store_json(directory / (label + "-source.json"), state)


def _capture(argv, repo, environment, directory):
    """Drain only these two owned pipes; EOF is not general descendant custody."""
    directory.mkdir(mode=0o700)
    sinks = {}
    process = None
    selector = selectors.DefaultSelector()
    complete = False
    eof = {"stdout": False, "stderr": False}
    received_bytes = {name: 0 for name in eof}
    received_hashes = {name: hashlib.sha256() for name in eof}
    started = time.monotonic()
    try:
        for name in eof:
            sinks[name] = _open_sink(directory / (name + ".bin.partial"))
        process = subprocess.Popen(argv, cwd=repo, env=environment, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False)
        for name in eof:
            selector.register(getattr(process, name), selectors.EVENT_READ, name)
        while selector.get_map():
            for key, _events in selector.select():
                block = os.read(key.fd, 65536)
                if block:
                    _write_all(sinks[key.data], block)
                    received_bytes[key.data] += len(block)
                    received_hashes[key.data].update(block)
                else:
                    eof[key.data] = True
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
        returncode = process.wait()  # Actual primary exit, independently of pipe EOF.
        _need(all(eof.values()), "both read EOFs are required")
        for stream in sinks.values():
            stream.flush()
        for stream in sinks.values():
            stream.close()
        streams = {}
        for name in eof:
            partial = directory / (name + ".bin.partial")
            readback = _file_receipt(partial)
            _need(readback == {"bytes": received_bytes[name], "sha256": received_hashes[name].hexdigest()},
                  "capture stream readback differs from received pipe bytes")
            streams[name] = dict(readback, eof=True, write_complete=True,
                                 flush_complete=True, close_complete=True,
                                 received_bytes=received_bytes[name],
                                 received_sha256=received_hashes[name].hexdigest(),
                                 path=name + ".bin")
        for name in eof:
            _publish(directory / (name + ".bin.partial"), directory / (name + ".bin"))
        complete = True
        return dict(argv=list(argv), returncode=returncode,
                    signal=-returncode if returncode < 0 else None,
                    primary_exit_observed=True, streams=streams,
                    elapsed_seconds=time.monotonic() - started)
    finally:
        selector.close()
        if not complete:
            # Only the actual primary is owned here. A pipe holder is not adopted.
            if process is not None:
                try:
                    if process.poll() is None:
                        process.kill()
                    process.wait()
                finally:
                    for name in eof:
                        pipe = getattr(process, name, None)
                        if pipe is not None:
                            try:
                                pipe.close()
                            except OSError:
                                pass
            for stream in sinks.values():
                try:
                    stream.close()
                except OSError:
                    pass


def _command(argv, repo, environment, directory):
    result = _capture(argv, repo, environment, directory)
    receipt = _store_json(directory / "result.json", result)
    return result, receipt


def _resources(repo, scratch):
    result = dict(system=platform.system(), machine=platform.machine(), errors=[])
    result["apis"] = {name: hasattr(os, name) for name in ("fork", "memfd_create", "O_NOFOLLOW", "O_DIRECTORY")}
    result["apis"]["fcntl_seals"] = fcntl is not None and all(
        hasattr(fcntl, name) for name in ("F_ADD_SEALS", "F_SEAL_WRITE", "F_SEAL_GROW", "F_SEAL_SHRINK"))
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        result["nofile"] = {"soft": soft, "hard": hard}
    except (AttributeError, OSError, ValueError) as exc:
        result["errors"].append({"observation": "RLIMIT_NOFILE", "error": type(exc).__name__})
    try:
        with os.scandir("/proc/self/fd") as entries:
            descriptors = sorted(int(entry.name) for entry in entries)
        result["fd_census"] = dict(descriptors=descriptors, count=len(descriptors),
                                   includes_census_directory_descriptor=True)
    except (OSError, ValueError) as exc:
        result["errors"].append({"observation": "/proc/self/fd", "error": type(exc).__name__})
    result["filesystems"] = {}
    for name, path in (("checkout", repo), ("scratch", scratch)):
        try:
            info = os.statvfs(path)
            result["filesystems"][name] = dict(available_bytes=info.f_bavail * info.f_frsize,
                                                available_inodes=info.f_favail)
        except (AttributeError, OSError) as exc:
            result["errors"].append({"observation": name + "_statvfs", "error": type(exc).__name__})
    return result


def _require_resources(measured):
    _need(not measured["errors"], "resource metadata is incomplete")
    _need(measured["system"] == "Linux" and measured["machine"] == "x86_64", "shared hosted platform prerequisite unavailable")
    _need(all(measured["apis"].values()), "shared source API prerequisite unavailable")
    _need(all(item["available_bytes"] > 0 and item["available_inodes"] > 0
              for item in measured["filesystems"].values()), "shared evidence storage prerequisite unavailable")


def _workflow_identity():
    names = ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB",
             "GITHUB_EVENT_NAME", "GITHUB_SHA", "GITHUB_REF", "GITHUB_WORKFLOW_SHA",
             "GITHUB_WORKFLOW_REF", "RUNNER_OS", "RUNNER_ARCH", "RUNNER_ENVIRONMENT")
    return {name: os.environ[name] for name in names if name in os.environ}


def _step_outputs(values):
    name = os.environ.get("GITHUB_OUTPUT")
    _need(name is not None, "platform step-output file is absent")
    output = _physical(name)
    with open(output, "ab", buffering=0) as stream:
        for key, value in values.items():
            _need("\n" not in value and "\r" not in value, "unsafe step-output value")
            _write_all(stream, (key + "=" + value + "\n").encode())
        stream.flush()


def _allocate(repo, selection, source):
    parent = _physical(os.environ.get("RUNNER_TEMP", ""), directory=True)
    _disjoint(repo, parent)
    root = Path(tempfile.mkdtemp(prefix="law-source-", dir=parent))
    _sync_directory(parent)  # Persist the new owned-root directory entry.
    (root / "setup").mkdir(mode=0o700)
    (root / "tmp").mkdir(mode=0o700)
    info = root.lstat()
    owner = dict(schema="law-source-owned-storage-v1", root=str(root),
                 repository=str(repo), device=info.st_dev, inode=info.st_ino,
                 uid=info.st_uid, selection=selection, source=source,
                 workflow=_workflow_identity())
    _store_json(root / "owner.json", owner, durable=True)
    _store_json(root / "setup/owned-storage.json", owner, durable=True)
    _step_outputs({"owned": "true", "root": str(root), "setup": str(root / "setup"),
                   "qualification": str(root / "qualification")})
    return root, owner


def _load_owned(repo, raw_root, expected_head, registry_sha256, ordinal_text):
    root = _physical(raw_root, directory=True)
    parent = _physical(os.environ.get("RUNNER_TEMP", ""), directory=True)
    _disjoint(repo, root)
    _need(root.parent == parent and root.name.startswith("law-source-"), "unowned output location")
    receipt = _file_receipt(root / "owner.json")
    raw = (root / "owner.json").read_bytes()
    _need(_sha(raw) == receipt["sha256"], "owned receipt changed")
    owner = json.loads(raw)
    info = root.lstat()
    _need(owner["schema"] == "law-source-owned-storage-v1" and owner["root"] == str(root)
          and owner["repository"] == str(repo) and owner["device"] == info.st_dev
          and owner["inode"] == info.st_ino and owner["uid"] == info.st_uid == os.getuid()
          and stat.S_IMODE(info.st_mode) == 0o700, "owned storage identity differs")
    selection = owner["selection"]
    _need(selection["head"] == expected_head and selection["registry"]["sha256"] == registry_sha256
          and selection["ordinal_text"] == ordinal_text and owner["workflow"] == _workflow_identity(),
          "owned storage request/workflow differs")
    for name in ("setup", "tmp"):
        child = _physical(root / name, directory=True)
        _need(child.lstat().st_uid == os.getuid(), "foreign storage child")
    return root, owner


def _current_source(repo, selection, expected_source):
    _admit_environment()
    fresh = _derive_selection(repo, selection["head"], selection["registry"]["sha256"], selection["ordinal_text"])
    _need(fresh == selection, "registry-derived selection moved")
    state, raw = _source_state(repo, selection)
    _require_clean(state, selection)
    _need(state == expected_source, "source/index identity moved")
    return state, raw


def _executables(environment):
    result = {}
    for name in ("python", "python3"):
        found = shutil.which(name, path=environment["PATH"])
        item = {"resolved": found}
        if found:
            physical = os.path.realpath(found)
            info = os.stat(physical)
            item.update(physical=physical, uid=info.st_uid, gid=info.st_gid,
                        mode=stat.S_IMODE(info.st_mode))
        result[name] = item
    return result


def _prepare(repo, selection):
    state, raw = _source_state(repo, selection)
    _require_clean(state, selection)
    root, owner = _allocate(repo, selection, state)
    try:
        return _prepare_owned(repo, selection, state, raw, root, owner)
    except (Exception, KeyboardInterrupt, SystemExit) as exc:
        try:
            _store_json(root / "setup/setup.incomplete.json", dict(scope=SCOPE, state="INCOMPLETE",
                        reason=str(exc), error_type=type(exc).__name__, selection=selection,
                        rows=[dict(ordinal=row["ordinal"], state="NOT_RUN", process_started=False,
                                   window_opened=False, reason="fixed preparation did not complete")
                              for row in selection["rows"]]))
        except (Exception, KeyboardInterrupt):
            pass
        raise


def _prepare_owned(repo, selection, state, raw, root, owner):
    setup = root / "setup"
    _save_state(setup, "opening", state, raw)
    initial = _resources(repo, root / "tmp")
    _store_json(setup / "resources-opening.json", initial)
    _require_resources(initial)
    inherited = _child_environment(root / "tmp", trusted=False)
    trusted = _child_environment(root / "tmp")
    operations = (
        ("apt-update", ["sudo", "apt-get", "update"], inherited),
        ("ripgrep", ["sudo", "apt-get", "install", "--yes", "ripgrep"], inherited),
        ("zopfli", ["python", "-m", "pip", "install", "--disable-pip-version-check", "--no-deps",
                     "--requirement", "requirements-release.txt"], inherited),
        ("launcher", ["sudo", "/usr/bin/python3.12", "-I", "-S", "-B", SETUP,
                       "--provision-hosted-launcher", "--offline"], trusted),
        ("bwrap-policy", ["sudo", "--preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT",
                           "/usr/bin/python3.12", "-I", "-S", "-B", SETUP,
                           "--provision-hosted-bwrap-policy"], trusted),
        ("transport", ["/usr/bin/python3.12", "-I", "-S", "-B", "-c",
                        'import runpy; runpy.run_path("tests/work-graph-continuity-cases.py")["require_host"]()',
                        "--require-supported-host"], trusted),
    )
    received = []
    for name, argv, environment in operations:
        _current_source(repo, selection, owner["source"])
        if name == "launcher":
            _store_json(setup / "qualification-python.json", _executables(trusted))
        result, receipt = _command(argv, repo, environment, setup / name)
        received.append(dict(name=name, result=receipt, returncode=result["returncode"]))
        _need(result["returncode"] == 0, "fixed prerequisite failed: " + name)
    closing, raw = _current_source(repo, selection, owner["source"])
    _save_state(setup, "closing", closing, raw)
    final_resources = _resources(repo, root / "tmp")
    _store_json(setup / "resources-closing.json", final_resources)
    _require_resources(final_resources)
    summary = _store_json(setup / "setup.json", dict(scope=SCOPE, selection=selection, operations=received))
    _store_bytes(setup / "setup.done", (summary["sha256"] + "\n").encode(), durable=True)
    return 0


def _intent(selection, row, directory, opening, closing=None):
    fields = dict(opened_at=selection["head"], closed_at=selection["head"] if closing else "none",
                  chain=directory.name, state="closed" if closing else "open",
                  opening_identity_receipt="opening/stdout.bin", opening_identity_sha256=opening["sha256"],
                  closing_identity_receipt="closing/stdout.bin" if closing else "none",
                  closing_identity_sha256=closing["sha256"] if closing else "none")
    lines = ["subject: LAW partial source observation", "command: " + json.dumps(row["argv"]),
             "scope: " + SCOPE, "verification_window:", "  - surfaces: [\"*\"]"]
    lines.extend("    " + key + ": " + value for key, value in fields.items())
    return ("\n".join(lines) + "\n").encode()


def _observe_row(repo, selection, source, row, directory, scratch, measured):
    before, raw = _current_source(repo, selection, source)
    directory.mkdir(mode=0o700)
    _store_json(directory / "resources.json", measured)
    opening_state = _save_state(directory, "opening", before, raw)
    environment = _child_environment(scratch)
    observer_environment = dict(environment, GIT_OPTIONAL_LOCKS="0",
                                IMPLEMENTAUDIT_WINDOW_SURFACES_JSON='["*"]')
    checker_environment = dict(environment, GIT_OPTIONAL_LOCKS="0")
    observer_argv = ["bash", OBSERVER, "window-identities", "--records", "--surfaces-env"]
    observed, opening_result = _command(observer_argv, repo, observer_environment, directory / "opening")
    _need(observed["returncode"] == 0, "opening source receipt failed")
    opening = observed["streams"]["stdout"]
    open_intent = directory / "launch-intent.open.md"
    open_receipt = _store_bytes(open_intent, _intent(selection, row, directory, opening))
    checked, open_check = _command(["bash", CHECKER, "--window", str(open_intent), "--now", selection["head"]],
                                   repo, checker_environment, directory / "opening-checker")
    _need(checked["returncode"] == 0, "opening window checker refused")
    _current_source(repo, selection, source)
    result = _capture(row["argv"], repo, environment, directory / "process")
    result.update(scope=SCOPE, ordinal=row["ordinal"], head=selection["head"], tree=selection["tree"])
    result_receipt = _store_json(directory / "result.json", result)
    chain_receipt = _store_bytes(directory / "chain.done", (result_receipt["sha256"] + "\n").encode())
    # Closing observations occur only after primary exit, both EOFs, sink close,
    # readback, completed result publication and the actual chain marker.
    after, raw = _source_state(repo, selection)
    closing_state = _save_state(directory, "closing", after, raw)
    _require_clean(after, selection)
    _need(after == before, "source/index changed during wrapper")
    _current_source(repo, selection, source)
    observed, closing_result = _command(observer_argv, repo, observer_environment, directory / "closing")
    _need(observed["returncode"] == 0, "closing source receipt failed")
    closing = observed["streams"]["stdout"]
    _need((opening["bytes"], opening["sha256"]) == (closing["bytes"], closing["sha256"]),
          "complete source identity receipts differ")
    closed_intent = directory / "launch-intent.closed.md"
    closed_receipt = _store_bytes(closed_intent, _intent(selection, row, directory, opening, closing))
    checked, closed_check = _command(["bash", CHECKER, "--window", str(closed_intent), "--now", selection["head"]],
                                     repo, checker_environment, directory / "closing-checker")
    _need(checked["returncode"] == 0, "closing window checker refused")
    _current_source(repo, selection, source)
    window = dict(scope=SCOPE, ordinal=row["ordinal"], result=result_receipt, chain=chain_receipt,
                  opening_source=opening_state, closing_source=closing_state,
                  opening_receipt=opening, closing_receipt=closing,
                  opening_observer=opening_result, closing_observer=closing_result,
                  opening_intent=open_receipt, closing_intent=closed_receipt,
                  opening_checker=open_check, closing_checker=closed_check, checker_returncode=0)
    window_receipt = _store_json(directory / "window-result.json", window)
    _store_bytes(directory / "qualification.done", (window_receipt["sha256"] + "\n").encode())
    return dict(ordinal=row["ordinal"], state="PASSED" if result["returncode"] == 0 else "FAILED",
                returncode=result["returncode"], directory=directory.name,
                result=result_receipt, window=window_receipt)


def _refuse73(selection, source, row, measured, directory):
    directory.mkdir(mode=0o700)
    _sync_directory(directory.parent)  # The refusal directory itself must survive.
    record = dict(scope=SCOPE, ordinal=73, state="NOT_RUN", process_started=False, window_opened=False,
                  reason="finite soft RLIMIT_NOFILE cannot hold 2197 new descriptors plus inherited descriptors",
                  required_new_descriptors=FD73_NEW, prerequisite_source=list(FD73_BASIS),
                  head=selection["head"], tree=selection["tree"], source=source, registry=selection["registry"],
                  selection_sha256=_sha(_json_bytes(selection)), row=row, measurement=measured)
    receipt = _store_json(directory / "not-run.json", record, durable=True)
    _need(_file_receipt(directory / "not-run.json") == {key: receipt[key] for key in ("bytes", "sha256")},
          "NOT_RUN binding readback failed")
    return dict(ordinal=73, state="NOT_RUN", directory=directory.name, record=receipt,
                reason=record["reason"], process_started=False, window_opened=False)


def _observe_sequence(repo, selection, source, directory, scratch):
    outcomes = []
    try:
        _store_json(directory / "selection.json", selection)
        for row in selection["rows"]:
            _current_source(repo, selection, source)
            measured = _resources(repo, scratch)
            _store_json(directory / ("resources-before-" + str(row["ordinal"]) + ".json"), measured)
            _require_resources(measured)
            row_directory = directory / ("row-" + str(row["ordinal"]))
            soft = measured["nofile"]["soft"]
            if row["ordinal"] == 73 and 0 <= soft <= FD73_NEW:
                # This sole continuation exception precedes any row process/window.
                outcome = _refuse73(selection, source, row, measured, row_directory)
                outcomes.append(outcome)
                continue
            outcomes.append(_observe_row(repo, selection, source, row, row_directory, scratch, measured))
        _current_source(repo, selection, source)
        final_resources = _resources(repo, scratch)
        _store_json(directory / "resources-final.json", final_resources)
        _require_resources(final_resources)
        passed = all(row["state"] == "PASSED" for row in outcomes)
        aggregate = dict(scope=SCOPE, state="PASSED" if passed else "FAILED", selection=selection,
                         workflow=_workflow_identity(), rows=outcomes, resources_final=final_resources)
        receipt = _store_json(directory / "aggregate.json", aggregate, durable=True)
        _store_bytes(directory / "aggregate.done", (receipt["sha256"] + "\n").encode(), durable=True)
        return 0 if passed else 1
    except (Exception, KeyboardInterrupt, SystemExit) as exc:
        completed = {row["ordinal"] for row in outcomes}
        for row in selection["rows"]:
            if row["ordinal"] not in completed:
                row_directory = directory / ("row-" + str(row["ordinal"]))
                outcome = dict(ordinal=row["ordinal"],
                               state="INCOMPLETE" if row_directory.exists() else "NOT_RUN",
                               reason="infrastructure/source/admission stop: " + type(exc).__name__)
                if not row_directory.exists():
                    outcome.update(process_started=False, window_opened=False)
                outcomes.append(outcome)
        try:
            _store_json(directory / "aggregate.incomplete.json", dict(scope=SCOPE, state="INCOMPLETE",
                        selection=selection, workflow=_workflow_identity(), rows=outcomes,
                        error_type=type(exc).__name__, reason=str(exc)))
        except (Exception, KeyboardInterrupt):
            pass
        return 2


def _observe(repo, root, owner):
    selection = owner["selection"]
    _current_source(repo, selection, owner["source"])
    summary = _file_receipt(root / "setup/setup.json")
    marker = _physical(root / "setup/setup.done").read_bytes()
    _need(marker == (summary["sha256"] + "\n").encode(), "setup completion binding differs")
    directory = root / "qualification"
    directory.mkdir(mode=0o700)  # Reuse is refused, even after an incomplete attempt.
    _sync_directory(root)
    return _observe_sequence(repo, selection, owner["source"], directory, root / "tmp")


def _finalize(repo, root, owner):
    _current_source(repo, owner["selection"], owner["source"])
    measured = _resources(repo, root / "tmp")
    _store_json(root / "setup/resources-finalizer.json", measured)
    result, _receipt = _command(
        ["sudo", "--preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT", "/usr/bin/python3.12",
         "-I", "-S", "-B", SETUP, "--finalize-hosted-bwrap-policy"],
        repo, _child_environment(root / "tmp"), root / "setup/finalizer")
    _current_source(repo, owner["selection"], owner["source"])
    return 0 if result["returncode"] == 0 else 1


def _arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("plan", "prepare", "observe", "finalize"))
    parser.add_argument("--head", required=True)
    parser.add_argument("--registry-sha256", required=True)
    parser.add_argument("--ordinals", required=True)
    parser.add_argument("--owned-root")
    arguments = parser.parse_args(argv)
    expected_options = ["--head", "--registry-sha256", "--ordinals"]
    if arguments.operation in ("observe", "finalize"):
        expected_options.append("--owned-root")
    _need(len(argv) == 1 + 2 * len(expected_options) and sorted(argv[1::2]) == sorted(expected_options),
          "operation arguments must occur exactly once as separate option/value pairs")
    _need(re.fullmatch(r"[0-9a-f]{40}", arguments.head) is not None, "invalid expected head")
    _need(re.fullmatch(r"[0-9a-f]{64}", arguments.registry_sha256) is not None, "invalid registry digest")
    _ordinals(arguments.ordinals)
    _need(bool(arguments.owned_root) == (arguments.operation in ("observe", "finalize")), "owned-root is operation-specific")
    return arguments


def _main(argv):
    _admit_environment()
    arguments = _arguments(argv)
    repo = _physical(Path(os.path.abspath(__file__)).parent.parent, directory=True)
    if arguments.operation in ("observe", "finalize"):
        root, owner = _load_owned(repo, arguments.owned_root, arguments.head,
                                  arguments.registry_sha256, arguments.ordinals)
        if arguments.operation == "finalize":
            # Admit uploads only after this entry's environment and owned paths
            # are received. Source drift can retain evidence but cannot run sudo.
            _step_outputs({"upload_admitted": "true"})
            return _finalize(repo, root, owner)
        return _observe(repo, root, owner)
    selection = _derive_selection(repo, arguments.head, arguments.registry_sha256, arguments.ordinals)
    if arguments.operation == "plan":
        selection["helper"] = dict(path=HELPER, **_file_receipt(Path(os.path.abspath(__file__))))
        print(_json_bytes(selection).decode(), end="")
        return 0
    return _prepare(repo, selection)


if __name__ == "__main__":
    def _interrupted(_signum, _frame):
        raise InterruptedError("qualification interrupted")

    signal.signal(signal.SIGTERM, _interrupted)
    try:
        raise SystemExit(_main(sys.argv[1:]))
    except (Exception, KeyboardInterrupt) as error:
        print("qualify-law-source: incomplete/refused: " + str(error), file=sys.stderr)
        raise SystemExit(2)
