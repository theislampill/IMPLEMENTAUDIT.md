#!/usr/bin/env python3
"""Windows custody controls for parent replacement (counterparts of the two POSIX-only
archive_v2_test.py controls test_checked_parent_replacement_cannot_read_or_create_outside_custody
and test_parent_replacement_after_handle_acquisition_refuses_without_redirect).

On Windows the rotate owner reads and writes through canonical_custody's handle-relative
Directory/File custody, not the POSIX chain/handle seams those tests patch, and an
unprivileged user cannot create the directory symlink they use. These controls use an
unprivileged junction (_winapi.CreateJunction) instead.

Refusal type: on Windows the custody refusal surfaces as a plain OSError (for example
"reparse point or changing attributes refused", canonical_custody.py), not RotationError.

Per-defence controls (Revision 5). canonical_custody has five independent defences against a
junction swapped in for a checked parent:
  ATTR      info(): reparse/changing attributes refused
  FLAG      open_child(): FILE_OPEN_REPARSE_POINT (open the junction itself, never follow it)
  DONT      open_child(): OBJ_DONT_REPARSE
  DIRNAME   Directory(): the canonical long name of each component must equal its spelling
  FILENAME  File.verify(): the canonical name of the opened file must equal its path
The tests build TEST-ONLY copies of the custody module from the on-disk source with chosen
defences disabled, and load a private copy of the rotate owner bound to that copy through the
loader's own sys.modules cache (rotate-canonical-state.py:27-53). No product file is edited and
the genuine module is restored after each case.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import traceback
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
ROTATE = ROOT / 'skills/implementaudit/scripts/rotate-canonical-state.py'
CUSTODY = ROOT / 'skills/implementaudit/scripts/canonical_custody.py'
WINDOWS = os.name == 'nt'
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
ERROR_CANT_RESOLVE_FILENAME = 1921
ERROR_REPARSE_POINT_ENCOUNTERED = 4395

# (anchor in canonical_custody.py, its test-only disabled form)
DEFENCES = {
    'ATTR': ("    if value.attributes != basic.attributes or value.attributes & 0x400:\n", "    if False:\n"),
    'FLAG': ("            0x20 | 0x00200000 | (1 if directory else 0x40), None, 0)\n",
             "            0x20 | (1 if directory else 0x40), None, 0)\n"),
    'DONT': ("0x40 | 0x1000, security, None)", "0x40, security, None)"),
    'DIRNAME': ("                if str(handle_name(self.k, child)).casefold() != str(child_path).casefold():\n",
                "                if False:\n"),
    'FILENAME': ("                or str(handle_name(self.directory.k, self.handle)).casefold() != str(self.path).casefold()):\n",
                 "                or False):\n"),
}
# The exact refusal each defence produces when it is the only one left (measured; see module docstring).
SOLE_REFUSAL = {
    'FLAG': ('open_child', ERROR_CANT_RESOLVE_FILENAME, None),
    'DONT': ('open_child', ERROR_REPARSE_POINT_ENCOUNTERED, None),
    'DIRNAME': ('__init__', None, 'directory spelling aliases a different canonical long name'),
    'FILENAME': ('verify', None, 'retained file identity, content metadata or canonical name changed'),
}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def disable_defences(text, disabled):
    """m-J: each disabled defence's anchor must occur exactly once, and none may remain afterwards."""
    for name in disabled:
        old, new = DEFENCES[name]
        if text.count(old) != 1:
            raise AssertionError('custody defence anchor not found exactly once: ' + name)
        text = text.replace(old, new)
    remaining = [name for name in disabled if DEFENCES[name][0] in text]
    if remaining:
        raise AssertionError('custody defence still present after disabling: ' + ','.join(remaining))
    return text


def rotate_with_defences(disabled, label):
    """A private rotate owner bound to a test-only custody copy with `disabled` defences turned off."""
    raw = CUSTODY.read_bytes()
    key = '_canonical_custody_' + hashlib.sha256(raw).hexdigest()
    text = disable_defences(raw.decode('utf-8'), disabled)
    custody = types.ModuleType(key)
    custody.__file__ = str(CUSTODY)
    exec(compile(text, str(CUSTODY), 'exec'), custody.__dict__)
    saved = sys.modules.get(key)
    sys.modules[key] = custody
    try:
        module = load('rotation_custody_variant_' + label, ROTATE)
    finally:
        if saved is None:
            del sys.modules[key]
        else:
            sys.modules[key] = saved
    assert module._WINDOWS is custody
    return module


