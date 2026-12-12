#!/usr/bin/env python3
"""Actual stage-A wrapper dispatch; all producer/observer objects are inert."""
import importlib.util
import os
from pathlib import Path
import types
import unittest
from unittest import mock

ROOT = Path(os.environ.get('DG18_JOURNAL_SOURCE_ROOT', Path(__file__).resolve().parents[2]))
PATH = ROOT / 'scripts/native-health-entry.py'
SPEC = importlib.util.spec_from_file_location('actual_health_wrapper', PATH)
entry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(entry)
PROFILE = 'codex-app-server-0.174.0-windows-owned-stdio-v1'


class ProfileForwardingControls(unittest.TestCase):
    def make(self, factory):
        observer = types.SimpleNamespace(install=mock.Mock(), note_host_before_producer=mock.Mock())
        source = types.SimpleNamespace(__file__='constructed-source-owner', own_live_stdio_process_v1=factory)
        identify = mock.Mock()
        return entry.StageAOnlySourceV1(source, observer, identify), observer, identify

    def test_selected_profile_reaches_factory_before_observer_install(self):
        producer = object()
        factory = mock.Mock(return_value=producer)
        wrapped, observer, _ = self.make(factory)
        process, pins, emit = object(), {'constructed': 'pins'}, mock.Mock()
        result = wrapped.own_live_stdio_process_v1(process, pins, emit=emit, observation_profile=PROFILE)
        self.assertIs(result, producer)
        factory.assert_called_once_with(process, pins, emit=emit, native_module=None, observation_profile=PROFILE)
        observer.install.assert_called_once_with(producer)
        observer.note_host_before_producer.assert_not_called()

    def test_explicit_none_preserves_older_factory_signature(self):
        producer = object()
        def legacy(process, pins, *, emit, native_module=None):
            return producer
        wrapped, observer, _ = self.make(legacy)
        self.assertIs(wrapped.own_live_stdio_process_v1(object(), {}, emit=mock.Mock(), observation_profile=None), producer)
        observer.install.assert_called_once_with(producer)

    def test_default_preserves_older_factory_signature(self):
        producer = object()
        def legacy(process, pins, *, emit, native_module=None):
            return producer
        wrapped, observer, _ = self.make(legacy)
        self.assertIs(wrapped.own_live_stdio_process_v1(object(), {}, emit=mock.Mock()), producer)
        observer.install.assert_called_once_with(producer)

    def test_factory_refusal_retains_original_diagnosis(self):
        failure = ValueError('constructed source-owner profile refusal')
        factory = mock.Mock(side_effect=failure)
        wrapped, observer, identify = self.make(factory)
        process = object()
        with self.assertRaises(ValueError) as raised:
            wrapped.own_live_stdio_process_v1(process, {}, emit=mock.Mock(), observation_profile=PROFILE)
        self.assertIs(raised.exception, failure)
        observer.note_host_before_producer.assert_called_once_with(process, failure, identify)
        observer.install.assert_not_called()


if __name__ == '__main__':
    unittest.main()
