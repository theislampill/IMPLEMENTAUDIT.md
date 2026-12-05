#!/usr/bin/env python3
"""Source-only C02 composition controls for its newly shared ordinary policy.

Temporary local Git fixtures contain actual source bytes. No composed program,
native operation, route custody, installation or qualification campaign runs.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def main():
    spec = importlib.util.spec_from_file_location('ordinary_source_package', ROOT / 'scripts/package-contract.py')
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    checks = []

    def check(name, condition):
        assert condition, name
        checks.append(name)

    environment = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_SYSTEM=os.devnull,
                       GIT_CONFIG_GLOBAL=os.devnull)
    with tempfile.TemporaryDirectory(prefix='ordinary-source-composition-') as directory:
        base = Path(directory)
        source = base / 'source'
        source.mkdir()
        hook_directory = base / 'empty-hooks'
        hook_directory.mkdir()

        def git(*arguments, cwd=source):
            return subprocess.check_output(['git', '-c', 'core.hooksPath=' + str(hook_directory),
                '-c', 'user.name=Source Fixture', '-c', 'user.email=source-fixture@example.invalid',
                *arguments], cwd=cwd, env=environment, stderr=subprocess.PIPE)

        paths = {'skills/implementaudit/scripts/' + name for name in package.C02_CORE_SCRIPTS}
        policy_relative = 'skills/implementaudit/scripts/route_request_policy.py'
        paths.add(policy_relative)
        destinations = set()
        for group, names in package.C02_SOURCE_GROUPS.items():
            prefix = 'source-peers/' + group + '/'
            paths.add(prefix + 'SOURCE_MANIFEST.json')
            for name in names:
                folder = 'references' if name == 'route-obligations.md' else 'scripts'
                relative = 'skills/implementaudit/' + folder + '/' + name
                destinations.add(relative)
                paths.add(prefix + relative)
        for relative in sorted(paths):
            original = ROOT / relative
            target = source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(original.read_bytes())
            target.chmod(stat.S_IMODE(original.stat().st_mode))
        # Keep the empty reference directory in the clean Git fixture.
        reference = source / 'skills/implementaudit/references/fixture-source-only.md'
        reference.parent.mkdir(parents=True, exist_ok=True)
        reference.write_text('Source composition fixture only.\n')
        git('init', '-q')
        git('add', '.')
        git('commit', '-q', '-m', 'Temporary source-only projection control')
        source_identity = package.source_identity(source)
        check('source-fixture-is-clean-and-committed', source_identity['worktree_state'] == 'clean')
        modes = ['unchanged', 'same-bytes-new-inode']
        if hasattr(os, 'mkfifo'):
            modes.append('fifo')
        for mode in modes:
            target = base / mode
            git('clone', '-q', '--no-hardlinks', str(source), str(target), cwd=base)
            policy = target / policy_relative
            original = policy.read_bytes()
            before = policy.stat()
            before_identity = (before.st_dev, before.st_ino)
            calls = 0
            original_identity = package.source_identity

            def observe_identity(path):
                nonlocal calls
                value = original_identity(path)
                if path == target:
                    calls += 1
                    if calls == 2 and mode != 'unchanged':
                        if mode == 'same-bytes-new-inode':
                            replacement = policy.with_name('replacement.tmp')
                            replacement.write_bytes(original)
                            replacement.replace(policy)
                        else:
                            policy.unlink()
                            os.mkfifo(policy)
                return value

            with patch.object(package, 'source_identity', side_effect=observe_identity), \
                    contextlib.redirect_stdout(io.StringIO()):
                try:
                    package.materialize_c02_source(source, target)
                except package.ContractError as exc:
                    if mode == 'unchanged':
                        raise
                    check(mode + '-closing-source-refusal', 'reused ordinary policy' in str(exc))
                else:
                    check('unchanged-exact-policy-reuse-succeeds', mode == 'unchanged')
            after = policy.lstat()
            if mode == 'unchanged':
                check('unchanged-policy-keeps-original-physical-identity',
                      (after.st_dev, after.st_ino) == before_identity and policy.read_bytes() == original)
                check('unchanged-composition-materializes-only-exact-peer-bytes', all(
                    (target / relative).read_bytes() == (ROOT / ('source-peers/' + group + '/' + relative)).read_bytes()
                    for group, names in package.C02_SOURCE_GROUPS.items()
                    for relative in ['skills/implementaudit/' + ('references/' if name == 'route-obligations.md' else 'scripts/') + name
                                     for name in names]))
            else:
                check(mode + '-newly-created-members-only-rolled-back',
                      all(not (target / relative).exists() for relative in destinations - {policy_relative}))
                if mode == 'same-bytes-new-inode':
                    check('replacement-policy-is-never-overwritten-or-unlinked',
                          (after.st_dev, after.st_ino) != before_identity and policy.read_bytes() == original)
                else:
                    check('fifo-replacement-is-never-opened-blocking-or-unlinked', stat.S_ISFIFO(after.st_mode))
            check(mode + '-preexisting-core-source-unchanged', all(
                (target / 'skills/implementaudit/scripts' / name).read_bytes()
                == (source / 'skills/implementaudit/scripts' / name).read_bytes()
                for name in package.C02_CORE_SCRIPTS))
            check(mode + '-source-head-unchanged', package.git_output(target, 'rev-parse', 'HEAD') == source_identity['commit'])
    print(json.dumps({'scope': 'TEMPORARY_GIT_SOURCE_COMPOSITION_ONLY', 'controls': len(checks),
                      'passed': checks, 'package_owner_sha256': hashlib.sha256((ROOT / 'scripts/package-contract.py').read_bytes()).hexdigest(),
                      'native_program_executed': False, 'route_custody_created': False,
                      'installation': False}, sort_keys=True))


if __name__ == '__main__':
    main()
