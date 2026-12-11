#!/usr/bin/env python3
"""Focused source controls; bounded local Git receiving precedes the dispatch fence."""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(path, name):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical-only', action='store_true',
                        help='run seven historical source controls before final current pins exist')
    args = parser.parse_args()
    fixture = load(ROOT / 'tests/commission03_source_fixture.py', 'dg18_physical_history')
    c5 = load(ROOT / 'tests/c5-current-source-receiving.py', 'dg18_focused_c5_cases')
    composite = load(ROOT / 'tests/composite-source-cases.py', 'dg18_focused_composite_cases')
    c5.V43_SOURCE_MEMBERS = fixture.read_group(ROOT, 'c5')
    prior = {name.removeprefix('prior-v42/'): row[0]
             for name, row in fixture.read_group(ROOT, 'prior_v42').items()}
    setup = 'scripts/qualify-work-graph-c5-setup.py'
    c5.V42_QUALIFIER_BYTES = prior.pop(setup)
    c5.V42_SOURCE_BYTES = prior
    expected = {
        c5.LOADER: (101178, 'c718c687d6a9b462b5a13f291ae250ff919c3f07bcee281d53864d0b466a8f9f'),
        c5.WRAPPER: (37552, '614c9120f17a2bf79fef5dbac3b75eda2580d196596cdf321d277bb5c9a35a9b'),
        c5.COMPILER: (262082, 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b'),
    }
    for name, identity in expected.items():
        raw = prior[name]
        if (len(raw), hashlib.sha256(raw).hexdigest()) != identity:
            raise ValueError('prior V42 fixture identity differs: ' + name)
    if (len(c5.V42_QUALIFIER_BYTES), hashlib.sha256(c5.V42_QUALIFIER_BYTES).hexdigest()) != (
            93396, '25e791a667c78ed2c6dc08d42a97cad462d66e6770bbdf234afcab3460d82e32'):
        raise ValueError('prior V42 qualifier fixture identity differs')

    def historical_setup(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dg18-frozen-c5-source-')
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)

    names = (
        'test_commission03_preserves_every_v42_selection_and_held_pair',
        'test_commission03_current_reader_and_retained_v42_bind_distinct_compilers',
        'test_commission03_captured_sources_refuse_same_size_drift',
        'test_commission03_and_v42_refuse_mixed_or_changed_compiler_contexts',
        'test_commission03_refuses_changed_producer_and_payload_population',
    )
    members = {name: getattr(c5.SourceReceiving, name) for name in names}
    members.update(setUp=historical_setup, commission03_source_copy=c5.SourceReceiving.commission03_source_copy,
                   actual_state=c5.SourceReceiving.actual_state)
    historical = type('Commission03HistoricalReceiving', (unittest.TestCase,), members)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(historical)
    composite_names = [
        'test_commission03_binding_chain_preserves_all_prior_source_maps',
        'test_combined_read_closure_is_selected_and_changed_member_refuses',
    ]
    if not args.historical_only:
        c5._compatibility_fixture["prime"](c5.CHECKOUT)
        composite._compatibility_fixture["prime"](composite.ROOT)
        c5._realhost_0175_fixture["prime"](c5.CHECKOUT)
        c5._final_admission_fixture["prime"](c5.CHECKOUT)
        c5._ordinary_progress_fixture["prime"](c5.CHECKOUT)
        c5._typed_continuity_fixture["prime"](c5.CHECKOUT)
        c5._selected_action_fixture["prime"](c5.CHECKOUT)
        c5._serial_archive_fixture["prime"](c5.CHECKOUT)
        c5._receiving_fixture["prime"](c5.CHECKOUT)
        c5._lifecycle_fixture["prime"](c5.CHECKOUT)
        c5._dg21_fixture["prime"](c5.CHECKOUT)
        composite._realhost_0175_fixture["prime"](composite.ROOT)
        composite._final_admission_fixture["prime"](composite.ROOT)
        composite._ordinary_progress_fixture["prime"](composite.ROOT)
        composite._typed_continuity_fixture["prime"](composite.ROOT)
        composite._selected_action_fixture["prime"](composite.ROOT)
        composite._serial_archive_fixture["prime"](composite.ROOT)
        composite._receiving_fixture["prime"](composite.ROOT)
        composite._lifecycle_fixture["prime"](composite.ROOT)
        composite._dg21_fixture["prime"](composite.ROOT)
        c5._managed_named_fixture["prime"](c5.CHECKOUT)
        composite._managed_named_fixture["prime"](composite.ROOT)
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.ComplementaryCurrentReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.NativeCompatibilityCurrentReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.ManagedNamedCurrentReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.Realhost0175CurrentReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.FinalAdmissionReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.OrdinaryProgressReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.TypedContinuityReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.SelectedActionReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.SerialArchiveReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.OperationalReceiving))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c5.LifecycleGate))
        composite_names += [
            'test_complementary_current_tuple_closes_actual_sources_and_preserves_the_union',
            'test_native_compatibility_tuple_closes_actual_sources_and_preserves_all_predecessors',
            'test_managed_named_tuple_closes_actual_sources_and_preserves_all_predecessors',
            'test_final_admission_source_closure',
            'test_ordinary_progress_source_closure',
            'test_typed_continuity_source_closure',
            'test_selected_action_source_closure',
            'test_serial_archive_source_closure',
            'test_receiving_source_closure',
            'test_lifecycle_source_closure',
            'test_realhost_0175_tuple_closes_actual_sources_and_preserves_all_predecessors',
            'test_retained_native_dependency_and_new_core_profiles_are_distinct',
            'test_engineered_profiles_select_current_bytes_and_preserve_every_historical_domain',
        ]
    suite.addTests(composite.CompositeSourceCases(name) for name in composite_names)

    def fence(event, args):
        if event.startswith(('subprocess.', 'socket.', 'ctypes.')) or event in (
                'os.fork', 'os.exec', 'os.posix_spawn', 'os.system', 'os.kill', 'os.killpg'):
            raise AssertionError('DG18_SOURCE_CONTROL_ATTEMPTED_DISPATCH_OR_NATIVE_EFFECT: ' + event)

    sys.addaudithook(fence)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
