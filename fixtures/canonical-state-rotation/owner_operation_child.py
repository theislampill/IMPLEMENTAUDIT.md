#!/usr/bin/env python3
"""Fresh-exec actual claim-owner operation for in-process fault-injection and maintenance controls.

The calling fixture has already constructed its real repository, refs, store
and run root. This child starts a new interpreter, loads the subject's exact
claim owner from disk, applies only the named seam of the calling control and
runs one operation. Every product guard executes, including the frozen
process-peak memory bound, over this process's whole lifetime. Fixture-harness
modules are never imported here. The raw peak is reported; nothing is subtracted.
"""
from __future__ import annotations
import argparse
import atexit
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode = True


def descriptor(path):
    raw = Path(path).read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def claim_owner(scripts, name):
    spec = importlib.util.spec_from_file_location(name, Path(scripts) / 'claim-run-rotation.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def rotation_post_cas_failure(packet):
    """NativeCheckpointRotation: one constructed failure at the actual post-CAS readback."""
    owner = claim_owner(packet['scripts'], packet['module_name'])
    helper = owner.projection_helper()
    original = helper.read_canonical_generation
    armed = [True]

    def fail_once(repo, run_root, pointer):
        context = owner.discover(packet['controller'])
        current = owner.read_ref(repo, context['pointer_ref'])
        oid = owner.write_blob(context, owner.canonical(pointer))
        if current == oid and armed[0]:
            armed[0] = False
            raise RuntimeError('CONSTRUCTED_POST_CAS_NATIVE_CHECKPOINT_READBACK_FAILURE')
        return original(repo, run_root, pointer)

    helper.read_canonical_generation = fail_once
    context = owner.discover(packet['controller'])
    result = owner.run_canonical_rotation_v1(context, Path(packet['owner_map']), helper.calibration_contract_v1())
    return {'result': result, 'post_cas_point_executed': not armed[0]}


def _maintenance_owner(packet):
    """Load exact subject CLAIM/CSO/CAP owners with only the declared native observation seams."""
    owner = claim_owner(packet['scripts'], packet['module_name'])
    context = owner.discover(packet['controller'])
    owner._native_selection_v1(context)
    source = owner._NATIVE_PRIVATE_OWNER_V1
    if source is None:
        raise RuntimeError('expected selected native private owner')
    custody = source.FreshCanaryPosixCustodyV1()
    source.selected_custody_v1 = lambda selected: custody
    real_module = source._np_module
    episode = packet.get('episode')
    entitlement = bool(packet.get('entitlement', False))
    scanner_cli_version = packet.get('scanner_cli_version')
    loaded_cap = []

    def load_module(selected, basename, selected_custody=None):
        module = real_module(selected, basename, selected_custody)
        if basename == 'compaction-audit-pending.py':
            module.OBSERVATION._nonprotected_source_owner = lambda code: source
            if scanner_cli_version is not None:
                module.scan_source = lambda path, prefix=None, **kwargs: module._scan_source_unheld(
                    path, prefix, native_cli_version=scanner_cli_version)
            else:
                module.scan_source = lambda path, prefix=None, **kwargs: module._scan_source_unheld(path, prefix)
            if episode is not None:
                module.read_selected_accepted_episode_v1 = lambda *args, **kwargs: copy.deepcopy(episode)
            if entitlement:
                module._dg18_require_effect_entitlement_v1 = lambda *args: None
            loaded_cap.append(module)
        return module

    source._np_module = load_module
    if episode is not None:
        source._np_episode = lambda *args, **kwargs: copy.deepcopy(episode)
    return owner, context, source, loaded_cap


def _close_owner(owner):
    if owner._NATIVE_PRIVATE_PROFILE_V1 is not None:
        for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
            held.close()
        owner._NATIVE_PRIVATE_PROFILE_V1 = None


def maintenance_publish(packet):
    """Run publish_typed_pair_v1 under real CLAIM/CAP maintenance guards in a fresh interpreter."""
    owner, context, _, loaded_cap = _maintenance_owner(packet)
    try:
        fault = packet.get('fault')
        first_effect = []
        writes = []
        if fault == 'after-first-t3':
            original_blob, original_replace = owner.write_blob, owner._typed_replace_run_file
            pending_path = Path(packet['pending_path'])
            manifest_sha = packet['manifest_sha256']

            def write_blob(*args, **kwargs):
                if not first_effect:
                    state = json.loads(pending_path.read_bytes())
                    op = state.get('dg18_maintenance') or {}
                    cell = next((c for c in op.get('effects', []) if c.get('kind') == 'B1_BOUND'), None)
                    if cell is None:
                        raise AssertionError('actual CAP binding must precede the first CLAIM object write')
                    if cell['operands']['manifest_sha256'] != manifest_sha:
                        raise AssertionError('B1_BOUND manifest mismatch')
                    first_effect.append(copy.deepcopy(cell))
                return original_blob(*args, **kwargs)

            def replace(ctx, name, allowed, raw):
                value = original_replace(ctx, name, allowed, raw)
                writes.append(name)
                raise RuntimeError('CONSTRUCTED_INTERRUPTION_AFTER_FIRST_T3_WRITE')

            owner.write_blob = write_blob
            owner._typed_replace_run_file = replace
        elif fault == 'after-t2-before-t3':
            def stop_t3(*args, **kwargs):
                raise RuntimeError('CONSTRUCTED_AFTER_T2_BEFORE_T3')
            owner._typed_replace_run_file = stop_t3

        try:
            result = owner.publish_typed_pair_v1(context, Path(packet['facts']), packet['manifest_sha256'])
            return {'status': 'OK', 'result': result, 'first_effect': first_effect, 'writes': writes}
        except BaseException as exc:
            return {'status': 'EXC', 'exc_type': type(exc).__name__, 'exc_text': str(exc),
                    'first_effect': first_effect, 'writes': writes}
    finally:
        _close_owner(owner)


def maintenance_rotate(packet):
    """Run run_canonical_rotation_v1 under real CLAIM/CAP maintenance guards in a fresh interpreter."""
    owner, context, _, _ = _maintenance_owner(packet)
    try:
        helper = owner.projection_helper()
        if packet.get('window_calibration'):
            calibration = owner._selected_or_contract(context, helper)
            if calibration != helper.window_calibration_r2():
                raise AssertionError('expected window_calibration_r2')
        else:
            calibration = helper.calibration_contract_v1()
        encoding = packet.get('tokenizer_encoding')
        native_input = bool(packet.get('native_input', False))
        trace_calls = bool(packet.get('trace_window_custody', False))
        calls = {}
        sources = {}
        if trace_calls:
            selected_calls = {
                'count_rotation_tokens_v1': helper.count_rotation_tokens_v1,
                '_native_predecessor_scope_v1': owner._native_predecessor_scope_v1,
                '_native_ref_custody': owner._CUSTODY.GitReadScope._native_ref_custody,
                'absolute_path': owner._CUSTODY.absolute_path,
            }
            codes = {getattr(fn, '__wrapped__', fn).__code__: name for name, fn in selected_calls.items()}
            calls = {name: 0 for name in selected_calls}
            sources = {name: descriptor(code.co_filename) for code, name in codes.items()}
            def trace(frame, event, arg):
                if event == 'call' and frame.f_code in codes:
                    calls[codes[frame.f_code]] += 1
            prev = sys.getprofile()
            sys.setprofile(trace)
        try:
            result = owner.run_canonical_rotation_v1(
                context, Path(packet['owner_map']), calibration,
                tokenizer_encoding=Path(encoding) if encoding else None,
                native_input=native_input)
            return {'status': 'OK', 'result': result, 'calls': calls, 'sources': sources}
        except BaseException as exc:
            kernel_err = None
            if trace_calls:
                try:
                    owner._CUSTODY.kernel()
                except BaseException as kexc:
                    kernel_err = {'type': type(kexc).__name__, 'text': str(kexc)}
            return {'status': 'EXC', 'exc_type': type(exc).__name__, 'exc_text': str(exc),
                    'calls': calls, 'sources': sources, 'kernel_err': kernel_err}
        finally:
            if trace_calls:
                sys.setprofile(prev)
    finally:
        _close_owner(owner)


def maintenance_preflight(packet):
    """Run CAP post-d-preflight in a fresh interpreter with declared observation seams."""
    import contextlib
    owner, context, source, _ = _maintenance_owner(packet)
    try:
        if packet.get('live') is not None:
            live = packet['live']
            source._as_capture_v1 = lambda *args: copy.deepcopy(live)
            source._as_provider_guard_v1 = lambda *args: contextlib.nullcontext()
        custody = source.selected_custody_v1(None)
        helper = source._np_module(
            source._np_selection()['runtime_helpers']['bounded_source_owner.py'],
            'bounded_source_owner.py', custody)
        pending = helper.load_dg18_pending_owner_v1((source._np_selection(), custody), owner, source)
        try:
            result = pending.operate(Path(packet['store']), packet['session'],
                                     packet['owner_id'], packet['operation'], None)
            return {'status': 'OK', 'result': result}
        except BaseException as exc:
            return {'status': 'EXC', 'exc_type': type(exc).__name__, 'exc_text': str(exc)}
    finally:
        _close_owner(owner)


def maintenance_c02(packet):
    """Run C02 append + retired-owner run_c02_correction_v1 refusal in a fresh interpreter."""
    import types
    from unittest import mock
    owner, context, _, _ = _maintenance_owner(packet)
    try:
        fixture_dir = packet['fixture_dir']
        sys.path.insert(0, fixture_dir)
        saved_argv = sys.argv
        sys.argv = [sys.argv[0], '--repo-root', packet['root']]
        try:
            spec = importlib.util.spec_from_file_location(
                '_dg18_existing_c02_fixture', Path(fixture_dir) / 'c02_publication_test.py')
            correction_module = importlib.util.module_from_spec(spec)
            sys.modules['_dg18_existing_c02_fixture'] = correction_module
            spec.loader.exec_module(correction_module)
        finally:
            sys.argv = saved_argv
            sys.path.remove(fixture_dir)
        repo = Path(packet['repo'])
        scripts = Path(packet['scripts'])
        controller = packet['controller']
        def run_git(*args):
            res = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, check=False)
            if res.returncode != 0:
                raise RuntimeError(res.stderr.decode(errors='replace'))
            return res.stdout.decode().strip()
        def run_claim(*args):
            return subprocess.run(['bash', str(scripts / 'claim-run.sh'), *args],
                                  cwd=repo, capture_output=True, check=False)
        correction = correction_module.FreshCorrection(
            'test_distinct_fresh_transition_preserves_payload_and_original_receipt_shape')
        correction.owner, correction.context = owner, context
        correction.fixture = types.SimpleNamespace(
            repo=repo, scripts=scripts, git=run_git, claim=run_claim,
            blob=lambda raw: owner.write_blob(context, raw))
        correction.rotate = lambda: None
        with mock.patch.object(correction_module, 'CONTROLLER', controller):
            correction_module.CorrectionPublication.seed_correction(correction)
            with correction.fixture_owner():
                appended = correction.publish()
            correction.correction_oid = appended['record_oid']
            correction.correction = owner.decode_json(owner.read_blob(context['repo'], correction.correction_oid))
            correction.fresh_grant()
            correction.source['grant']['scope'].update(projection_generation_id='G0004', continuity_epoch='G0004')
            correction.write_source()
            _close_owner(owner)
            (scripts / 'compaction-source-owner-codex-app.py').unlink()
            refs_before = run_git('for-each-ref', '--format=%(refname) %(objectname)')
            objects_before = run_git('count-objects', '-v')
            pending_path = Path(packet['pending_path'])
            pending_before = pending_path.read_bytes()
            try:
                with correction.fixture_owner():
                    owner.run_c02_correction_v1(context, correction.correction_oid)
                return {'status': 'UNEXPECTED_OK', 'correction_oid': correction.correction_oid}
            except owner.RotationError as exc:
                return {
                    'status': 'REFUSED',
                    'exc_text': str(exc),
                    'correction_oid': correction.correction_oid,
                    'refs_unchanged': run_git('for-each-ref', '--format=%(refname) %(objectname)') == refs_before,
                    'objects_unchanged': run_git('count-objects', '-v') == objects_before,
                    'pending_unchanged': pending_path.read_bytes() == pending_before,
                }
    finally:
        _close_owner(owner)


