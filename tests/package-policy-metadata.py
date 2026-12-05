#!/usr/bin/env python3
"""Constructed path/descriptor metadata controls; no Windows host qualification."""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = (ROOT / 'scripts/package-contract.py').read_bytes()
    spec = importlib.util.spec_from_file_location('policy_metadata_package', ROOT / 'scripts/package-contract.py')
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    materializer = next(n for n in ast.parse(source).body
                        if isinstance(n, ast.FunctionDef) and n.name == 'materialize_c02_source')
    capture_source = next(n for n in materializer.body
                          if isinstance(n, ast.FunctionDef) and n.name == 'capture_existing_policy')
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0),
                             copy.deepcopy(capture_source)], type_ignores=[])
    ast.fix_missing_locations(module)
    checks = []

    def check(name, condition):
        assert condition, name
        checks.append(name)

    with tempfile.TemporaryDirectory(prefix='policy-metadata-values-') as directory:
        actual = Path(directory) / 'route_request_policy.py'
        body = b'bounded source-policy fixture\n'
        actual.write_bytes(body)
        info = actual.stat()
        common = {key: getattr(info, key) for key in ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
                  'st_size', 'st_mtime_ns', 'st_ctime_ns')}

        def run(name, *, windows=False, version=(3, 12, 10), mutation=None, refuse=False):
            path = dict(common)
            descriptor = dict(common)
            if windows:
                path.update(st_ctime_ns=111, st_birthtime_ns=333, st_file_attributes=32)
                descriptor.update(st_ctime_ns=222, st_birthtime_ns=333, st_file_attributes=32)
            values = [dict(path), dict(descriptor), dict(descriptor), dict(path)]
            if mutation is not None:
                mutation(values)
            path_observations = iter([SimpleNamespace(**values[0]), SimpleNamespace(**values[3])])
            descriptor_observations = iter([SimpleNamespace(**values[1]), SimpleNamespace(**values[2])])

            class Subject:
                def lstat(self):
                    return next(path_observations)

                def __fspath__(self):
                    return str(actual)

            class OsView:
                name = 'nt' if windows else 'posix'

                def fstat(self, descriptor):
                    return next(descriptor_observations)

                def __getattr__(self, key):
                    return getattr(os, key)

            namespace = {'os': OsView(), 'stat': stat, 'Path': Path,
                         'ContractError': package.ContractError,
                         'sys': SimpleNamespace(platform='win32' if windows else 'linux',
                             implementation=SimpleNamespace(name='cpython'), version_info=version)}
            exec(compile(module, '<exact-existing-policy-capture>', 'exec'), namespace)
            try:
                result = namespace['capture_existing_policy'](Subject(), body)
            except package.ContractError:
                check(name, refuse)
                return None
            check(name, not refuse and result[2] == body)
            return result

        run('posix-identical-metadata')
        run('posix-path-ctime-drift', mutation=lambda v: v[3].update(st_ctime_ns=1), refuse=True)
        run('posix-descriptor-ctime-drift', mutation=lambda v: v[2].update(st_ctime_ns=1), refuse=True)
        run('posix-cross-api-ctime-mismatch', mutation=lambda v: (v[1].update(st_ctime_ns=1),
            v[2].update(st_ctime_ns=1)), refuse=True)
        qualified = run('qualified-windows-distinct-stable-ctimes', windows=True)
        run('windows-path-ctime-drift-still-refuses', windows=True,
            mutation=lambda v: v[3].update(st_ctime_ns=112), refuse=True)
        run('windows-descriptor-ctime-drift-still-refuses', windows=True,
            mutation=lambda v: v[2].update(st_ctime_ns=223), refuse=True)
        run('windows-birthtime-mismatch-refuses', windows=True,
            mutation=lambda v: v[1].update(st_birthtime_ns=334), refuse=True)
        run('windows-attribute-mismatch-refuses', windows=True,
            mutation=lambda v: v[1].update(st_file_attributes=34), refuse=True)
        run('windows-missing-birthtime-refuses', windows=True,
            mutation=lambda v: v[1].pop('st_birthtime_ns'), refuse=True)
        run('windows-noninteger-birthtime-refuses', windows=True,
            mutation=lambda v: v[1].update(st_birthtime_ns='333'), refuse=True)
        run('windows-missing-attributes-refuses', windows=True,
            mutation=lambda v: v[1].pop('st_file_attributes'), refuse=True)
        run('unqualified-windows-version-keeps-default-comparison', windows=True,
            version=(3, 12, 11), refuse=True)
        changed = run('later-stable-windows-capture-is-individually-valid', windows=True,
            mutation=lambda v: (v[1].update(st_ctime_ns=224), v[2].update(st_ctime_ns=224)))
        check('closing-proof-binds-descriptor-ctime-between-captures', qualified != changed)
    print(json.dumps({'scope': 'CONSTRUCTED_METADATA_SOURCE_CAPTURE_ONLY', 'controls': len(checks),
                      'passed': checks, 'package_owner_sha256': hashlib.sha256(source).hexdigest(),
                      'windows_operational_qualification': False, 'native_admission': False}, sort_keys=True))


if __name__ == '__main__':
    main()
