#!/usr/bin/env python3
"""Test-only finite source-fence checks; no route operation or host admission.

The caller owns independent artifact/source selection. Pass its already captured
(physical path, immutable bytes, path-stat identity) tuple. A test-computed hash
is not package provenance. All mutations below affect temporary fixture copies.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import types


def path_identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def cross_api_identity(info):
    if (os.name == 'nt' and sys.platform == 'win32'
            and sys.implementation.name == 'cpython' and sys.version_info[:3] == (3, 12, 10)):
        birth, attributes = getattr(info, 'st_birthtime_ns', None), getattr(info, 'st_file_attributes', None)
        if type(birth) is not int or type(attributes) is not int:
            raise AssertionError('qualified Windows capture metadata is unavailable')
        return (*path_identity(info)[:-1], birth, attributes)
    return path_identity(info)


def capture_selected_source(path):
    """Receive physical consistency; the wrapper supplies independent selection."""
    path = Path(path).absolute()
    for ancestor in path.parents:
        info = ancestor.lstat()
        assert stat.S_ISDIR(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    assert not getattr(before, 'st_file_attributes', 0) & 0x400 and before.st_size <= 512 * 1024
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        opened = os.fstat(stream.fileno()); raw = stream.read(512 * 1024 + 1); after = os.fstat(stream.fileno())
    current = path.lstat()
    assert path_identity(before) == path_identity(current)
    assert path_identity(opened) == path_identity(after)
    assert cross_api_identity(before) == cross_api_identity(opened) == cross_api_identity(after) == cross_api_identity(current)
    assert len(raw) == before.st_size and len(raw) <= 512 * 1024
    return path, raw, path_identity(current)


def run_source_fence_checks(selected):
    """Return finite pure/import/help results for one selected role's own bytes."""
    path, raw, original_identity = selected
    path = Path(path)
    assert type(raw) is bytes and type(original_identity) is tuple and len(original_identity) == 7
    assert capture_selected_source(path) == (path, raw, original_identity)
    tree = ast.parse(raw)
    assignments = {target.id: node.value for node in tree.body if isinstance(node, ast.Assign)
                   for target in node.targets if isinstance(target, ast.Name)}
    policy_bytes = ast.literal_eval(assignments['_ROUTE_REQUEST_POLICY_BYTES'])
    policy_sha = ast.literal_eval(assignments['_ROUTE_REQUEST_POLICY_SHA256'])
    policy_capture = capture_selected_source(path.with_name('route_request_policy.py'))
    policy = policy_capture[1]
    assert (len(policy), hashlib.sha256(policy).hexdigest()) == (policy_bytes, policy_sha)
    source_sha = hashlib.sha256(raw).hexdigest()
    old = b'implementaudit.route-transaction-result.v1'
    assert raw.count(old) == 1
    semantic = raw.replace(old, b'implementaudit.route-transaction-result.v2')
    rows = []

    def add(name, passed, **details):
        rows.append({'name': name, 'passed': passed, **details})

    with tempfile.TemporaryDirectory(prefix='route-source-fence-') as temporary:
        root = Path(temporary).resolve()

        def fixture(name):
            directory = root / name; directory.mkdir()
            physical = directory / path.name; physical.write_bytes(raw)
            (directory / 'route_request_policy.py').write_bytes(policy)
            return physical, path_identity(physical.lstat())

        def module(name, physical, receipt):
            result = types.ModuleType('_source_fence_' + name)
            result.__file__ = str(physical)
            result.__package__ = None; result.__spec__ = None
            if receipt is not ...:
                result._R0033_RECEIVED_SOURCE_V1 = receipt
            sys.modules[result.__name__] = result
            return result

        def execute(subject, physical):
            exec(compile(raw, str(physical), 'exec', dont_inherit=True,
                         optimize=sys.flags.optimize), subject.__dict__)

        def before(name, mutation=None, receipt_kind='selected'):
            physical, identity = fixture(name)
            receipt = (str(physical), raw, identity)
            if mutation == 'semantic': physical.write_bytes(semantic)
            if mutation == 'comment': physical.write_bytes(raw + b'\n# selected-source comment drift\n')
            if mutation == 'inode':
                replacement = physical.with_suffix('.replacement'); replacement.write_bytes(raw); replacement.replace(physical)
            if mutation == 'symlink':
                target = physical.with_suffix('.target'); target.write_bytes(raw); physical.unlink()
                try: physical.symlink_to(target)
                except (NotImplementedError, OSError) as exc:
                    add(name, None, status='UNSUPPORTED_PLATFORM_CONTROL', detail=type(exc).__name__); return
            if mutation == 'hardlink':
                try: os.link(physical, physical.with_suffix('.link'))
                except (NotImplementedError, OSError) as exc:
                    add(name, None, status='UNSUPPORTED_PLATFORM_CONTROL', detail=type(exc).__name__); return
            if receipt_kind == 'malformed': receipt = None
            if receipt_kind == 'absent': receipt = ...
            if receipt_kind == 'relabelled': receipt = (str(physical), semantic, path_identity(physical.lstat()))
            subject = module(name, physical, receipt); refusal = None
            try: execute(subject, physical)
            except (ImportError, OSError) as exc: refusal = str(exc)
            policy_started = subject.__name__ + '.route_request_policy' in sys.modules
            if name == 'exact_received':
                add(name, refusal is None and policy_started
                    and subject._ROUTE_LOAD_IDENTITY_V1[:4] == (str(physical), len(raw), source_sha, identity)
                    and subject._ROUTE_LOAD_IDENTITY_V1[5] == 'received-buffer'
                    and subject.file_digest(physical) == 'sha256:' + source_sha)
                try: subject._capture_route_load_identity_v1(); frame_refused = False
                except ImportError: frame_refused = True
                add('actual_module_frame_required', frame_refused)
            elif name == 'bare_comment_ceiling':
                equal = compile(raw, str(physical), 'exec', dont_inherit=True, optimize=sys.flags.optimize) == compile(
                    physical.read_bytes(), str(physical), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
                add(name, refusal is None and policy_started and equal
                    and subject._ROUTE_LOAD_IDENTITY_V1[5] == 'compiled-code-and-physical-snapshot',
                    ceiling='No initial exact-original-comment-byte proof; independent caller remains required.')
            else:
                add(name, refusal is not None and not policy_started, refusal=refusal, policy_started=policy_started)

        before('exact_received')
        before('semantic_before_entry', 'semantic')
        before('comment_before_entry', 'comment')
        before('same_bytes_new_inode_before_entry', 'inode')
        before('malformed_received_tuple', receipt_kind='malformed')
        before('fresh_disk_tuple_cannot_relabel_executing_code', 'semantic', 'relabelled')
        before('bare_comment_ceiling', 'comment', 'absent')
        before('symlink_before_entry', 'symlink')
        before('hardlink_before_entry', 'hardlink')

        for name, change in (('comment_closing', 'comment'), ('same_bytes_new_inode_closing', 'inode')):
            physical, identity = fixture(name)
            subject = module(name, physical, (str(physical), raw, identity)); execute(subject, physical)
            assert subject._route_own_source_digest_v1() == 'sha256:' + source_sha
            if change == 'comment': physical.write_bytes(raw + b'\n# closing source drift\n')
            else:
                replacement = physical.with_suffix('.replacement'); replacement.write_bytes(raw); replacement.replace(physical)
            out = io.StringIO(); code = None
            with contextlib.redirect_stdout(out):
                try: subject._route_own_source_digest_v1()
                except SystemExit as exc: code = exc.code
            result = json.loads(out.getvalue()) if out.getvalue() else {}
            add(name, code == 2 and result.get('status') == 'UNAVAILABLE' and result.get('advance_allowed') is False)

        # Observe the injected reparse marker at the actual non-following stat
        # interface. Supporting both APIs keeps this finite across Python hosts.
        physical, identity = fixture('reparse_metadata')
        subject = module('reparse_metadata', physical, (str(physical), raw, identity))
        real_stat, real_lstat = os.stat, os.lstat; hits = []; refusal = None
        def altered(info, current):
            if os.fspath(current) == str(physical):
                hits.append(str(current))
                values = {key: getattr(info, key) for key in dir(info) if key.startswith('st_')}
                values['st_file_attributes'] = 0x400
                return types.SimpleNamespace(**values)
            return info
        def patched_stat(current, *args, **kwargs):
            info = real_stat(current, *args, **kwargs)
            return altered(info, current) if kwargs.get('follow_symlinks') is False else info
        def patched_lstat(current, *args, **kwargs):
            return altered(real_lstat(current, *args, **kwargs), current)
        os.stat, os.lstat = patched_stat, patched_lstat
        try:
            try: execute(subject, physical)
            except (ImportError, OSError) as exc: refusal = str(exc)
        finally: os.stat, os.lstat = real_stat, real_lstat
        add('reparse_metadata', bool(hits) and refusal is not None
            and subject.__name__ + '.route_request_policy' not in sys.modules, scope='observed synthetic metadata injection')

        for name, fifo in (('captured_help', False), ('bounded_fifo_cli_refusal', True)):
            if fifo and not hasattr(os, 'mkfifo'):
                add(name, None, status='UNSUPPORTED_PLATFORM_CONTROL'); continue
            physical, identity = fixture(name)
            if fifo:
                physical.unlink(); os.mkfifo(physical)
            bridge = ("import hashlib,sys,types; "
                f"path={str(physical)!r}; identity={identity!r}; raw=sys.stdin.buffer.read({len(raw)+1}); "
                f"assert len(raw)=={len(raw)} and hashlib.sha256(raw).hexdigest()=={source_sha!r}; "
                "module=types.ModuleType('__main__'); module.__file__=path; module.__package__=None; module.__spec__=None; "
                "module._R0033_RECEIVED_SOURCE_V1=(path,raw,identity); sys.modules['__main__']=module; "
                "sys.argv=[path,'--help']; "
                "exec(compile(raw,path,'exec',dont_inherit=True,optimize=sys.flags.optimize),module.__dict__)")
            try:
                result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', bridge],
                    input=raw, capture_output=True, timeout=10, check=False)
                passed = (result.returncode == 2 and not result.stdout and b'Traceback' not in result.stderr) if fifo else (
                    result.returncode == 0 and result.stdout.startswith(b'usage: ') and not result.stderr)
                add(name, passed, returncode=result.returncode, stdout_bytes=len(result.stdout), stderr_bytes=len(result.stderr))
            except subprocess.TimeoutExpired:
                add(name, False, status='BOUNDED_PROCESS_TIMEOUT')

    assert capture_selected_source(path) == selected
    assert capture_selected_source(policy_capture[0]) == policy_capture
    return {'schema': 'r0034.route-source-fence-tests.v1', 'source_sha256': source_sha,
            'source_bytes': len(raw), 'results': rows,
            'pass': sum(row['passed'] is True for row in rows),
            'fail': sum(row['passed'] is False for row in rows),
            'unsupported': sum(row['passed'] is None for row in rows),
            'scope': 'Selected source component tests only; no route lifecycle, package provenance, host profile or native qualification.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('route', type=Path)
    parser.add_argument('--expected-sha256', required=True, help='independently selected source pin supplied by the existing wrapper')
    args = parser.parse_args()
    selected = capture_selected_source(args.route)
    if hashlib.sha256(selected[1]).hexdigest() != args.expected_sha256:
        raise SystemExit('selected route source differs before tests')
    result = run_source_fence_checks(selected)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 1 if result['fail'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