def checkpoint_cut(packet):
    """Interrupt the real publisher after two completed replacements."""
    owner = claim_owner(Path(packet['scripts']), packet['module_name'])
    try:
        context = owner.discover(packet['controller'])
        replace = owner._typed_replace_run_file
        writes = []

        def cut(ctx, name, allowed, raw):
            result = replace(ctx, name, allowed, raw)
            if result == 'WRITTEN':
                writes.append([name, hashlib.sha256(raw).hexdigest()])
                if len(writes) == 2:
                    raise owner.TypedPublicationRefusal('CONSTRUCTED_LOST_PUBLICATION_REPLY')
            return result

        owner._typed_replace_run_file = cut
        try:
            owner.publish_typed_pair_v1(context, Path(packet['facts']), packet['manifest_sha256'])
        except owner.TypedPublicationRefusal as error:
            if error.code != 'CONSTRUCTED_LOST_PUBLICATION_REPLY' or len(writes) != 2:
                raise
            return writes
        raise AssertionError('publisher did not reach the required interruption')
    finally:
        _close_owner(owner)


MODES = {
    'checkpoint-cut': checkpoint_cut,
    'rotation-post-cas-failure': rotation_post_cas_failure,
    'maintenance-publish': maintenance_publish,
    'maintenance-rotate': maintenance_rotate,
    'maintenance-preflight': maintenance_preflight,
    'maintenance-c02': maintenance_c02,
}


