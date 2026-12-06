#!/usr/bin/env python3
"""Actual standalone caller controls over the current ordinary package projection.

Only the full-owner comparison adds repository peer resources to its disposable
fixture. These controls do not select a host or issue route custody.
"""
import contextlib
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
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
    package = load('standalone_caller_package', ROOT / 'scripts/package-contract.py')
    contract = package.load_json(ROOT / package.CONTRACT_PATH)
    entries = package.artifact_payload_entries(ROOT, 'standalone_compatibility', contract)
    ordinary = os.environ.get('R0034_ORDINARY_PROJECTION')
    route_name = 'route-ordinary.py' if ordinary else 'route-transaction.py'
    if ordinary:
        emitted = {name: data for name, data, _ in entries}
        assert emitted['scripts/' + route_name] == Path(ordinary).read_bytes()
        assert 'scripts/route-transaction.py' not in emitted
        assert 'references/route-obligations.md' not in emitted
    else:
        # Compare the full repository owner with the same package fixture;
        # its declared full reference is added only for this constructed test.
        peers = {
            'scripts/route-transaction.py': 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py',
            'references/route-obligations.md': 'source-peers/native-runtime/skills/implementaudit/references/route-obligations.md',
        }
        assert not set(peers).intersection(name for name, _, _ in entries)
        entries.extend((name, (ROOT / source).read_bytes(), 0o755 if name.startswith('scripts/') else 0o644)
                       for name, source in peers.items())
    inventory = package.inventory_bytes('standalone_compatibility', contract,
                                        package.source_identity(ROOT), entries)
    # Receive the producer expectation before creating or inspecting the target.
    expected = hashlib.sha256(inventory).hexdigest()
    results = []

    def check(name, condition):
        assert condition, name
        results.append(name)

    def refused(name, operation, message):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            try:
                operation()
            except SystemExit as exc:
                assert exc.code == 2, (name, exc.code, output.getvalue())
            else:
                raise AssertionError(name + ': unexpectedly succeeded')
        value = json.loads(output.getvalue())
        check(name, message in value['error'] and value['advance_allowed'] is False)

    with tempfile.TemporaryDirectory(prefix='ordinary-standalone-caller-') as raw:
        target = Path(raw) / 'skills' / 'skill-current-candidate'
        for name, data, mode in [*entries, (package.INVENTORY_NAME, inventory, 0o644)]:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(mode)
        route = load('standalone_caller_route', target / 'scripts' / route_name)
        bound = {}
        child, path = route.child_delivery_bytes('audit-assess', identity_inputs=bound,
                                                 expected_inventory_sha256=expected)
        check('initial-independent-selection', child == (target / 'internal-procedures/audit-assess.md').read_bytes()
              and path == target / 'internal-procedures/audit-assess.md')
        check('inventory-retained-in-existing-source-map',
              bound['IMPLEMENTAUDIT_INVENTORY.json'] == 'sha256:' + expected)
        check('current-budget-metadata-consumed', 'budget_revision' in json.loads((target / package.PACKAGE_NAME).read_text()))
        check('retained-expectation-needs-no-new-caller-pin',
              route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound) == (child, path))
        with patch.object(route, 'child_delivery_bytes', side_effect=AssertionError('child delivery')):
            check('package-only-selection-has-no-child-resolution',
                  route.verify_selected_standalone_package(None, expected) == bound)
            check('retained-package-only-selection-has-no-child-resolution',
                  route.verify_selected_standalone_package(bound, None) == bound)
        refused('package-only-selection-needs-independent-expectation',
                lambda: route.verify_selected_standalone_package(None, None),
                'requires an independently received inventory')
        for name, peer in [('reserved-canonical-peer', target.parent / 'implementaudit'),
                           ('reserved-plugin-peer', Path(raw) / 'plugins' / 'implementaudit')]:
            peer.mkdir(parents=True)
            refused('package-only-' + name, lambda: route.verify_selected_standalone_package(None, expected),
                    'ambiguous aliased standalone')
            peer.rmdir()
        original_close = route._close_resolver_capture
        for name, peer in [('canonical', target.parent / 'implementaudit'),
                           ('plugin', Path(raw) / 'plugins' / 'implementaudit')]:
            def introduce_peer(*args):
                peer.mkdir(parents=True)
                return original_close(*args)
            try:
                with patch.object(route, '_close_resolver_capture', side_effect=introduce_peer):
                    refused('package-only-closing-' + name + '-peer',
                            lambda: route.verify_selected_standalone_package(None, expected),
                            'ambiguous aliased standalone')
            finally:
                peer.rmdir()
        refused('missing-initial-pin', lambda: route.child_delivery_bytes('audit-assess'),
                'requires --expected-inventory-sha256')
        refused('wrong-initial-pin', lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256='0' * 64),
                'inventory differs from the independently received selection')
        refused('new-pin-cannot-rebind-retained-route',
                lambda: route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound,
                                                    expected_inventory_sha256='0' * 64),
                'cannot rebind an existing route')
        refused('partial-retained-metadata',
                lambda: route.child_delivery_bytes('audit-assess', expected_identity_inputs={
                    'IMPLEMENTAUDIT_INVENTORY.json': 'sha256:' + expected}), 'metadata expectation is incomplete')
        refused('malformed-retained-pin',
                lambda: route.child_delivery_bytes('audit-assess', expected_identity_inputs={
                    **bound, 'IMPLEMENTAUDIT_INVENTORY.json': expected}), 'inventory expectation is malformed')

        original_capture = route._resolver_capture_call
        observed_pins = []
        def observe_capture(*args):
            observed_pins.append(('capture', args[1]))
            return original_capture(*args)
        def observe_close(*args):
            observed_pins.append(('close', args[1]))
            return original_close(*args)
        route._resolver_capture_call = observe_capture
        route._close_resolver_capture = observe_close
        check('opening-and-closing-capture-use-retained-pin',
              route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound) == (child, path)
              and observed_pins == [('capture', expected), ('close', expected)])
        route._resolver_capture_call = original_capture
        route._close_resolver_capture = original_close

        inventory_path = target / package.INVENTORY_NAME
        inventory_path.write_bytes(inventory + b' ')
        refused('target-repin-does-not-replace-custody',
                lambda: route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound),
                'inventory differs from the independently received selection')
        inventory_path.write_bytes(inventory)

        resolver = target / 'scripts/resolve-internal-skill.py'
        original_bytes = resolver.read_bytes()
        marker = Path(raw) / 'unexpected-execution'
        replacement = ('from pathlib import Path\nPath(' + repr(str(marker)) + ').write_text("executed")\nprint('
                       + repr(str(path)) + ')\n').encode()
        resolver.write_bytes(replacement)
        refused('retained-source-drift-refuses-before-execution',
                lambda: route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound),
                'source differs from the retained route package before resolution')
        refused('initial-source-drift-refuses-before-execution',
                lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=expected),
                'captured resolver differs from the independently selected inventory')
        check('drifted-implementation-never-executed', not marker.exists())
        resolver.write_bytes(original_bytes)
        original_snapshot = route.child_delivery_snapshot
        replaced = False
        def replace_after_capture(selected, label, **kwargs):
            nonlocal replaced
            captured = original_snapshot(selected, label, **kwargs)
            if selected == resolver and not replaced:
                replaced = True
                resolver.write_bytes(replacement)
            return captured
        route.child_delivery_snapshot = replace_after_capture
        refused('path-substitution-after-capture',
                lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=expected),
                'standalone member differs from the selected inventory')
        check('substituted-implementation-never-executed', replaced and not marker.exists())
        route.child_delivery_snapshot = original_snapshot
        # A different selected implementation retains the existing CLI path.
        # Build its new expectation from producer entries before updating the
        # disposable target; neither old custody nor a target self-hash selects it.
        fallback_bytes = original_bytes + b'\n# selected compatibility implementation\n'
        fallback_entries = [(name, fallback_bytes if name == 'scripts/resolve-internal-skill.py' else data, mode)
                            for name, data, mode in entries]
        fallback_inventory = package.inventory_bytes('standalone_compatibility', contract,
            package.source_identity(ROOT), fallback_entries)
        fallback_pin = hashlib.sha256(fallback_inventory).hexdigest()
        resolver.write_bytes(fallback_bytes)
        inventory_path.write_bytes(fallback_inventory)
        original_run = route.subprocess.run
        fallback_calls = []
        def observe_fallback(command, **kwargs):
            fallback_calls.append((command, kwargs.get('input')))
            return original_run(command, **kwargs)
        route.subprocess.run = observe_fallback
        check('selected-compatibility-resolver-uses-captured-cli',
              route.child_delivery_bytes('audit-assess', expected_inventory_sha256=fallback_pin) == (child, path))
        route.subprocess.run = original_run
        check('compatibility-cli-isolated-and-pinned-both-passes',
              len(fallback_calls) == 2 and all(command[1:4] == ['-I', '-B', '-c']
                  and command[-2:] == ['audit-assess', fallback_pin]
                  and captured == fallback_bytes for command, captured in fallback_calls))
        with patch.object(route, 'child_delivery_bytes', side_effect=AssertionError('child delivery')):
            check('explicit-compatibility-package-only-capability',
                  route.verify_selected_standalone_package(None, fallback_pin)['IMPLEMENTAUDIT_INVENTORY.json']
                  == 'sha256:' + fallback_pin)
        # Two valid observations must still refer to the original physical
        # subject. Equal bytes in a newly replaced inode cannot rebase it.
        for member in ('internal-procedures/audit-assess.md', package.PACKAGE_NAME):
            capture_calls = []
            changed = target / member
            old_bytes, old_inode = changed.read_bytes(), changed.stat().st_ino
            def replace_between_proofs(*args):
                observation = original_capture(*args)
                capture_calls.append(observation[2])
                if len(capture_calls) == 1:
                    replacement_path = changed.with_name(changed.name + '.replacement')
                    replacement_path.write_bytes(old_bytes)
                    replacement_path.replace(changed)
                return observation
            with patch.object(route, '_resolver_capture_call', side_effect=replace_between_proofs):
                refused('compatibility-original-subject-' + changed.name,
                        lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=fallback_pin),
                        'closing capture differs from its opening subject')
            check('compatibility-replacement-keeps-bytes-' + changed.name,
                  len(capture_calls) == 2 and changed.read_bytes() == old_bytes
                  and changed.stat().st_ino != old_inode)

        def malformed_capture(result, kind):
            if kind == 'nonzero':
                return route.subprocess.CompletedProcess(result.args, 1, result.stdout, b'')
            if kind == 'stderr':
                return route.subprocess.CompletedProcess(result.args, 0, result.stdout, b'unexpected')
            if kind == 'truncated':
                data = result.stdout[:-1]
            else:
                value = json.loads(result.stdout)
                if kind == 'missing-field':
                    del value['namespace']
                elif kind == 'foreign-schema':
                    value['schema'] = 'unqualified.capture'
                elif kind == 'malformed-material':
                    value['material'] = [['incomplete']]
                elif kind == 'unauthorized-material':
                    row = next(row for row in value['material'] if row[0] == str(resolver))
                    row[1] = base64.b64encode(b'not the captured authorized resolver').decode()
                else:
                    raise AssertionError(kind)
                data = json.dumps(value).encode()
            return route.subprocess.CompletedProcess(result.args, 0, data, b'')

        for kind, message in (
            ('truncated', 'malformed'), ('missing-field', 'foreign capture'),
            ('foreign-schema', 'foreign capture'), ('malformed-material', 'malformed'),
            ('unauthorized-material', 'replaced its pre-authorized source'),
            ('nonzero', 'compatibility resolver capture refused'),
            ('stderr', 'compatibility resolver capture refused'),
        ):
            def corrupt_capture(command, **kwargs):
                return malformed_capture(original_run(command, **kwargs), kind)
            with patch.object(route.subprocess, 'run', side_effect=corrupt_capture):
                refused('compatibility-proof-refuses-' + kind,
                        lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=fallback_pin),
                        message)
        replaced = False
        route.child_delivery_snapshot = replace_after_capture
        refused('compatibility-path-substitution-after-capture',
                lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=fallback_pin),
                'selected compatibility resolver capture refused')
        check('compatibility-substitution-never-executed', replaced and not marker.exists())
        route.child_delivery_snapshot = original_snapshot
        if ordinary:
            executable_suffix = original_bytes + ('\nfrom pathlib import Path\nPath('
                + repr(str(marker)) + ').write_text("executed")\n').encode()
            unsafe_entries = [(name, executable_suffix if name == 'scripts/resolve-internal-skill.py' else data, mode)
                              for name, data, mode in entries]
            unsafe_inventory = package.inventory_bytes('standalone_compatibility', contract,
                package.source_identity(ROOT), unsafe_entries)
            unsafe_pin = hashlib.sha256(unsafe_inventory).hexdigest()
            resolver.write_bytes(executable_suffix)
            inventory_path.write_bytes(unsafe_inventory)
            with patch.object(route.subprocess, 'run', side_effect=AssertionError('unqualified source dispatched')):
                refused('ordinary-rejects-independently-selected-executable-suffix',
                        lambda: route.child_delivery_bytes('audit-assess', expected_inventory_sha256=unsafe_pin),
                        'requires its qualified current resolver capture source')
            check('ordinary-unqualified-suffix-never-executed', not marker.exists())
        resolver.write_bytes(original_bytes)
        inventory_path.write_bytes(inventory)
        check('healthy-selection-after-controlled-restoration',
              route.child_delivery_bytes('audit-assess', expected_identity_inputs=bound) == (child, path))

        core_names = {'SKILL.md', *route._R0033_PACKAGE_REFERENCE_NAMES_V1, route_name, 'claim-run.sh',
                      'resolve-internal-skill.py', 'claim-run-rotation.py', 'rotate-canonical-state.py',
                      'canonical_hot_projection.py', 'canonical_custody.py', 'canonical_rotation_inputs.py',
                      'read-canonical-pair.py', 'validate-run-root.sh'}
        core = {name: 'sha256:' + hashlib.sha256(name.encode()).hexdigest() for name in core_names}
        closed_standalone = {**core, 'IMPLEMENTAUDIT_PACKAGE.json': bound['IMPLEMENTAUDIT_PACKAGE.json'],
                             'IMPLEMENTAUDIT_INVENTORY.json': bound['IMPLEMENTAUDIT_INVENTORY.json']}
        check('exact-retained-standalone-domain',
              route.retained_route_source_digests_v1(closed_standalone, False) == closed_standalone)
        for name, value in [
            ('partial-retained-domain', {**core, 'IMPLEMENTAUDIT_INVENTORY.json': bound['IMPLEMENTAUDIT_INVENTORY.json']}),
            ('foreign-retained-domain', {**closed_standalone, 'foreign.py': core['SKILL.md']}),
        ]:
            refused(name, lambda value=value: route.retained_route_source_digests_v1(value, False),
                    'wrong shape')
        refused('standalone-cannot-claim-preserved-legacy-domain',
                lambda: route.retained_route_source_digests_v1(closed_standalone, True), 'wrong shape')
    print(json.dumps({'scope': 'CURRENT_ORDINARY_STANDALONE_CALLER_COMPONENT_ONLY' if ordinary else 'FULL_OWNER_STANDALONE_CALLER_COMPONENT_ONLY',
                      'controls': len(results), 'passed': results,
                      'package_budget_admission': False, 'installed_selection': False,
                      'native_authority': False}, sort_keys=True))


if __name__ == '__main__':
    main()