@unittest.skipUnless(WINDOWS, 'Windows custody (junctions, handle-held directories) only')
class WindowsParentReplacementCustody(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import _winapi
        cls.junction = staticmethod(_winapi.CreateJunction)
        cls.M = load('rotation_windows_parent_replacement', ROTATE)
        assert cls.M._WINDOWS is not None

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rotate-parent-')
        self.base = Path(self.temporary.name).resolve()

    def tearDown(self):
        for path in self.base.rglob('*'):  # Remove junctions first so cleanup never follows them.
            if path.is_dir() and os.lstat(path).st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT:
                os.rmdir(path)
        self.temporary.cleanup()

    def _layout(self, name):
        custody = self.base / name / 'custody'
        parent, outside = custody / 'slot', self.base / name / 'outside'
        parent.mkdir(parents=True)
        outside.mkdir()
        (parent / 'input').write_bytes(b'INSIDE')
        (outside / 'input').write_bytes(b'OUTSIDE')
        return custody, parent, outside

    def _swap_for_junction(self, custody, parent, outside):
        parent.rename(custody / 'retained-parent')
        self.junction(str(outside), str(parent))
        self.assertTrue(os.lstat(parent).st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT)
        # Control: an ordinary path open IS redirected, so a refusal below is the custody's doing.
        self.assertEqual((parent / 'input').read_bytes(), b'OUTSIDE')

    def _attempt(self, module, operation, name):
        """Junction swap against `module`; returns (outcome, custody, outside). Read swaps before the call
        (the Windows read branch has no chain seam); write swaps after the owner's own chain check."""
        custody, parent, outside = self._layout(name)
        try:
            if operation == 'read':
                self._swap_for_junction(custody, parent, outside)
                result = module.read_regular(parent / 'input', custody, 'race input', require_owner_write=False)
                return ('returned', result[0] if isinstance(result, tuple) else result), custody, outside
            original, fired = module.require_safe_directory_chain, []

            def replace_after_check(path, root):
                original(path, root)
                if not fired and Path(path) == parent:
                    fired.append(True)
                    self._swap_for_junction(custody, parent, outside)

            with mock.patch.object(module, 'require_safe_directory_chain', side_effect=replace_after_check):
                module._write_verified(parent / 'STATE.md', b'IMMUTABLE', custody)
            self.assertEqual(fired, [True])
            return ('wrote', None), custody, outside
        except OSError as exc:
            return ('refused', exc), custody, outside

    def _assert_nothing_outside(self, custody, outside):
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ['input'], 'created outside custody')
        self.assertEqual((outside / 'input').read_bytes(), b'OUTSIDE')
        self.assertFalse((custody / 'retained-parent' / 'STATE.md').exists())

    def _assert_refused_at(self, outcome, function, winerror=None, message=None):
        kind, exc = outcome
        self.assertEqual(kind, 'refused', outcome)
        self.assertIs(type(exc), OSError, repr(exc))
        self.assertNotIsInstance(exc, self.M.RotationError)
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        self.assertEqual((Path(frame.filename).name, frame.name), ('canonical_custody.py', function), repr(exc))
        if winerror is not None:
            self.assertEqual(exc.winerror, winerror, repr(exc))
        if message is not None:
            self.assertEqual(str(exc), message)

    def test_junction_swapped_in_for_checked_parent_refuses_read_and_write(self):
        # Genuine product custody: the attribute/reparse check in info() is the first layer to refuse.
        for operation in ('read', 'write'):
            with self.subTest(operation=operation):
                outcome, custody, outside = self._attempt(self.M, operation, 'genuine-' + operation)
                self._assert_refused_at(outcome, 'info', message='reparse point or changing attributes refused')
                self._assert_nothing_outside(custody, outside)

    def test_positive_control_all_defences_off_escapes_custody(self):
        """Proves the 'nothing outside' assertions can fire: with every defence disabled the junction wins."""
        module = rotate_with_defences(tuple(DEFENCES), 'none')
        outcome, custody, outside = self._attempt(module, 'read', 'none-read')
        self.assertEqual(outcome, ('returned', b'OUTSIDE'))
        outcome, custody, outside = self._attempt(module, 'write', 'none-write')
        self.assertEqual(outcome, ('wrote', None))
        self.assertEqual((outside / 'STATE.md').read_bytes(), b'IMMUTABLE')
        with self.assertRaises(AssertionError):
            self._assert_nothing_outside(custody, outside)

    def test_each_defence_alone_refuses_at_its_own_condition(self):
        for defence, (function, winerror, message) in SOLE_REFUSAL.items():
            module = rotate_with_defences(tuple(d for d in DEFENCES if d != defence), 'only-' + defence)
            for operation in ('read', 'write'):
                with self.subTest(defence=defence, operation=operation):
                    outcome, custody, outside = self._attempt(module, operation, defence + '-' + operation)
                    self._assert_refused_at(outcome, function, winerror, message)
                    if defence == 'FILENAME' and operation == 'write':
                        # Detection after the effect: alone, the name check refuses only after the create, so
                        # STATE.md already exists outside. It is a backstop, not a prevention layer.
                        self.assertEqual(sorted(p.name for p in outside.iterdir()), ['STATE.md', 'input'])
                    else:
                        self._assert_nothing_outside(custody, outside)

    def test_attribute_check_alone_does_not_stop_a_followed_junction(self):
        """Recorded, not a requirement: without FLAG the junction is followed, the target has ordinary
        attributes, and ATTR alone lets the read and write go outside. ATTR is effective only with FLAG."""
        module = rotate_with_defences(tuple(d for d in DEFENCES if d != 'ATTR'), 'only-ATTR')
        self.assertEqual(self._attempt(module, 'read', 'attr-read')[0], ('returned', b'OUTSIDE'))
        outcome, _custody, outside = self._attempt(module, 'write', 'attr-write')
        self.assertEqual(outcome, ('wrote', None))
        self.assertTrue((outside / 'STATE.md').exists())

    def test_removing_the_first_layer_hands_over_to_the_next(self):
        # Without ATTR, FLAG still opens the junction itself and the open refuses.
        module = rotate_with_defences(('ATTR',), 'no-ATTR')
        for operation in ('read', 'write'):
            with self.subTest(operation=operation):
                outcome, custody, outside = self._attempt(module, operation, 'noattr-' + operation)
                self._assert_refused_at(outcome, 'open_child', ERROR_CANT_RESOLVE_FILENAME)
                self._assert_nothing_outside(custody, outside)

    def test_held_parent_and_ancestor_cannot_be_renamed_and_io_stays_inside(self):
        """The read/write seam between Directory acquisition and File open: the swap is attempted there."""
        M = self.M
        for operation in ('read', 'write'):
            with self.subTest(operation=operation):
                custody, parent, outside = self._layout('held-' + operation)
                attempts, original_file = [], M._WINDOWS.File

                def file_while_parent_held(directory, name, **kwargs):
                    if Path(directory.path) == parent and not attempts:
                        for source, target in ((parent, custody / 'retained-parent'),
                                               (custody, custody.parent / 'custody-moved')):
                            try:
                                os.rename(source, target)
                                attempts.append('RENAMED')
                            except OSError as exc:
                                attempts.append((type(exc).__name__, getattr(exc, 'winerror', None)))
                    return original_file(directory, name, **kwargs)

                with mock.patch.object(M._WINDOWS, 'File', side_effect=file_while_parent_held):
                    if operation == 'read':
                        result = M.read_regular(parent / 'input', custody, 'held input', require_owner_write=False)
                        self.assertEqual(result if isinstance(result, bytes) else result[0], b'INSIDE')
                    else:
                        M._write_verified(parent / 'STATE.md', b'IMMUTABLE', custody)
                        self.assertEqual((parent / 'STATE.md').read_bytes(), b'IMMUTABLE')
                self.assertEqual(attempts, [('PermissionError', 32), ('PermissionError', 32)])
                self.assertTrue(parent.is_dir())
                self.assertFalse(os.lstat(parent).st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT)
                self.assertEqual(sorted(p.name for p in outside.iterdir()), ['input'])
                # Control: once custody is released the same rename succeeds.
                os.rename(parent, custody / 'retained-parent')