class FreshExecLauncher:
    """Tiny pre-growth child spawner so Linux fork+execve does not inherit heavy harness ru_maxrss."""

    def __init__(self):
        self._proc = subprocess.Popen(
            [sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--launcher'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1,
        )
        atexit.register(self.close)

    def run(self, argv, *, log_path=None, timeout=120):
        if self._proc is None or self._proc.poll() is not None:
            raise RuntimeError('fresh-exec launcher is not running')
        req = {'argv': [str(a) for a in argv], 'timeout': timeout,
               'log_path': str(log_path) if log_path is not None else None}
        self._proc.stdin.write(json.dumps(req, sort_keys=True) + '\n')
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        if not line:
            raise RuntimeError('fresh-exec launcher exited unexpectedly')
        return json.loads(line)

    def close(self):
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin is not None:
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.SubprocessError:
            proc.kill()
            proc.wait(timeout=5)
        finally:
            proc.stdout.close()


def _run_launcher_loop():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        log_path = req.get('log_path')
        timeout = req.get('timeout', 120)
        if log_path:
            with open(log_path, 'xb') as log:
                res = subprocess.run(req['argv'], stdout=log, stderr=subprocess.STDOUT,
                                     timeout=timeout, check=False)
            reply = {'returncode': res.returncode, 'stderr': ''}
        else:
            res = subprocess.run(req['argv'], capture_output=True, timeout=timeout, check=False)
            reply = {'returncode': res.returncode,
                     'stderr': res.stderr.decode('utf-8', errors='replace')[:8192]}
        sys.stdout.write(json.dumps(reply, sort_keys=True) + '\n')
        sys.stdout.flush()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', action='store_true')
    parser.add_argument('--packet', type=Path)
    parser.add_argument('--result', type=Path)
    args = parser.parse_args()
    if args.launcher:
        return _run_launcher_loop()
    if args.packet is None or args.result is None:
        raise SystemExit('--packet and --result are required unless --launcher is set')
    packet = json.loads(args.packet.read_bytes())
    os.chdir(Path(packet['repo']).resolve(strict=True))
    for expected in packet['source_files']:
        if descriptor(expected['path']) != expected:
            raise SystemExit('owner operation child: source preimage changed: ' + expected['path'])
    started, code = time.monotonic(), 0
    try:
        value = {'value': MODES[packet['mode']](packet)}
    except BaseException:
        import traceback
        code, value = 1, {'error': traceback.format_exc()}
    import resource
    value.update(schema='implementaudit.fixture-owner-operation-child.v1', mode=packet['mode'],
                 raw_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 wall_seconds=time.monotonic() - started, returncode=code,
                 scope='FRESH_EXEC_ACTUAL_CLAIM_OWNER_NAMED_SEAM_ONLY_NO_PEAK_SUBTRACTION',
                 child_source=descriptor(Path(__file__).resolve()))
    with args.result.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')
    return code


if __name__ == '__main__':
    raise SystemExit(main())