class DefenceVariantBuilder(unittest.TestCase):
    """m-J: the variant builder refuses drifted source instead of silently testing an unmodified copy."""

    def setUp(self):
        self.text = CUSTODY.read_bytes().decode('utf-8')

    def test_every_anchor_occurs_exactly_once_in_the_reviewed_custody(self):
        for name, (old, new) in DEFENCES.items():
            with self.subTest(defence=name):
                self.assertEqual(self.text.count(old), 1)
                self.assertNotIn(old, disable_defences(self.text, [name]))

    def test_disabling_all_removes_every_anchor(self):
        disabled = disable_defences(self.text, list(DEFENCES))
        self.assertEqual([name for name, (old, _new) in DEFENCES.items() if old in disabled], [])

    def test_drifted_anchor_refuses_even_if_the_replacement_text_is_present(self):
        for name, (old, new) in DEFENCES.items():
            with self.subTest(defence=name):
                # Drift: the anchor is gone but its replacement text already exists once (the old elif accepted
                # this and built a variant whose defence state nobody had checked).
                drifted = self.text.replace(old, new)
                self.assertEqual((drifted.count(old), drifted.count(new)), (0, 1))
                with self.assertRaisesRegex(AssertionError, 'not found exactly once: ' + name):
                    disable_defences(drifted, [name])

    def test_duplicated_anchor_refuses(self):
        name, (old, _new) = next(iter(DEFENCES.items()))
        with self.assertRaisesRegex(AssertionError, 'not found exactly once: ' + name):
            disable_defences(self.text + '\n' + old, [name])

    def test_anchor_reintroduced_by_another_replacement_is_caught(self):
        patched = dict(DEFENCES, FLAG=(DEFENCES['FLAG'][0], DEFENCES['FLAG'][1] + DEFENCES['DONT'][0]))
        with mock.patch.dict(DEFENCES, patched):
            with self.assertRaisesRegex(AssertionError, 'still present after disabling: DONT'):
                disable_defences(self.text, ['DONT', 'FLAG'])


if __name__ == '__main__':
    unittest.main()
