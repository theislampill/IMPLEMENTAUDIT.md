"""Combined portable interfaces only; no authentic admission or native effects."""
import hashlib
import gzip
import ast
import contextlib
import io
import importlib.util
import json
import os
import re
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from argparse import Namespace
from unittest import mock

read_omitted_history = run_path(str(Path(__file__).with_name("retained_history_fixture.py")))[
    "read_omitted_history"]

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "skills/implementaudit/scripts"
PEER = ROOT / "source-peers/native-runtime/skills/implementaudit/scripts"
_commission03_fixture = run_path(str(Path(__file__).with_name("commission03_source_fixture.py")))
COMPLEMENTARY_PROFILE = "dg18-complementary-adopted-v1"
NATIVE_COMPATIBILITY_PROFILE = "dg18-native-compatibility-v1"
_compatibility_fixture = run_path(str(Path(__file__).with_name("native_compatibility_source_fixture.py")))

MANAGED_NAMED_PROFILE = 'dg18-managed-named-final-integration-v1'
_managed_named_fixture = run_path(str(Path(__file__).with_name("managed_named_source_fixture.py")))

STRICT_READER_PROFILE = 'dg18-strict-reader-v1'
RECORD_STRUCTURE_PROFILE = 'dg18-record-structure-v10'
RECORD_RECEIVING_PROFILE = 'dg18-record-receiving-v1'
RECORD_GRAMMAR_PROFILE = 'dg18-record-grammar-v1'
RECORD_NARROW_PROFILE = 'dg18-record-narrow-v1'
RECORD_INPUT_PROFILE = 'dg18-record-input-v1'
RECORD_DOMAIN_PROFILE = 'dg18-record-domain-v1'
CHAIN_SCOPE_PROFILE = 'dg18-chain-scope-v1'
LESSON_PROOF_PROFILE = 'dg18-lesson-proof-v1'
RECORD_OWNER_PROFILE = 'dg18-record-owner-v1'
RECORD_BINDING_PROFILE = 'dg18-record-binding-v1'
LIVE_LINE_PROFILE = 'dg18-live-line-v1'
ANDON_LAYOUT_PROFILE = 'dg18-andon-layout-v1'
PHASE_RECORD_PROFILE = 'dg18-phase-record-v1'
SELECTOR_SCOPE_PROFILE = 'dg18-selector-scope-v1'
LIVE_PHASE_PROFILE = 'dg18-live-phase-v1'
PHYSICAL_MEMBER_PROFILE = 'dg18-physical-member-v1'
RETAINED_IDENTITY_PROFILE = 'dg18-retained-identity-v1'
BANK_DISCOVERY_PROFILE = 'dg18-bank-discovery-v1'
PHASE_CUSTODY_PROFILE = 'dg18-phase-custody-v1'
BATTERY_CORRECTIVE_PROFILE = 'dg18-battery-corrective-v1'
SCALAR_PRODUCER_PROFILE = 'dg18-scalar-producer-v1'
APOSTROPHE_ALIAS_PROFILE = 'dg18-apostrophe-alias-v1'
ALIAS_BOUNDARY_PROFILE = 'dg18-alias-boundary-v1'
QUOTE_WRAPPER_PROFILE = 'dg18-quote-wrapper-v1'
STAGE_READING_PROFILE = 'dg18-stage-reading-v1'
POSITIVE_DOMAIN_PROFILE = 'dg18-positive-domain-v1'
FIELD_OWNERSHIP_PROFILE = 'dg18-field-ownership-v1'
WRITER_EFFECTS_PROFILE = 'dg18-writer-effects-v1'
INVOCATION_ROLES_PROFILE = 'dg18-invocation-roles-v1'
EXPANSION_EXTENT_PROFILE = 'dg18-expansion-extent-v1'
COMMENT_BOUNDARY_PROFILE = 'dg18-comment-boundary-v1'
DECLARATION_SYNTAX_PROFILE = 'dg18-declaration-syntax-v1'
STREAM_IDENTITY_PROFILE = 'dg18-stream-identity-v1'
CAPTURE_BANK_PROFILE = 'dg18-capture-bank-v1'
FENCE_BOUNDARY_PROFILE = 'dg18-fence-boundary-v1'
HANDOFF_EXCLUSIVE_PROFILE = 'dg18-handoff-exclusive-v1'
PHASE_OBSERVATION_PROFILE = 'dg18-phase-observation-v1'
DISCOVERY_PROFILE = 'dg18-discovery-v1'
EPOCH_SCOPE_PROFILE = 'dg18-epoch-scope-v1'
RECORD_SELECTION_PROFILE = 'dg18-record-selection-v1'
PHASE_MEMBERSHIP_PROFILE = 'dg18-phase-membership-v1'
PHASE_SELECTION_PROFILE = 'dg18-phase-selection-v1'
PHASE_SCOPE_PROFILE = 'dg18-phase-scope-v1'
PHASE_RECEIVING_PROFILE = 'dg18-phase-receiving-v1'
PHASE_BOUNDARY_PROFILE = 'dg18-phase-boundary-v1'
PHASE_DECLARATION_PROFILE = 'dg18-phase-declaration-v1'
PHASE_PHYSICAL_PROFILE = 'dg18-phase-physical-v1'
PHASE_LIVE_PROFILE = 'dg18-phase-live-v1'
PHASE_INTERVAL_PROFILE = 'dg18-phase-interval-v1'
PHASE_OUTCOME_PROFILE = 'dg18-phase-outcome-v1'
PHASE_ADMISSION_PROFILE = 'dg18-phase-admission-v1'
PHASE_STATUS_PROFILE = 'dg18-phase-status-v1'
PHASE_FIELDS_PROFILE = 'dg18-phase-fields-v1'
PHASE_EVIDENCE_PROFILE = 'dg18-phase-evidence-v1'
JOIN_REUSE_PROFILE = 'dg18-join-reuse-v1'
RECOVERY_FENCE_PROFILE = 'dg18-recovery-fence-v1'
HEAP_PROFILE = 'dg18-owner-heap-v1'
CLOSING_PROFILE = 'dg18-retention-close-v1'
REVIEW_PROFILE = 'dg18-review-binding-v1'
COUNTER_PROFILE = 'dg18-counter-v1'
BRACKET_PROFILE = 'dg18-bracket-v1'
DISCHARGE_PROFILE = 'dg18-discharge-v1'
WINDOW_V2_PROFILE = 'dg18-window-v2-projection-v1'
LIFECYCLE_PROFILE = 'dg18-lifecycle-v1'
RECEIVING_PROFILE = 'dg18-receiving-v1'
SERIAL_ARCHIVE_PROFILE = 'dg18-serial-archive-v1'
SELECTED_ACTION_PROFILE = 'dg18-selected-action-v1'
TYPED_CONTINUITY_PROFILE = 'dg18-typed-continuity-v1'
ORDINARY_PROGRESS_PROFILE = 'dg18-ordinary-progress-final-integration-v1'
FINAL_ADMISSION_PROFILE = 'dg18-final-admission-final-integration-v1'
REALHOST_0175_PROFILE = 'dg18-realhost-0175-final-integration-v1'
_realhost_0175_fixture = run_path(str(Path(__file__).with_name("realhost_0175_source_fixture.py")))
_final_admission_fixture = run_path(str(Path(__file__).with_name("final_admission_source_fixture.py")))
_ordinary_progress_fixture = run_path(str(Path(__file__).with_name("ordinary_progress_source_fixture.py")))
_typed_continuity_fixture = run_path(str(Path(__file__).with_name("typed_continuity_source_fixture.py")))
_selected_action_fixture = run_path(str(Path(__file__).with_name("selected_action_source_fixture.py")))
_serial_archive_fixture = run_path(str(Path(__file__).with_name("serial_archive_source_fixture.py")))
_receiving_fixture = run_path(str(Path(__file__).with_name("receiving_source_fixture.py")))
_lifecycle_fixture = run_path(str(Path(__file__).with_name("lifecycle_source_fixture.py")))
_dg21_fixture = run_path(str(Path(__file__).with_name("dg21_source_fixture.py")))


def retained_managed_named_subject(method):
    """Keep original V46 assertions on their exact source context."""
    from functools import wraps
    @wraps(method)
    def retained(self):
        checkout = ROOT
        with tempfile.TemporaryDirectory(prefix="managed-named-retained-source-") as directory:
            subject = _realhost_0175_fixture["materialize"](checkout, Path(directory), "composite")
            with mock.patch.dict(method.__globals__, ROOT=subject, CORE=subject / "skills/implementaudit/scripts"):
                return method(self)
    return retained


def retained_realhost_0175_subject(method):
    """Keep original V47 assertions on their exact source context."""
    from functools import wraps
    @wraps(method)
    def retained(self):
        checkout = ROOT
        with tempfile.TemporaryDirectory(prefix="realhost-0175-retained-source-") as directory:
            subject = _final_admission_fixture["materialize"](checkout, Path(directory), "composite")
            with mock.patch.dict(method.__globals__, ROOT=subject, CORE=subject / "skills/implementaudit/scripts"):
                return method(self)
    return retained


def retained_native_compatibility_subject(method):
    """Keep original V45 assertions on their exact original 77 context."""
    from functools import wraps
    @wraps(method)
    def retained(self):
        checkout = ROOT
        with tempfile.TemporaryDirectory(prefix="native-compatibility-retained-source-") as directory:
            subject = _managed_named_fixture["materialize"](checkout, Path(directory), "composite")
            with mock.patch.dict(method.__globals__, ROOT=subject, CORE=subject / "skills/implementaudit/scripts"):
                return method(self)
    return retained


def retained_complementary_subject(method):
    """Keep original V44 assertions on their exact original local Git context."""
    from functools import wraps
    @wraps(method)
    def retained(self):
        checkout = ROOT
        with tempfile.TemporaryDirectory(prefix="complementary-retained-source-") as directory:
            subject = _compatibility_fixture["materialize"](checkout, Path(directory), "composite")
            with mock.patch.dict(method.__globals__, ROOT=subject, CORE=subject / "skills/implementaudit/scripts"):
                return method(self)
    return retained



def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def historical_fixture_bytes(path, expected_sha256=None):
    # The historical Windows profiles selected this exact pre-update custody module.
    if (path == CORE / "canonical_custody.py" and
            expected_sha256 == "d52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389"):
        read = run_path(str(Path(__file__).with_name("retained_history_fixture.py")))["_git"]
        raw = read(ROOT, "show", "d2397406d51aa080209caa16897283b2e9cb5b61:skills/implementaudit/scripts/canonical_custody.py")
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise ValueError("historical Windows custody changed")
        return raw
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return read_omitted_history(ROOT, path.relative_to(ROOT).as_posix(), expected_sha256)[0]


def attachment_dfa_tables(first=ord('/')):
    """Hand-built two-default chain; state 4 accepts a first-byte prefix."""
    tables = {1: [0, 0, 0, 0, 1], 7: [0] * 5,
              2: [0, 0x80000100, 0x80000200, 768, 1024],
              4: [0, 2, 3, 0, 0], 3: [0] * 1280, 8: [0] * 1280}
    tables[3][768 + first] = 3
    tables[8][768 + first] = 4
    tables[3][1024:1280] = [4] * 256
    tables[8][1024:1280] = [4] * 256
    return tables


def attachment_dfa_bytes(tables, flags=1):
    """Serialize only the documented table framing, without a matching oracle."""
    import struct
    widths = {1: 4, 2: 4, 3: 2, 4: 2, 5: 1, 7: 4, 8: 2}
    data = bytearray(24)
    for ident, values in sorted(tables.items()):
        width = widths[ident]
        data.extend(struct.pack('>HHII', ident, width, 0, len(values)))
        data.extend(b''.join(value.to_bytes(width, 'big') for value in values))
        data.extend(bytes((-len(data)) % 8))
    struct.pack_into('>IIIH', data, 0, 0x1b5e783d, 24, len(data), flags)
    return bytes(data)


def large_policy_export(size, *, name='ci-large'):
    """ABI5 fixture: fixed attachment DFA plus an opaque permission blob."""
    def named(value):
        return b'\x04' + (len(value) + 1).to_bytes(2, 'little') + value + b'\0'
    dfa = attachment_dfa_bytes(attachment_dfa_tables(ord('a')))
    version = named(b'version') + b'\x02\x05\0\0\0'
    head = (named(b'profile') + b'\x07\x05' + (len(name.encode()) + 1).to_bytes(2, 'little') +
            name.encode() + b'\0' + named(b'aadfa') + b'\x06' + len(dfa).to_bytes(4, 'little') + dfa +
            b'\x02\0\0\0\0' + named(b'flags') + b'\x07\x08' + named(b'filedfa') + b'\x06')
    padding = size - len(version) - len(head) - 5
    assert padding >= 0
    profile = head + padding.to_bytes(4, 'little') + bytes(padding) + b'\x08'
    return version + profile, hashlib.sha256(b'\x05\0\0\0' + profile).hexdigest()


def kernel_export_fixture(root, name, raw, ident='1'):
    """Task-owned physical files; never a live kernel policy or admission."""
    entry = root / 'profiles' / (name + '.' + ident)
    rawdir = root / 'raw_data' / ident
    entry.mkdir(parents=True)
    rawdir.mkdir(parents=True)
    (entry / 'name').write_text(name + '\n')
    for key, value in [('raw_data', raw), ('sha256', hashlib.sha256(raw).hexdigest().encode() + b'\n'),
                       ('abi', b'v5\n')]:
        (rawdir / key).write_bytes(value)
    for key, target in [('raw_data', 'raw_data'), ('raw_sha256', 'sha256'), ('raw_abi', 'abi')]:
        (entry / key).symlink_to('../../raw_data/' + ident + '/' + target)
    return entry


class CompositeSourceCases(unittest.TestCase):
    def commission03_binding_root(self):
        temporary = tempfile.TemporaryDirectory(prefix="commission03-binding-history-")
        self.addCleanup(temporary.cleanup)
        core = "skills/implementaudit/scripts/"
        names = {core + name for name in ("claim-run.sh", "validate-run-root.sh", "claim-run-rotation.py",
                 "rotate-canonical-state.py", "canonical_hot_projection.py", "canonical_custody.py",
                 "canonical_rotation_inputs.py", "read-canonical-pair.py", "compile-work-graph.py")}
        names.update(("scripts/work-graph-continuity-transport.py", "scripts/operational-evidence.py",
                      "scripts/operational_query_policy.py",
                      "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py",
                      "source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py",
                      "source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py"))
        return _commission03_fixture["materialize"](ROOT, Path(temporary.name), names)

    def commission03_original14_directory(self, transport):
        profile = transport.SOURCE_PROFILES_V1["composite-20261120-native-owner-profile-v1-original14"]
        names = {name: ("skills/implementaudit/scripts/" if name in ("canonical_custody.py", "read-canonical-pair.py")
                       else "source-peers/native-runtime/skills/implementaudit/scripts/") + name
                 for name, _, _, _ in profile}
        received = _commission03_fixture["read_members"](ROOT, names.values())
        temporary = tempfile.TemporaryDirectory(prefix="commission03-original14-history-")
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        for name, size, digest, _ in profile:
            raw, mode = received[names[name]]
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (size, digest), name)
            path = directory / name
            path.write_bytes(raw)
            path.chmod(mode)
        return directory

    def assert_route_fingerprint(self, subject):
        scripts = subject / "skills/implementaudit/scripts"
        reference = scripts.parent / "references/route-obligations.md"
        expected = (PEER.parent / "references/route-obligations.md").read_bytes()
        self.assertEqual(reference.read_bytes(), expected)
        with mock.patch.object(sys, "path", [str(scripts), *sys.path]), mock.patch.dict(sys.modules):
            route = load("ordinary_route_materialized", scripts / "route-transaction.py")
            request = {"action": {"argv": ["route-trigger", "IMMUTABLE_INDEPENDENT_REVIEW"]}}
            package, child = route.executing_package_evidence(subject, request, "REQUIRED")
        self.assertEqual(package["source_digests"][reference.name], "sha256:" + hashlib.sha256(expected).hexdigest())
        self.assertEqual(Path(child["identity"]), subject / "skills/audit-assess/SKILL.md")

    def test_route_reference_refusal_and_rollback(self):
        contract = load("route_materialization_contract", ROOT / "scripts/package-contract.py")
        with tempfile.TemporaryDirectory(prefix="route-source-") as temporary:
            subject = Path(temporary).resolve() / "subject"
            git = ["git", "-c", f"core.hooksPath={os.devnull}"]
            subprocess.run([*git, "clone", "--shared", "--sparse", "-q", str(ROOT), str(subject)], check=True)
            subprocess.run([*git, "-C", str(subject), "sparse-checkout", "set", "skills"], check=True)
            refs = subject / "skills/implementaudit/references"
            ref = refs / "route-obligations.md"
            original = subprocess.check_output

            def altered(argv, **kwargs):
                raw = original(argv, **kwargs)
                return raw + b"!" if argv[-1].endswith("/route-obligations.md") else raw

            with mock.patch.object(subprocess, "check_output", altered):
                with self.assertRaisesRegex(contract.ContractError, "differs from its manifest"):
                    contract.materialize_c02_source(ROOT, subject)
            original_read = Path.read_bytes

            def failed_read(path):
                return b"" if path == ref else original_read(path)

            with mock.patch.object(Path, "read_bytes", failed_read):
                with self.assertRaisesRegex(contract.ContractError, "readback differs"):
                    contract.materialize_c02_source(ROOT, subject)
            self.assertEqual(original([*git, "-C", str(subject), "status", "--porcelain"]), b"")
            ref.write_bytes(b"preserve")
            with self.assertRaises(contract.ContractError):
                contract.materialize_c02_source(ROOT, subject)
            self.assertEqual(ref.read_bytes(), b"preserve")
            if os.name == "posix":
                moved = refs.rename(subject.parent / "original")
                refs.symlink_to(moved, target_is_directory=True)
                with self.assertRaisesRegex(contract.ContractError, "aliased"):
                    contract.materialize_c02_source(ROOT, subject)
                self.assertEqual(ref.read_bytes(), b"preserve")

    def test_c02_packaging_materializes_unselected_canonical_producer(self):
        with tempfile.TemporaryDirectory(prefix="c02-source-") as temporary:
            subject = Path(temporary) / "subject"
            git = ["git", "-c", f"core.hooksPath={os.devnull}"]
            subprocess.run([*git, "clone", "--shared", "--no-checkout", "-q", str(ROOT), str(subject)], check=True)
            subprocess.run([*git, "-C", str(subject), "sparse-checkout", "set", "skills"], check=True)
            subprocess.run([*git, "-C", str(subject), "checkout", "--detach", "-q", "HEAD"], check=True)
            target = subject / "skills/implementaudit/scripts"
            original_claim = (target / "claim-run-rotation.py").read_bytes()
            producer = target / "compaction-source-owner-codex-app.py"
            c02_members = ("owned_stdio_capture.py", "owned_stdio_loop.py")
            for name in (producer.name, *c02_members):
                self.assertFalse((target / name).exists())
            command = [sys.executable, str(ROOT / "scripts/package-contract.py"), "--repo-root", str(ROOT),
                       "--materialize-c02-source", str(subject)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_route_fingerprint(subject)
            for name in (producer.name, *c02_members):
                self.assertEqual((target / name).read_bytes(), (PEER / name).read_bytes())
            self.assertIsNone(load("materialized_c02_capture", target / c02_members[0]).C02_CAPTURE_GRANT_PIN)
            self.assertEqual((target / "claim-run-rotation.py").read_bytes(), original_claim)
            self.assertIsNone(load("materialized_c02_source", producer).selected_source_pin_v1())
            pending = load("materialized_c02_pending", target / "compaction-audit-pending.py")
            self.assertEqual(pending.read_selected_accepted_episode_v1()["reason_code"], "FIXED_SELECTION_UNBOUND")
            replay = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(replay.returncode, 1, replay.stderr)
            self.assertIn("C02 source target", replay.stderr)
            self.assertEqual(producer.read_bytes(), (PEER / producer.name).read_bytes())

    def test_prospective_or_materialization_selects_only_its_unselected_aliases(self):
        with tempfile.TemporaryDirectory(prefix="or-source-") as temporary:
            subject = Path(temporary) / "subject"
            git = ["git", "-c", f"core.hooksPath={os.devnull}"]
            subprocess.run([*git, "clone", "--shared", "--no-checkout", "-q", str(ROOT), str(subject)], check=True)
            subprocess.run([*git, "-C", str(subject), "sparse-checkout", "set", "skills"], check=True)
            subprocess.run([*git, "-C", str(subject), "checkout", "--detach", "-q", "HEAD"], check=True)
            target = subject / "skills/implementaudit/scripts"
            claim = (target / "claim-run-rotation.py").read_bytes()
            producer = target / "compaction-source-owner-codex-app.py"
            command = [sys.executable, str(ROOT / "scripts/package-contract.py"), "--repo-root", str(ROOT),
                       "--materialize-or-source", str(subject)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_route_fingerprint(subject)
            self.assertIn("unselected prospective OR source members", result.stdout)
            aliases = ROOT / "source-peers/native-runtime/prospective-or"
            for name in (producer.name, "owned_stdio_loop.py"):
                self.assertEqual((target / name).read_bytes(), (aliases / name).read_bytes())
                self.assertNotEqual((target / name).read_bytes(), (PEER / name).read_bytes())
            self.assertEqual((target / "owned_stdio_capture.py").read_bytes(),
                             (PEER / "owned_stdio_capture.py").read_bytes())
            self.assertEqual((target / "claim-run-rotation.py").read_bytes(), claim)
            self.assertIsNone(load("materialized_or_source", producer).selected_source_pin_v1())
            replay = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(replay.returncode, 1, replay.stderr)

    def c5_selected_source_fixture(self, mode):
        """Explicit historical/current source data; no host or native receipt."""
        temporary = tempfile.TemporaryDirectory(prefix="c5-selected-source-")
        self.addCleanup(temporary.cleanup)
        source = Path(temporary.name) / "source"
        fixture = load("composite_c5_selected_source_fixture", ROOT / "tests/c5-selected-source-fixture.py")
        fixture.materialize(ROOT, source, mode, archived=fixture.pre_f_members(ROOT))
        return source

    def test_c5_raw_export_oversize_refuses_before_kernel_open_work(self):
        """AppArmor raw_data open decompresses; advertised overflow must stop first."""
        owner = load('c5_export_preopen_bound', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        with tempfile.TemporaryDirectory(prefix='policy-preopen-bound-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'ci-large', b'x' * 17)
            with mock.patch.object(owner.os, 'open', side_effect=AssertionError('oversized export opened')), \
                 self.assertRaisesRegex(ValueError, 'advertised.*bound'):
                owner._bwrap_selected_export(entry, root, 16)

    def test_c5_raw_export_readback_rechecks_advertised_bound_before_open(self):
        """A larger replacement between reads must not trigger a second raw open."""
        owner = load('c5_export_readback_preopen', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        actual_read, actual_open = owner._bwrap_read, os.open
        with tempfile.TemporaryDirectory(prefix='policy-readback-preopen-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'ci-large', b'x' * 17)
            raw_path = root / 'raw_data/1/raw_data'
            raw_opens = []
            def open_counted(path, *args, **kwargs):
                if Path(path) == raw_path:
                    raw_opens.append(str(path))
                return actual_open(path, *args, **kwargs)
            def read_then_replace(path, maximum=4096):
                raw = actual_read(path, maximum)
                if Path(path) == raw_path:
                    raw_path.write_bytes(b'x' * 18)
                return raw
            with mock.patch.object(owner, '_bwrap_read', side_effect=read_then_replace), \
                 mock.patch.object(owner.os, 'open', side_effect=open_counted), \
                 self.assertRaisesRegex(ValueError, 'advertised.*bound'):
                owner._bwrap_selected_export(entry, root, 17)
            self.assertEqual(len(raw_opens), 1)

    def test_c5_tcpdump_diagnostic_retains_actual_export_without_loading_policy(self):
        """The selected refusal can be inspected without changing kernel policy."""
        owner = load('c5_tcpdump_diagnostic', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        actual_iterdir = Path.iterdir
        actual_receive = owner._bwrap_selected_export
        raw, digest = large_policy_export(70000, name='tcpdump')
        inventory = {'tcpdump': dict(attach='<unknown>', mode='enforce', sha256=digest)}
        context = dict(global_state={}, files={'/usr/sbin/apparmor_parser': {'sha256': '1' * 64}})
        with tempfile.TemporaryDirectory(prefix='tcpdump-diagnostic-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'tcpdump', raw)
            def entries_at(path):
                return iter([entry]) if str(path) == '/sys/kernel/security/apparmor/policy/profiles' else actual_iterdir(path)
            def receive_at(selected, kernel_root):
                self.assertEqual(str(kernel_root), '/sys/kernel/security/apparmor/policy')
                return actual_receive(selected, root)
            output = io.StringIO()
            with mock.patch.object(owner, '_bwrap_root'), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_context', return_value=context), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_inventory', return_value=inventory), \
                 mock.patch.object(Path, 'iterdir', entries_at), \
                 mock.patch.object(owner, '_bwrap_selected_export', side_effect=receive_at), \
                 mock.patch.object(owner, '_bwrap_regular', side_effect=FileNotFoundError), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=AssertionError('policy effect')), \
                 contextlib.redirect_stdout(output):
                self.assertEqual(owner.diagnose_hosted_bwrap_policy('tcpdump'), 0)
            record = json.loads(output.getvalue())
            self.assertEqual((record['authority'], record['policy_operations'], record['selected_name']),
                             ('NONE', 0, 'tcpdump'))
            self.assertEqual(record['exported']['bytes'], 70000)
            self.assertEqual(__import__('base64').b64decode(record['exported']['base64']), raw)
            self.assertEqual(record['attachment_observation']['status'], 'PROVED_NOMATCH')
            self.assertEqual(record['attachment_observation']['proof']['profile_sha256'], digest)
            self.assertEqual(set(record['source_files']), {'/etc/apparmor.d/usr.bin.tcpdump',
                                                          '/etc/apparmor.d/local/usr.bin.tcpdump'})
        with mock.patch.object(owner, '_bwrap_root', side_effect=AssertionError('invalid selection reached host')), \
             self.assertRaisesRegex(ValueError, 'selection'):
            owner.diagnose_hosted_bwrap_policy('../other')

    def test_c5_policy_reader_completes_short_reads_and_refuses_hidden_overflow(self):
        """One short read must neither truncate a valid export nor hide overflow."""
        owner = load('c5_incremental_export', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        actual_read = os.read
        with tempfile.TemporaryDirectory(prefix='policy-short-read-') as temporary:
            path = Path(temporary) / 'raw'
            path.write_bytes(b'0123456789')
            with mock.patch.object(owner.os, 'read', side_effect=lambda fd, count: actual_read(fd, min(count, 3))):
                self.assertEqual(owner._bwrap_read(path, 10), b'0123456789')
                with self.assertRaisesRegex(ValueError, 'bound'):
                    owner._bwrap_read(path, 9)

    def test_c5_policy_reader_refuses_same_bytes_physical_replacement(self):
        """Matching content does not authorize switching the captured file object."""
        owner = load('c5_export_replacement', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        actual_read = os.read
        with tempfile.TemporaryDirectory(prefix='policy-replace-') as temporary:
            path = Path(temporary) / 'raw'
            path.write_bytes(b'original bytes')
            changed = False
            def replace_on_read(fd, count):
                nonlocal changed
                if not changed:
                    changed = True
                    path.rename(path.with_name('old'))
                    path.write_bytes(b'original bytes')
                return actual_read(fd, count)
            with mock.patch.object(owner.os, 'read', side_effect=replace_on_read), \
                 self.assertRaisesRegex(ValueError, 'changed'):
                owner._bwrap_read(path, 100)

    def test_c5_selected_export_refuses_replacement_between_complete_reads(self):
        """Full-export bookends bind the object, not just identical second bytes."""
        owner = load('c5_export_bookend_identity', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        with tempfile.TemporaryDirectory(prefix='policy-readback-replace-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'ci-selected', b'same bytes')
            actual_read = owner._bwrap_read
            changed = False
            def replace_after_read(path, maximum=4096):
                nonlocal changed
                raw = actual_read(path, maximum)
                if Path(path).name == 'raw_data' and not changed:
                    changed = True
                    Path(path).rename(Path(path).with_name('old'))
                    Path(path).write_bytes(raw)
                return raw
            with mock.patch.object(owner, '_bwrap_read', side_effect=replace_after_read), \
                 self.assertRaisesRegex(ValueError, 'changed'):
                owner._bwrap_selected_export(entry, root)

    def test_c5_large_policy_export_reaches_bound_nonmatch_consumer(self):
        """A large permission blob must not force a small, safe attachment UNKNOWN."""
        owner = load('c5_large_export', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        raw, digest = large_policy_export(70000)
        row = dict(attach='<unknown>', mode='enforce', sha256=digest)
        with tempfile.TemporaryDirectory(prefix='policy-large-export-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'ci-large', raw)
            with self.assertRaisesRegex(ValueError, 'bound'):
                owner._bwrap_selected_export(entry, root, 65536)
            received = owner._bwrap_selected_export(entry, root)
            self.assertEqual(received['bytes'], 70000)
            decoded = __import__('base64').b64decode(received['base64'], validate=True)
            proof = owner._bwrap_prove_nonmatch(decoded, 'ci-large', row)
            owner.hosted_bwrap_policy_delta({'ci-large': row}, opaque_proofs={'ci-large': proof})
            self.assertEqual(proof['result'], 'PROVED_DFA_NOMATCH_BOTH_FIXED_PATHS')
            self.assertEqual(proof['raw_sha256'], hashlib.sha256(raw).hexdigest())

    def test_c5_raw_policy_bound_preserves_smaller_dfa_and_structural_limits(self):
        """The new raw-export budget does not enlarge attachment or parser work."""
        owner = load('c5_large_export_limits', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        raw, digest = large_policy_export(4 * 1024**2)
        row = dict(attach='<unknown>', mode='enforce', sha256=digest)
        with tempfile.TemporaryDirectory(prefix='policy-exact-bound-') as temporary:
            root = Path(temporary)
            entry = kernel_export_fixture(root, 'ci-large', raw)
            self.assertEqual(owner._bwrap_selected_export(entry, root)['bytes'], 4194304)
            self.assertEqual(owner._bwrap_prove_nonmatch(raw, 'ci-large', row)['profile_sha256'], digest)
            (root / 'raw_data/1/raw_data').write_bytes(raw + b'x')
            with self.assertRaisesRegex(ValueError, 'bound'):
                owner._bwrap_selected_export(entry, root)
        for value in (raw + b'x', raw[:-1], b'x' * 65537):
            with self.subTest(bytes=len(value)), self.assertRaises(ValueError):
                owner._bwrap_v5_profiles(value)
        with self.assertRaisesRegex(ValueError, 'DFA bound'):
            owner._bwrap_dfa_nonmatch(bytes(65537), '/usr/bin/bwrap')

    def test_c5_opaque_resolver_debits_actual_exports_against_same_aggregate(self):
        """Two individually bounded exports must not exceed the four-MiB batch."""
        owner = load('c5_export_aggregate', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        actual_iterdir = Path.iterdir
        actual_receive = owner._bwrap_selected_export
        for excess in (0, 1):
            with self.subTest(excess=excess), tempfile.TemporaryDirectory(prefix='policy-aggregate-') as temporary:
                root = Path(temporary)
                first, digest1 = large_policy_export(3 * 1024**2, name='first')
                second, digest2 = large_policy_export(1024**2 + excess, name='second')
                entries = [kernel_export_fixture(root, 'first', first),
                           kernel_export_fixture(root, 'second', second, '2')]
                inventory = {name: dict(attach='<unknown>', mode='enforce', sha256=digest)
                             for name, digest in [('first', digest1), ('second', digest2)]}
                def entries_at(path):
                    return iter(entries) if str(path) == '/sys/kernel/security/apparmor/policy/profiles' else actual_iterdir(path)
                def receive_at(entry, kernel_root, maximum):
                    self.assertEqual(str(kernel_root), '/sys/kernel/security/apparmor/policy')
                    return actual_receive(entry, root, maximum)
                with mock.patch.object(Path, 'iterdir', entries_at), \
                     mock.patch.object(owner, '_bwrap_selected_export', side_effect=receive_at), \
                     mock.patch.object(owner, 'hosted_bwrap_policy_inventory', return_value=inventory):
                    if excess:
                        with self.assertRaisesRegex(ValueError, 'advertised size exceeds bound'):
                            owner._bwrap_resolve_opaque(inventory)
                    else:
                        self.assertEqual(set(owner._bwrap_resolve_opaque(inventory)), {'first', 'second'})

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_current_reader_binds_before_owner_loading(self):
        """Break caught: a changed loader or implicit original profile reads host inputs."""
        observer = load("hosted_current_reader_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(observer, "hosted_current_owner", None)
        self.assertTrue(callable(receive), "bounded hosted current-owner receiving is absent")
        historical_source = self.c5_selected_source_fixture("HISTORICAL_HOSTED_READER")
        with mock.patch("subprocess.Popen", side_effect=AssertionError("reader dispatched a child")):
            current = receive(historical_source)
            self.assertEqual(current.PROFILE, "FIXED_GENUINE_C5_SHARED_IMAGE_CORRESPONDENCE_R4_BUILD_LOCAL_COMPRESSION_20261104_V1")
            self.assertEqual(hashlib.sha256(current.Q.LOADED_DRIVER).hexdigest(),
                             '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b')
            self.assertEqual(hashlib.sha256(current.SOURCES['skills/implementaudit/scripts/compile-work-graph.py'][0]).hexdigest(),
                             '62c3b0fb95bbf006ef81e981a16325395e6165ae65c901f667de0e60bf74de3c')
            loader = load("hosted_retained_r4_source", historical_source / "scripts/load-work-graph-c5-executor.py")
            initialized = loader._Engine(loader.R4_BUILD_CACHE_PROFILE,
                                        source_revision=loader.R4_INITIALIZATION_SOURCE_REVISION).load()
            self.assertEqual(hashlib.sha256(initialized.SOURCES['skills/implementaudit/scripts/compile-work-graph.py'][0]).hexdigest(),
                             '1e33ab31553903ca64f58b64673371e0ec4efdf3208031db79f50898744ca033')
            retained = loader._Engine(loader.R4_BUILD_CACHE_PROFILE,
                                     source_revision=loader.R4_BUILD_CACHE_SOURCE_REVISION).load()
            self.assertEqual(hashlib.sha256(retained.SOURCES['skills/implementaudit/scripts/compile-work-graph.py'][0]).hexdigest(),
                             'addcae949fdab009f7f0b4a9f023392309841c1798357ca89f9ec2b84d4c8ba9')
            self.assertEqual(observer.HOSTED_CURRENT105_LOADER_PIN,
                             {'bytes': 20466, 'sha256': 'cc2b2306e05d0845a0dcc809aaa886427009633a7390d7cdb664fbb9884aced9'})
            with tempfile.TemporaryDirectory(prefix="c5-hosted-loader-") as temporary:
                root = Path(temporary)
                (root / "scripts").mkdir()
                (root / "scripts/load-work-graph-c5-executor.py").write_bytes(b"raise AssertionError('must not execute')\n")
                with self.assertRaisesRegex(ValueError, "loader pin"):
                    receive(root)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_pin_receiving_retains_actual_mismatch(self):
        """Break caught: different host bytes are silently accepted or reprofiled."""
        observer = load("hosted_pin_receiving_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(observer, "hosted_pin_receiving", None)
        self.assertTrue(callable(receive), "literal hosted pin receiving is absent")
        original = load("hosted_pin_owner", self.c5_selected_source_fixture("R4_CURRENT") / "scripts/load-work-graph-c5-executor.py")
        base = original._Engine(original.CURRENT_PROFILE, source_revision=original.R4_COMPOSED_SOURCE_REVISION).load().B
        with tempfile.TemporaryDirectory(prefix="c5-hosted-pin-") as temporary:
            path = Path(temporary) / "input"
            path.write_bytes(b"abc")
            path.chmod(0o600)
            pin = dict(bytes=3, sha256="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                       mode=0o600, resolved=str(path), link=None)
            objects = {}
            first = receive(base, str(path), pin, objects)
            self.assertTrue(first["match"])
            self.assertEqual(objects[first["observed"]["sha256"]], b"abc")
            path.write_bytes(b"abd")
            second = receive(base, str(path), pin, objects)
            self.assertFalse(second["match"])
            self.assertEqual(second["expected"], pin)
            self.assertNotEqual(second["observed"]["sha256"], pin["sha256"])

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_nss_receiving_uses_original_refusals(self):
        """Break caught: nonzero identity or a broader NSS provider is called applicable."""
        observer = load("hosted_nss_receiving_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(observer, "hosted_nss_receiving", None)
        self.assertTrue(callable(receive), "literal hosted NSS receiving is absent")
        original = load("hosted_nss_owner", self.c5_selected_source_fixture("R4_CURRENT") / "scripts/load-work-graph-c5-executor.py")
        selected = original._Engine(original.CURRENT_PROFILE, source_revision=original.R4_COMPOSED_SOURCE_REVISION).load()
        # Explicit source-control data for the unchanged NSS parser, not a host receipt.
        objects = {}
        observed = dict(files={}, nscd={name: {"kind": "MISSING"} for name in selected.B._NSCD})
        for name, raw in [("/etc/passwd", b"root:x:0:0:root:/root:/bin/bash\n"),
                          ("/etc/nsswitch.conf", b"passwd: files\n")]:
            digest = hashlib.sha256(raw).hexdigest()
            objects[digest] = raw
            observed["files"][name] = dict(kind="FILE", resolved=name, mode=0o644, sha256=digest)
        zero = dict(uid=0, euid=0, gid=0, egid=0)
        self.assertTrue(receive(selected.D, observed, objects, zero)["match"])
        self.assertFalse(receive(selected.D, observed, objects, dict(zero, uid=1001))["match"])
        raw = b"passwd: files systemd\n"
        digest = hashlib.sha256(raw).hexdigest()
        objects[digest] = raw
        observed["files"]["/etc/nsswitch.conf"]["sha256"] = digest
        refusal = receive(selected.D, observed, objects, zero)
        self.assertFalse(refusal["match"])
        self.assertIn("files-only", refusal["reason"])

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_git_receiving_bounds_output_and_waits(self):
        """Break caught: output overflow or timeout leaks the owned ordinary Git child."""
        observer = load("hosted_git_receiving_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        run = getattr(observer, "hosted_git", None)
        self.assertTrue(callable(run), "bounded hosted Git receiving is absent")
        with tempfile.TemporaryDirectory(prefix="c5-hosted-command-") as temporary:
            records = []
            raw = run(["--version"], Path(temporary), records)
            self.assertTrue(raw.startswith(b"git version "))
            self.assertTrue(records[-1]["wait_reaped"])
            self.assertTrue(records[-1]["owned_group_absent"])
            self.assertTrue(records[-1]["descriptor_restoration"])
            with self.assertRaisesRegex(ValueError, "output bound"):
                run(["--version"], Path(temporary), records, stream_limit=3)
            self.assertTrue(records[-1]["output_overflow"])
            self.assertTrue(records[-1]["wait_reaped"])
            with self.assertRaisesRegex(ValueError, "wall bound"):
                run(["-c", "alias.c5wait=!sleep 2", "c5wait"], Path(temporary), records, wall_seconds=0.03)
            self.assertTrue(records[-1]["timed_out"])
            self.assertTrue(records[-1]["wait_reaped"])

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_deadline_stops_work_and_preserves_terminal_receiving(self):
        """Break caught: the whole-operation deadline becomes an ordinary refusal and starts more work."""
        observer = load("hosted_deadline_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        loader_raw = (ROOT / "scripts/load-work-graph-c5-executor.py").read_bytes()
        for point in ("host_inputs", "source_preparation", "current_owner"):
            with self.subTest(point=point), contextlib.ExitStack() as stack:
                handlers = {}
                def install(signum, handler):
                    if callable(handler):
                        handlers["deadline"] = handler
                    return "CONTROL_OLD_HANDLER"
                def expire(*args, **kwargs):
                    handlers["deadline"](None, None)
                stack.enter_context(mock.patch.object(observer.resource, "setrlimit"))
                signals = stack.enter_context(mock.patch.object(observer.signal, "signal", side_effect=install))
                alarms = stack.enter_context(mock.patch.object(observer.signal, "alarm"))
                for name in ("getuid", "geteuid", "getgid", "getegid"):
                    stack.enter_context(mock.patch.object(observer.os, name, return_value=0))
                stack.enter_context(mock.patch.object(observer, "fds", return_value={"CONTROL": "UNCHANGED"}))
                owner = stack.enter_context(mock.patch.object(observer, "hosted_current_owner",
                    return_value=Namespace(PROFILE="CONTROL_ONLY", SOURCES={
                        "scripts/load-work-graph-c5-executor.py": (loader_raw, None)})))
                inputs = stack.enter_context(mock.patch.object(observer, "receive_hosted_inputs", return_value={}))
                temporary = stack.enter_context(mock.patch("tempfile.mkdtemp", return_value="/CONTROL_ONLY_NOT_CREATED"))
                prepare = stack.enter_context(mock.patch.object(observer, "prepare_hosted_source",
                    side_effect=ValueError("controlled stop before source effects")))
                {"current_owner": owner, "host_inputs": inputs, "source_preparation": prepare}[point].side_effect = expire
                output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                code = observer.receive_hosted_prerequisites("a" * 40)
                if point != "source_preparation":
                    prepare.assert_not_called()
                    temporary.assert_not_called()
                else:
                    prepare.assert_called_once()
                if point == "current_owner":
                    inputs.assert_not_called()
                self.assertEqual(code, 2)
                report = json.loads(output.getvalue())
                if point != "current_owner":
                    self.assertEqual(report["loader"], dict(bytes=len(loader_raw),
                        sha256=hashlib.sha256(loader_raw).hexdigest()))
                self.assertTrue(report["deadline_exceeded"])
                self.assertEqual(report["terminal"]["outcome"], "DEADLINE_EXCEEDED")
                self.assertTrue(report["descriptor_restoration"])
                self.assertEqual(report["overall_admission"], "UNQUALIFIED")
                self.assertFalse(report["original19_started"])
                if point == "source_preparation":
                    self.assertEqual(report["source_preparation"]["commands"], [])
                self.assertEqual(alarms.call_args_list, [mock.call(240), mock.call(0)])
                self.assertEqual(signals.call_args, mock.call(observer.signal.SIGALRM, "CONTROL_OLD_HANDLER"))
        deadline = observer.HostedPrerequisiteDeadline
        self.assertFalse(issubclass(deadline, (OSError, ValueError)))
        base = Namespace(capture_selector=mock.Mock(side_effect=deadline("CONTROL_ONLY")))
        with self.assertRaises(deadline):
            observer.hosted_pin_receiving(base, "/CONTROL_ONLY", {}, {})
        provider = Namespace(_validate_nss=mock.Mock(side_effect=deadline("CONTROL_ONLY")))
        with self.assertRaises(deadline):
            observer.hosted_nss_receiving(provider, {}, {}, dict(uid=0, euid=0, gid=0, egid=0))
        base = Namespace(capture_selector=mock.Mock(return_value={"kind": "MISSING"}),
            SPEC={"python_target": "/CONTROL_ONLY", "runtime_pins": {"/CONTROL_ONLY": {"sha256": "0" * 64}}},
            _PYTHON_ALIASES=(), _NSCD=())
        provider = Namespace(SPEC={"startup_pins": {}, "native_pins": {}}, _ABSENT=(),
            _validate_nss=mock.Mock(), _startup=mock.Mock(side_effect=deadline("CONTROL_ONLY")))
        with self.assertRaises(deadline):
            observer.receive_hosted_inputs(Namespace(B=base, D=provider, CHECK=mock.Mock()))

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_git_setup_failures_retain_attempt_and_close_owned_child(self):
        """Break caught: selector setup fails after spawn with no retained attempt or child cleanup."""
        observer = load("hosted_git_setup_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        for point in ("selector", "registration", "spawn", "deadline"):
            with self.subTest(point=point), contextlib.ExitStack() as stack:
                process = Namespace(pid=424242, returncode=None, stdout=mock.Mock(), stderr=mock.Mock())
                def wait(timeout):
                    process.returncode = -9
                    return process.returncode
                process.wait = mock.Mock(side_effect=wait)
                def killpg(pid, signum):
                    self.assertEqual(pid, process.pid)
                    if signum == 0:
                        raise ProcessLookupError("CONTROL_ONLY absent group")
                kills = stack.enter_context(mock.patch.object(observer.os, "killpg", side_effect=killpg))
                stack.enter_context(mock.patch.object(observer.os, "set_blocking"))
                stack.enter_context(mock.patch.object(observer, "fds", return_value={"CONTROL": "UNCHANGED"}))
                spawn = stack.enter_context(mock.patch.object(observer.subprocess, "Popen", return_value=process))
                selector = mock.Mock()
                selector.get_map.return_value = {}
                select = stack.enter_context(mock.patch.object(observer.selectors, "DefaultSelector", return_value=selector))
                error = observer.HostedPrerequisiteDeadline if point == "deadline" else OSError
                failure = error("CONTROL_ONLY setup refusal")
                if point == "registration":
                    selector.register.side_effect = failure
                elif point == "spawn":
                    spawn.side_effect = failure
                else:
                    select.side_effect = failure
                records = []
                with self.assertRaisesRegex(error, "CONTROL_ONLY setup refusal"):
                    observer.hosted_git(["--version"], Path("/CONTROL_ONLY"), records)
                self.assertEqual(len(records), 1)
                record = records[0]
                self.assertEqual(record["exception"]["type"], error.__name__)
                self.assertFalse(record["command_received"])
                self.assertTrue(record["descriptor_restoration"])
                if point == "spawn":
                    self.assertFalse(record["process_handle_returned"])
                    self.assertEqual(record["process_creation_outcome"], "UNOBSERVED_NO_HANDLE_RETURNED")
                    self.assertIsNone(record["pid"])
                    self.assertFalse(record["wait_reaped"])
                    process.wait.assert_not_called()
                    kills.assert_not_called()
                    select.assert_not_called()
                else:
                    self.assertTrue(record["process_handle_returned"])
                    self.assertTrue(record["wait_reaped"])
                    self.assertTrue(record["owned_group_absent"])
                    self.assertEqual(kills.call_args_list,
                        [mock.call(process.pid, observer.signal.SIGKILL), mock.call(process.pid, 0)])
                    process.wait.assert_called_once_with(timeout=5)
                    process.stdout.close.assert_called_once()
                    process.stderr.close.assert_called_once()
                    if point == "registration":
                        selector.close.assert_called_once()

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_source_preparation_uses_genuine_complete_clone(self):
        """Break caught: shallow/shared source or wrong commit is promoted into current inputs."""
        observer = load("hosted_source_preparation_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        prepare = getattr(observer, "prepare_hosted_source", None)
        self.assertTrue(callable(prepare), "genuine hosted standalone source preparation is absent")
        with tempfile.TemporaryDirectory(prefix="c5-hosted-clone-") as temporary:
            fixture = Path(temporary) / "fixture"
            output = Path(temporary) / "received"
            fixture.mkdir(mode=0o700)
            output.mkdir(mode=0o700)
            environment = dict(observer.ENV, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
            def git(*arguments):
                return subprocess.run(["/usr/bin/git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                    "-c", "user.name=C5 source control", "-c", "user.email=c5-source-control@example.invalid",
                    "-C", str(fixture), *arguments], env=environment, check=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
            # A tiny genuine Git fixture; no product repository commit or native claim.
            git("init")
            (fixture / "input.txt").write_bytes(b"source-control\n")
            git("add", "input.txt")
            git("commit", "-m", "Disposable source-control fixture")
            expected = git("rev-parse", "HEAD").decode().strip()
            records = []
            with mock.patch.object(observer, "HOSTED_SOURCE_URL", fixture.as_uri()):
                try:
                    result = prepare(fixture, output, expected, records=records)
                except ValueError as exc:
                    self.fail(str(exc) + "; actual command prefix: " + json.dumps(records[-1:]))
            source = Path(result["path"])
            self.assertEqual(result["source_commit"], expected)
            self.assertFalse((source / ".git/shallow").exists())
            self.assertFalse((source / ".git/objects/info/alternates").exists())
            self.assertTrue(result["clean"])
            self.assertTrue(result["complete_objects"])
            self.assertTrue(all(item["wait_reaped"] and item["owned_group_absent"] for item in result["commands"]))
            original = load("hosted_source_namespace_owner", self.c5_selected_source_fixture("R4_CURRENT") / "scripts/load-work-graph-c5-executor.py")
            owner = original._Engine(original.CURRENT_PROFILE, source_revision=original.R4_COMPOSED_SOURCE_REVISION).load()
            objects = {}
            captured = owner.B.complete_source(source, objects)
            try:
                owner.P.validate_git_namespace(captured["state"], objects)
            except ValueError as exc:
                import configparser
                config = configparser.RawConfigParser()
                config.read_string(objects[captured["state"]["files"][".git/config"]["sha256"]].decode())
                self.fail(str(exc) + "; fresh config keys: " + json.dumps({s: list(config[s]) for s in config.sections()}))
            self.assertIn(".git/config", captured["state"]["files"])
            self.assertNotIn(b"extraheader", objects[captured["state"]["files"][".git/config"]["sha256"]])

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_source_refuses_alias_and_unbound_expected_identity(self):
        """Break caught: preparation mutates the executing source or accepts an unbound ref."""
        observer = load("hosted_source_guard_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        prepare = getattr(observer, "prepare_hosted_source", None)
        self.assertTrue(callable(prepare), "genuine hosted standalone source preparation is absent")
        with mock.patch("subprocess.Popen", side_effect=AssertionError("refusal dispatched Git")):
            with self.assertRaisesRegex(ValueError, "source/output"):
                prepare(ROOT, ROOT / "must-not-be-created", "a" * 40)
            with tempfile.TemporaryDirectory(prefix="c5-hosted-invalid-ref-") as temporary:
                with self.assertRaisesRegex(ValueError, "expected source commit"):
                    prepare(ROOT, Path(temporary), "refs/heads/main")

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted prerequisites")
    def test_c5_hosted_input_report_cannot_promote_a_selected_pin_red(self):
        """Break caught: aggregate receiving hides a literal startup mismatch or grants admission."""
        observer = load("hosted_input_report_control", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(observer, "receive_hosted_inputs", None)
        self.assertTrue(callable(receive), "hosted selected-input receiving is absent")
        historical_source = self.c5_selected_source_fixture("HISTORICAL_HOSTED_READER")
        current = observer.hosted_current_owner(historical_source)
        original = current.B.capture_selector
        def changed(name, objects, **kwargs):
            observed = original(name, objects, **kwargs)
            if str(name) == "/etc/ld.so.cache" and observed["kind"] == "FILE":
                observed = dict(observed, sha256="0" * 64)
            return observed
        with mock.patch.object(current.B, "capture_selector", side_effect=changed), \
                mock.patch("subprocess.Popen", side_effect=AssertionError("host input reader dispatched")):
            result = receive(current)
        cache = next(item for item in result["pins"] if item["path"] == "/etc/ld.so.cache")
        self.assertFalse(cache["match"])
        self.assertFalse(result["unchanged_owner_full_startup"]["match"])
        self.assertEqual(result["overall_admission"], "UNQUALIFIED")
        self.assertFalse(result["provider_acquired"])
        self.assertFalse(result["native_admission"])

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_package_pin_refuses_before_archive_parsing(self):
        owner = load("c5_hosted_package_pin", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        decode = getattr(owner, "decode_hosted_launcher", None)
        self.assertTrue(callable(decode), "bounded hosted launcher prerequisite is absent")
        with mock.patch.object(owner, "hosted_archive_data", side_effect=AssertionError("unpinned package parsed")):
            for raw in (b"", b"x" * 50178, b"x" * 50179):
                with self.subTest(size=len(raw)), self.assertRaisesRegex(ValueError, "package pin"):
                    decode(raw)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_vendored_launcher_decodes_without_network(self):
        owner = load("c5_vendored_launcher", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner, "hosted_download", side_effect=AssertionError("vendor download attempted")):
            for offline in (True, False):
                launcher, package = owner.hosted_launcher_package(offline=offline)
                self.assertEqual(len(launcher), owner.PIN["bytes"])
                self.assertEqual(hashlib.sha256(launcher).hexdigest(), owner.PIN["sha256"])
                self.assertEqual(package, {"path": owner.HOSTED_PACKAGE_MEMBER})

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_corrupt_or_aliased_vendor_refuses_without_fallback(self):
        owner = load("c5_invalid_vendor", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with tempfile.TemporaryDirectory(prefix="c5-invalid-vendor-") as temporary, \
                mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(owner, "hosted_download", side_effect=AssertionError("bad vendor fell back")):
            vendor = Path(temporary) / "bubblewrap.deb"
            with mock.patch.object(owner, "HOSTED_PACKAGE_MEMBER", str(vendor)):
                vendor.write_bytes(b"x" * owner.HOSTED_PACKAGE_PIN["bytes"])
                with self.assertRaisesRegex(ValueError, "package pin"):
                    owner.hosted_launcher_package()
                vendor.unlink()
                vendor.symlink_to(Path(temporary) / "missing")
                with self.assertRaisesRegex(ValueError, "vendor.*type"):
                    owner.hosted_launcher_package()

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_missing_vendor_falls_back_only_outside_ci(self):
        owner = load("c5_missing_vendor", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        package = (ROOT / owner.HOSTED_PACKAGE_MEMBER).read_bytes()
        with tempfile.TemporaryDirectory(prefix="c5-missing-vendor-") as temporary, \
                mock.patch.object(owner, "HOSTED_PACKAGE_MEMBER", str(Path(temporary) / "absent.deb")), \
                mock.patch.object(owner, "hosted_download", return_value=package) as download:
            for offline, environment in ((True, {}), (False, {"CI": "true"}),
                                         (False, {"GITHUB_ACTIONS": "true"})):
                with self.subTest(offline=offline, environment=environment), \
                        mock.patch.dict(os.environ, environment, clear=True):
                    with self.assertRaisesRegex(ValueError, "vendor.*required"):
                        owner.hosted_launcher_package(offline=offline)
                    download.assert_not_called()
            with mock.patch.dict(os.environ, {}, clear=True):
                launcher, source = owner.hosted_launcher_package()
            download.assert_called_once_with()
            self.assertEqual(hashlib.sha256(launcher).hexdigest(), owner.PIN["sha256"])
            self.assertEqual(source, {"url": owner.HOSTED_PACKAGE_URL})

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_archive_refuses_ambiguous_or_truncated_members(self):
        owner = load("c5_hosted_archive", ROOT / "scripts/qualify-work-graph-c5-setup.py")

        def ar(rows):
            out = bytearray(b"!<arch>\n")
            for name, raw in rows:
                out.extend((name.ljust(16) + "0".ljust(12) + "0".ljust(6)
                            + "0".ljust(6) + "100644".ljust(8) + str(len(raw)).ljust(10) + "`\n").encode())
                out.extend(raw + (b"\n" if len(raw) % 2 else b""))
            return bytes(out)

        rows = [("debian-binary", b"2.0\n"), ("control.tar.zst", b"control"), ("data.tar.zst", b"data")]
        self.assertEqual(owner.hosted_archive_data(ar(rows)), b"data")
        bad = [b"bad", ar(rows)[:-1], ar(rows + [rows[-1]]), ar(rows[::-1]),
               ar([(rows[0][0], b"3.0\n")] + rows[1:]), ar(rows[:2] + [("elsewhere", b"data")])]
        for raw in bad:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                owner.hosted_archive_data(raw)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_download_is_fixed_bounded_and_refuses_redirects(self):
        owner = load("c5_hosted_download", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.status = 200; response.geturl.return_value = owner.HOSTED_PACKAGE_URL
        response.headers = {"Content-Length": "50178"}; response.read.return_value = b"bounded-response-control"
        opener = mock.MagicMock(); opener.open.return_value = response
        with mock.patch("urllib.request.build_opener", return_value=opener) as build:
            self.assertEqual(owner.hosted_download(), b"bounded-response-control")
            request = opener.open.call_args.args[0]
            self.assertEqual(request.full_url, owner.HOSTED_PACKAGE_URL)
            self.assertEqual(opener.open.call_args.kwargs, {"timeout": 15})
            response.read.assert_called_once_with(50179)
            with self.assertRaisesRegex(ValueError, "redirect"):
                build.call_args.args[0]().redirect_request(None, None, 302, None, {}, "https://elsewhere.invalid/")
            for status, url, size in [(201, owner.HOSTED_PACKAGE_URL, "50178"),
                                      (200, "https://elsewhere.invalid/", "50178"),
                                      (200, owner.HOSTED_PACKAGE_URL, "50179")]:
                response.status = status; response.geturl.return_value = url
                response.headers = {"Content-Length": size}; response.read.reset_mock()
                with self.assertRaises(ValueError):
                    owner.hosted_download()
                response.read.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_zstd_refuses_errors_and_output_overflow(self):
        owner = load("c5_hosted_zstd", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        raw = b"constructed compressed-input control"
        package_pin = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        library = mock.MagicMock()
        with mock.patch.object(owner, "HOSTED_PACKAGE_PIN", package_pin), \
                mock.patch.object(owner, "hosted_archive_data", return_value=b"compressed"), \
                mock.patch.object(owner, "hosted_tar_launcher", side_effect=AssertionError("unbounded tar parsed")), \
                mock.patch("ctypes.CDLL", return_value=library) as opened:
            for size, error in [(0, 0), (1048577, 0), (18446744073709551615, 1)]:
                library.ZSTD_decompress.return_value = size; library.ZSTD_isError.return_value = error
                with self.subTest(size=size), self.assertRaisesRegex(ValueError, "zstd"):
                    owner.decode_hosted_launcher(raw)
                self.assertEqual(library.ZSTD_decompress.call_args.args[1], 1048576)
            self.assertEqual(opened.call_args.args, ("/lib/x86_64-linux-gnu/libzstd.so.1",))
            opened.side_effect = OSError("selected installed library unavailable")
            with self.assertRaisesRegex(OSError, "unavailable"):
                owner.decode_hosted_launcher(raw)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_tar_selects_only_one_exact_regular_launcher(self):
        import tarfile
        owner = load("c5_hosted_tar", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        payload = b"constructed parser control; no original-provider credit"
        pin = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}

        def archive(name="./usr/bin/bwrap", mode=0o755, kind=tarfile.REGTYPE, duplicate=False, data=payload):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as tar:
                for _ in range(2 if duplicate else 1):
                    member = tarfile.TarInfo(name); member.mode = mode; member.type = kind
                    member.uid = member.gid = 0; member.size = len(data) if kind == tarfile.REGTYPE else 0
                    member.linkname = "/elsewhere" if kind != tarfile.REGTYPE else ""
                    tar.addfile(member, io.BytesIO(data) if kind == tarfile.REGTYPE else None)
            return buf.getvalue()

        with mock.patch.object(owner, "PIN", pin):
            self.assertEqual(owner.hosted_tar_launcher(archive()), payload)
            for raw in (archive(name="usr/bin/bwrap"), archive(mode=0o4755), archive(kind=tarfile.SYMTYPE),
                        archive(duplicate=True), archive(data=payload + b"x"), archive(data=b"x" * len(payload)),
                        b"x" * (1048576 + 1), b"invalid tar"):
                with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                    owner.hosted_tar_launcher(raw)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_launcher_write_is_exclusive_and_read_back(self):
        owner = load("c5_hosted_write", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        payload = b"constructed exclusive-write control; no original-provider credit"
        pin = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
        with tempfile.TemporaryDirectory(prefix="c5-launcher-write-") as tmp, mock.patch.object(owner, "PIN", pin):
            parent = os.open(tmp, os.O_RDONLY | os.O_DIRECTORY)
            try:
                result = owner.write_hosted_launcher(parent, payload)
                target = Path(tmp) / "bwrap"
                self.assertEqual(target.read_bytes(), payload)
                self.assertEqual(target.stat().st_mode & 0o7777, 0o755)
                self.assertEqual(result["sha256"], pin["sha256"])
                with self.assertRaises(FileExistsError):
                    owner.write_hosted_launcher(parent, payload)
                self.assertEqual(target.read_bytes(), payload)
                target.unlink(); target.symlink_to(Path(tmp) / "unselected")
                with self.assertRaises(FileExistsError):
                    owner.write_hosted_launcher(parent, payload)
                self.assertFalse((Path(tmp) / "unselected").exists())
                target.unlink()
                with self.assertRaisesRegex(ValueError, "launcher pin"):
                    owner.write_hosted_launcher(parent, payload + b"x")
                self.assertFalse(target.exists())
                os.chmod(tmp, 0o777)
                with self.assertRaisesRegex(ValueError, "parent metadata"):
                    owner.write_hosted_launcher(parent, payload)
                self.assertFalse(target.exists())
                os.chmod(tmp, 0o700)
            finally:
                os.close(parent)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_launcher_handles_short_write_and_refuses_stalled_write(self):
        owner = load("c5_hosted_short_write", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        payload = b"constructed short-write control"
        pin = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
        real_write = os.write
        with tempfile.TemporaryDirectory(prefix="c5-launcher-short-") as tmp, mock.patch.object(owner, "PIN", pin):
            parent = os.open(tmp, os.O_RDONLY | os.O_DIRECTORY)
            try:
                with mock.patch.object(owner.os, "write", side_effect=lambda fd, raw: real_write(fd, raw[:3])):
                    owner.write_hosted_launcher(parent, payload)
                self.assertEqual((Path(tmp) / "bwrap").read_bytes(), payload)
                (Path(tmp) / "bwrap").unlink()
                with mock.patch.object(owner.os, "write", return_value=0), self.assertRaisesRegex(ValueError, "stalled"):
                    owner.write_hosted_launcher(parent, payload)
                self.assertEqual((Path(tmp) / "bwrap").read_bytes(), b"")
            finally:
                os.close(parent)

    @unittest.skipUnless(sys.platform == "linux", "fixed Linux hosted launcher prerequisite")
    def test_c5_hosted_provision_requires_root_before_fetch_or_target_access(self):
        owner = load("c5_hosted_authority", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner.os, "geteuid", return_value=1001), \
                mock.patch.object(owner.os, "getegid", return_value=1001), \
                mock.patch.object(owner, "hosted_download", side_effect=AssertionError("unadmitted network")), \
                mock.patch.object(owner, "hosted_parent", side_effect=AssertionError("unadmitted target")):
            with self.assertRaisesRegex(ValueError, "root"):
                owner.provision_hosted_launcher()

    def test_c5_bwrap_policy_definition_and_child_boundary_are_exact(self):
        owner = load("c5_bwrap_policy_definition", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        policy = owner.HOSTED_BWRAP_POLICY
        self.assertEqual(hashlib.sha256(policy).hexdigest(), owner.HOSTED_BWRAP_POLICY_SHA256)
        self.assertIn(b"abi <abi/4.0>,", policy)
        self.assertIn(b" /usr/bin/bwrap flags=(attach_disconnected)", policy)
        self.assertIn(b"audit deny capability,", policy)
        self.assertNotIn(b"unconfined", policy)
        self.assertNotIn(b"include", policy)

    def test_c5_bwrap_policy_refuses_competing_or_unrelated_kernel_changes(self):
        owner = load("c5_bwrap_policy_delta", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        before = {"unprivileged_userns": dict(attach="unprivileged_userns", mode="enforce", sha256="a" * 64)}
        after = dict(before, **{owner.HOSTED_BWRAP_NAMES[0]: dict(attach="/usr/bin/bwrap", mode="enforce", sha256="b" * 64),
                               owner.HOSTED_BWRAP_NAMES[1]: dict(attach=owner.HOSTED_BWRAP_NAMES[1], mode="enforce", sha256="c" * 64)})
        owner.hosted_bwrap_policy_delta(before, after)
        for attach in ("/usr/bin/bwrap", "/bin/bwrap", "/usr/bin/*", "<unknown>"):
            with self.subTest(attach=attach), self.assertRaises(ValueError):
                owner.hosted_bwrap_policy_delta(dict(before, foreign=dict(attach=attach, mode="enforce", sha256="d" * 64)))
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_delta(after)
        changed = dict(after, unrelated=dict(attach="/bin/unrelated", mode="enforce", sha256="e" * 64))
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_delta(before, changed)
        changed = dict(after)
        changed[owner.HOSTED_BWRAP_NAMES[0]] = dict(after[owner.HOSTED_BWRAP_NAMES[0]], mode="complain")
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_delta(before, changed)

    def test_c5_bwrap_policy_requires_root_before_reads_or_effects(self):
        owner = load("c5_bwrap_policy_authority", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner.os, "geteuid", return_value=1001), \
             mock.patch.object(owner.os, "getegid", return_value=1001), \
             mock.patch.object(owner, "hosted_bwrap_policy_context", side_effect=AssertionError("unadmitted read")), \
             mock.patch.object(owner, "hosted_bwrap_policy_parser", side_effect=AssertionError("unadmitted policy effect")):
            for method in (owner.provision_hosted_bwrap_policy, owner.finalize_hosted_bwrap_policy):
                with self.assertRaisesRegex(ValueError, "root"):
                    method()

        with mock.patch.object(owner.os, "geteuid", return_value=0), \
             mock.patch.object(owner.os, "getegid", return_value=0), \
             mock.patch.dict(owner.os.environ, {}, clear=True), \
             mock.patch.object(owner, "hosted_bwrap_policy_context", side_effect=AssertionError("non-hosted read")):
            for method in (owner.provision_hosted_bwrap_policy, owner.finalize_hosted_bwrap_policy):
                with self.assertRaisesRegex(ValueError, "GitHub-hosted"):
                    method()

    def test_c5_bwrap_policy_parser_cannot_replace_or_write_cache(self):
        owner = load("c5_bwrap_policy_parser", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"", b"")) as run:
            owner.hosted_bwrap_policy_parser("--skip-kernel-load")
            command = run.call_args.args[0]
            self.assertIn("--config-file=/dev/null", command)
            self.assertIn("--skip-cache", command)
            self.assertIn("--skip-read-cache", command)
            self.assertIn("--jobs=0", command)
            self.assertEqual(run.call_args.kwargs["input"], owner.HOSTED_BWRAP_POLICY)
            self.assertEqual(run.call_args.kwargs["env"], owner.ENV)
            for operation in ("--replace", "--remove"):
                with self.assertRaises(ValueError):
                    owner.hosted_bwrap_policy_parser(operation)
            self.assertEqual(run.call_count, 1)

    @unittest.skipUnless(sys.platform == "linux", "ordinary exclusive receipt controls")
    def test_c5_bwrap_policy_receipt_is_exclusive_and_never_follows_links(self):
        owner = load("c5_bwrap_policy_receipt", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with tempfile.TemporaryDirectory(prefix="c5-policy-receipt-") as temporary:
            parent = os.open(temporary, os.O_RDONLY | os.O_DIRECTORY)
            try:
                descriptor = owner.create_hosted_bwrap_receipt(parent)
                os.close(descriptor)
                path = Path(temporary) / owner.HOSTED_BWRAP_RECEIPT
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                with self.assertRaises(FileExistsError):
                    owner.create_hosted_bwrap_receipt(parent)
                path.unlink()
                sentinel = Path(temporary) / "sentinel"
                sentinel.write_bytes(b"unchanged")
                path.symlink_to(sentinel)
                with self.assertRaises(FileExistsError):
                    owner.create_hosted_bwrap_receipt(parent)
                self.assertEqual(sentinel.read_bytes(), b"unchanged")
            finally:
                os.close(parent)

    def test_c5_bwrap_policy_changed_launcher_refuses_before_any_parser(self):
        owner = load("c5_bwrap_policy_changed_binary", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        states = {'/sys/module/apparmor/parameters/enabled': b'Y\n',
                  '/proc/sys/kernel/apparmor_restrict_unprivileged_userns': b'1\n',
                  '/proc/sys/kernel/unprivileged_userns_clone': b'1\n'}
        def regular(path, maximum):
            return b'changed binary', [1, 2, 0o100755, 1, 14, 5, 6, 0, 0]
        with mock.patch.object(owner, '_bwrap_disk_policies', return_value=[]), \
             mock.patch.object(owner, '_bwrap_read', side_effect=lambda path, maximum: states[path]), \
             mock.patch.object(owner, '_bwrap_regular', side_effect=regular), \
             mock.patch.object(owner.subprocess, 'run', side_effect=AssertionError('changed binary reached parser')) as run:
            with self.assertRaisesRegex(ValueError, 'launcher pin'):
                owner.hosted_bwrap_policy_context()
            run.assert_not_called()

    def test_c5_bwrap_policy_observation_refuses_pending_or_replaced_policy(self):
        owner = load("c5_bwrap_policy_rollback", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        current = dict(global_state={'restricted': '1'}, files={})
        loaded = {owner.HOSTED_BWRAP_NAMES[0]: dict(attach='/usr/bin/bwrap', mode='enforce', sha256='a'*64),
                  owner.HOSTED_BWRAP_NAMES[1]: dict(attach=owner.HOSTED_BWRAP_NAMES[1], mode='enforce', sha256='b'*64)}
        record = dict(schema='implementaudit.hosted-bwrap-policy.v1', state='ACTIVE',
                      profile_sha256=owner.HOSTED_BWRAP_POLICY_SHA256, context=current, loaded=loaded)
        owner.hosted_bwrap_policy_observation(record, current, loaded)
        for changed in (dict(record, state='PENDING'), dict(record, profile_sha256='0'*64),
                        dict(record, unknown=True), dict(record, context=dict(global_state={'restricted': '0'}, files={}))):
            with self.assertRaises(ValueError):
                owner.hosted_bwrap_policy_observation(changed, current, loaded)
        changed = dict(loaded)
        changed[owner.HOSTED_BWRAP_NAMES[0]] = dict(loaded[owner.HOSTED_BWRAP_NAMES[0]], sha256='c'*64)
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_observation(record, current, changed)

    def test_c5_bwrap_policy_existing_disk_definition_refuses_without_effect(self):
        owner = load("c5_bwrap_policy_existing_disk", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner, '_bwrap_disk_policies', return_value=['/etc/apparmor.d/bwrap']), \
             mock.patch.object(owner.subprocess, 'run', side_effect=AssertionError('existing policy reached parser')) as run:
            with self.assertRaisesRegex(ValueError, 'existing bwrap policy file'):
                owner.hosted_bwrap_policy_context()
            run.assert_not_called()

    def test_c5_bwrap_policy_finalization_retains_live_labels_and_receipt(self):
        owner = load("c5_bwrap_policy_nonremoving_finalization", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        current = dict(global_state={'restricted': '1'}, files={})
        loaded = {owner.HOSTED_BWRAP_NAMES[0]: dict(attach='/usr/bin/bwrap', mode='enforce', sha256='a'*64),
                  owner.HOSTED_BWRAP_NAMES[1]: dict(attach=owner.HOSTED_BWRAP_NAMES[1], mode='enforce', sha256='b'*64)}
        record = dict(schema='implementaudit.hosted-bwrap-policy.v1', state='ACTIVE',
                      profile_sha256=owner.HOSTED_BWRAP_POLICY_SHA256, context=current, loaded=loaded)
        live = []
        def after_inventory():
            live.append(424242)  # New managed execution after the observed inventory.
            return current
        with tempfile.TemporaryDirectory(prefix='c5-retained-policy-') as temporary:
            path = Path(temporary) / 'owned.json'
            raw = (json.dumps(record) + '\n').encode()
            path.write_bytes(raw);path.chmod(0o600)
            observed = owner.identity(path.stat())
            with mock.patch.object(owner, '_bwrap_root'), \
                 mock.patch.object(owner, 'HOSTED_BWRAP_RECEIPT', str(path)), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_inventory', return_value=loaded), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_context', side_effect=after_inventory), \
                 mock.patch.object(owner, '_bwrap_regular', return_value=(raw, observed)), \
                 mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=AssertionError('finalizer changed kernel policy')) as parser, \
                 mock.patch.object(owner.os, 'unlink', side_effect=AssertionError('finalizer deleted retained receipt')), \
                 contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(owner.finalize_hosted_bwrap_policy(), 0)
            self.assertEqual(live, [424242])
            parser.assert_not_called()
            self.assertEqual(path.read_bytes(), raw)
            result = json.loads(output.getvalue())
            self.assertFalse(result['kernel_policy_unloaded'])
            self.assertFalse(result['receipt_unlinked'])
            self.assertEqual(result['retained_until'], 'EPHEMERAL_VM_DISPOSAL')

    def test_c5_bwrap_policy_finalization_requires_root_inventory_readback(self):
        owner = load("c5_bwrap_policy_mandatory_inventory", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        with mock.patch.object(owner, '_bwrap_root'), \
             mock.patch.object(owner, 'hosted_bwrap_policy_inventory', side_effect=PermissionError('not readable')) as inventory, \
             mock.patch.object(owner, '_bwrap_regular', side_effect=AssertionError('inventory was bypassed')) as receipt, \
             mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=AssertionError('unqualified kernel change')) as parser:
            with self.assertRaises(PermissionError):
                owner.finalize_hosted_bwrap_policy()
            inventory.assert_called_once()
            receipt.assert_not_called()
            parser.assert_not_called()

    def test_c5_bwrap_policy_refusal_reports_bounded_exact_kernel_record(self):
        owner = load("c5_bwrap_policy_refusal_record", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        cases = [('opaque-foreign', '<unknown>', 'name_or_opaque'),
                 ('unpriv_bwrap', 'unpriv_bwrap', 'name_or_opaque'),
                 ('foreign-target', '/usr/bin/bwrap', 'target_attachment'),
                 ('foreign-pattern', '/usr/bin/*', 'target_attachment')]
        with mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=AssertionError('refusal dispatched policy')) as parser:
            for name, attachment, guard in cases:
                row = dict(attach=attachment, mode='enforce', sha256='a'*64)
                with self.subTest(name=name), self.assertRaises(ValueError) as refused:
                    owner.hosted_bwrap_policy_delta({name: row})
                message = str(refused.exception)
                self.assertIn('; kernel_record=', message)
                record = json.loads(message.split('; kernel_record=', 1)[1])
                self.assertEqual(record['name'], name)
                self.assertEqual(record['record'], row)
                self.assertEqual(record['guard'], guard)
                self.assertFalse(record['truncated'])
                self.assertLessEqual(len(message.encode()), 16480)
            name = 'bwrap-' + '\x01'*4090
            row = dict(attach='<unknown>', mode='enforce', sha256='a'*64)
            with self.assertRaises(ValueError) as refused:
                owner.hosted_bwrap_policy_delta({name: row})
            message = str(refused.exception)
            record = json.loads(message.split('; kernel_record=', 1)[1])
            self.assertTrue(record['truncated'])
            self.assertEqual(len(record['complete_record_sha256']), 64)
            self.assertLessEqual(len(message.encode()), 16480)
            parser.assert_not_called()

    def test_c5_selected_policy_export_binds_kernel_bytes_and_refuses_escape(self):
        owner = load("c5_policy_export", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(owner, '_bwrap_selected_export', None)
        self.assertTrue(callable(receive), 'selected kernel policy export receiving is absent')
        with tempfile.TemporaryDirectory(prefix='apparmor-export-') as temporary:
            root = Path(temporary) / 'policy'
            entry = root / 'profiles' / '1password.1'
            rawdir = root / 'raw_data' / '1'
            entry.mkdir(parents=True)
            rawdir.mkdir(parents=True)
            raw = b'bounded kernel-exported policy bytes\x00'
            for name, value in [('raw_data', raw), ('sha256', hashlib.sha256(raw).hexdigest().encode() + b'\n'), ('abi', b'v9\n')]:
                (rawdir / name).write_bytes(value)
            for name, target in [('raw_data', 'raw_data'), ('raw_sha256', 'sha256'), ('raw_abi', 'abi')]:
                (entry / name).symlink_to('../../raw_data/1/' + target)
            with mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=AssertionError('policy effect')), \
                 mock.patch.object(Path, 'resolve', side_effect=AssertionError('kernel policy root is a magic link')):
                result = receive(entry, root)
                self.assertEqual(result['bytes'], len(raw))
                self.assertEqual(result['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(__import__('base64').b64decode(result['base64']), raw)
                (rawdir / 'sha256').write_text('0' * 64 + '\n')
                with self.assertRaisesRegex(ValueError, 'hash'):
                    receive(entry, root)
                (entry / 'raw_data').unlink()
                (entry / 'raw_data').symlink_to(Path(temporary) / 'foreign')
                (Path(temporary) / 'foreign').write_bytes(raw)
                with self.assertRaisesRegex(ValueError, 'export path'):
                    receive(entry, root)

    def test_c5_selected_policy_export_refuses_oversized_or_mixed_exports(self):
        owner = load("c5_policy_export_bounds", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        receive = getattr(owner, '_bwrap_selected_export', None)
        self.assertTrue(callable(receive), 'selected kernel policy export receiving is absent')
        with tempfile.TemporaryDirectory(prefix='apparmor-export-bound-') as temporary:
            root = Path(temporary)
            entry = root / 'profiles' / '1password.1'
            rawdir = root / 'raw_data' / '1'
            other = root / 'raw_data' / '2'
            entry.mkdir(parents=True)
            rawdir.mkdir(parents=True)
            other.mkdir()
            for directory in (rawdir, other):
                (directory / 'raw_data').write_bytes(b'x' * (4 * 1024**2 + 1))
                (directory / 'sha256').write_text('0' * 64 + '\n')
                (directory / 'abi').write_text('v9\n')
            for name, target in [('raw_data', 'raw_data'), ('raw_sha256', 'sha256'), ('raw_abi', 'abi')]:
                (entry / name).symlink_to('../../raw_data/1/' + target)
            with self.assertRaisesRegex(ValueError, 'bound'):
                receive(entry, root)
            (entry / 'raw_abi').unlink()
            (entry / 'raw_abi').symlink_to('../../raw_data/2/abi')
            with self.assertRaisesRegex(ValueError, 'export path'):
                receive(entry, root)

    def test_c5_differential_attachment_retries_the_same_character(self):
        """Clearing flags or consuming a byte at a differential default is unsafe."""
        owner = load('c5_diff_attachment', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        for first, expected in [(ord('/'), False), (ord('a'), True)]:
            raw = attachment_dfa_bytes(attachment_dfa_tables(first))
            for target in ('/usr/bin/bwrap', '/bin/bwrap'):
                with self.subTest(first=first, target=target):
                    self.assertIs(owner._bwrap_dfa_nonmatch(raw, target), expected)
        # An ordinary default consumes the byte even in a flagged DFA.
        tables = attachment_dfa_tables()
        tables[2][1] &= 0x00ffffff
        for target in ('/usr/bin/bwrap', '/bin/bwrap'):
            self.assertTrue(owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), target))

    def test_c5_differential_attachment_preserves_equivalence_classes(self):
        """Retry must use the same mapped byte, not remap it or use raw ASCII."""
        owner = load('c5_diff_equivalence', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        tables = attachment_dfa_tables(1)
        tables[5] = [0] * 256
        tables[5][ord('/')] = 1
        raw = attachment_dfa_bytes(tables)
        self.assertFalse(owner._bwrap_dfa_nonmatch(raw, '/usr/bin/bwrap'))
        self.assertFalse(owner._bwrap_dfa_nonmatch(raw, '/bin/bwrap'))
        self.assertTrue(owner._bwrap_dfa_nonmatch(raw, 'another-program'))

    def test_c5_differential_attachment_covers_direct_attachment_defaults(self):
        """Attachment leftmatch may consume a byte before differential fallback."""
        owner = load('c5_diff_leftmatch', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        tables = {1: [0, 0, 0, 1], 7: [0] * 4,
                  2: [0, 0x80000100, 512, 768], 4: [0, 2, 0, 0],
                  3: [0] * 1024, 8: [0] * 1024}
        for character in (ord('u'), ord('b')):
            tables[3][512 + character] = 2
            tables[8][512 + character] = 3
        tables[3][768:1024] = [3] * 256
        tables[8][768:1024] = [3] * 256
        # Retrying '/' reaches zero; consuming it at 1->2 instead allows
        # the next 'u' or 'b' to reach the accepting self-loop at state 3.
        for target in ('/usr/bin/bwrap', '/bin/bwrap'):
            with self.subTest(target=target):
                self.assertFalse(owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), target))

    def test_c5_differential_attachment_covers_a_midpath_matcher_switch(self):
        """Checking only two complete deterministic traversals is insufficient."""
        owner = load('c5_diff_switch', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        tables = attachment_dfa_tables(ord('a'))
        for character in (ord('u'), ord('b')):
            tables[3][768 + character] = 3
            tables[8][768 + character] = 4
        # All-retry rejects '/' and all-direct rejects the third byte.
        # A direct first default followed by retry reaches accepting state 4.
        for target in ('/usr/bin/bwrap', '/bin/bwrap'):
            with self.subTest(target=target):
                self.assertFalse(owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), target))

    def test_c5_differential_attachment_refuses_unknown_flags_and_cycles(self):
        """New encoding support must retain closed flags and terminate on corrupt defaults."""
        owner = load('c5_diff_refusal', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        for flags in (0, 2, 3, 65535):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(attachment_dfa_tables(), flags), '/bin/bwrap')
        for bit in (0x01000000, 0x20000000, 0x40000000):
            tables = attachment_dfa_tables()
            tables[2][1] |= bit
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), '/bin/bwrap')
        for defaults in ([0, 1, 3, 0, 0], [0, 2, 1, 0, 0]):
            tables = attachment_dfa_tables()
            tables[4] = defaults
            with self.subTest(defaults=defaults), self.assertRaises(ValueError):
                owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), '/bin/bwrap')

    def test_c5_differential_attachment_refuses_invalid_state_references(self):
        """Malformed default/next/check indices cannot establish a nonmatch proof."""
        owner = load('c5_diff_state_bounds', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        for ident, index in ((4, 1), (8, 0), (3, 0)):
            tables = attachment_dfa_tables()
            tables[ident][index] = 5
            with self.subTest(table=ident), self.assertRaises(ValueError):
                owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), '/bin/bwrap')
        tables = attachment_dfa_tables()
        tables[2][1] = 0x80ffffff
        with self.assertRaises(ValueError):
            owner._bwrap_dfa_nonmatch(attachment_dfa_bytes(tables), '/bin/bwrap')

    def test_c5_compiled_opaque_network_array_counts_typed_triples(self):
        """Legacy network arrays count allow/audit/quiet records, not scalars."""
        owner = load('c5_network_array', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        def named(name):
            return b'\x04' + (len(name) + 1).to_bytes(2, 'little') + name + b'\0'
        def policy(count, values, name=b'net_allowed_af', nested=False, end=b'\x0c'):
            array = named(name) + b'\x0b' + count.to_bytes(2, 'little') + values + end
            if nested:
                array = named(b'nested') + b'\x07' + array + b'\x08'
            profile = (named(b'profile') + b'\x07\x05\x03\x00ci\x00' +
                       named(b'flags') + b'\x07\x08' + array + b'\x08')
            return named(b'version') + b'\x02\x05\x00\x00\x00' + profile, profile
        scalar = b'\x01\x00\x00'
        for count in (0, 1, 46):
            raw, profile = policy(count, scalar * (3 * count))
            with self.subTest(valid_count=count):
                result = owner._bwrap_v5_profiles(raw)
                self.assertEqual(set(result), {'ci'})
                self.assertEqual(result['ci']['sha256'], hashlib.sha256(b'\x05\x00\x00\x00' + profile).hexdigest())
                self.assertIsNone(result['ci']['xmatch'])
        ordinary, _ = policy(1, scalar, name=b'ordinary')
        self.assertEqual(set(owner._bwrap_v5_profiles(ordinary)), {'ci'})
        adverse = [policy(1, scalar * 2), policy(1, scalar * 4), policy(46, scalar * 46),
                   policy(1, scalar * 2 + b'\x02\x00\x00\x00\x00'),
                   policy(1, scalar * 2 + named(b'named') + scalar),
                   policy(1, scalar * 3, name=b'ordinary'),
                   policy(1, scalar * 3, nested=True),
                   policy(1, scalar * 3, end=b'\x0a'), policy(4097, b'')]
        for index, (raw, _) in enumerate(adverse):
            with self.subTest(adverse=index), self.assertRaises(ValueError):
                owner._bwrap_v5_profiles(raw)

        def permission_table_records_are_closed_typed_and_context_bound():
            owner = load('c5_permission_records', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
            def named(name):
                return b'\x04' + (len(name)+1).to_bytes(2, 'little') + name + b'\0'
            def u32(value):
                return b'\x02' + value.to_bytes(4, 'little')
            def policy(count=1, records=None, version=1, parent=b'policydb', extra=b''):
                if records is None:
                    records = (u32(0) + u32(1)*13) * count
                table = named(b'perms') + b'\x07' + named(b'version') + u32(version)
                table += b'\x0b' + count.to_bytes(2, 'little') + records + b'\x0c' + extra + b'\x08'
                body = named(b'profile') + b'\x07\x05\x03\x00ci\x00'
                body += named(b'flags') + b'\x07\x08' + named(parent) + b'\x07' + table + b'\x08\x08'
                return named(b'version') + u32(5) + body, body
            for count in (1, 2, 23):
                raw, body = policy(count)
                result = owner._bwrap_v5_profiles(raw)
                self.assertEqual(result['ci']['sha256'], hashlib.sha256((5).to_bytes(4, 'little') + body).hexdigest())
                self.assertEqual(result['ci']['abi'], 5)
                self.assertIsNone(result['ci']['xmatch'])
            invalid = [policy(version=2)[0], policy(parent=b'unrelated')[0], policy(extra=u32(0))[0],
                       policy(records=u32(1)*14)[0], policy(records=u32(0)+u32(1)*12)[0],
                       policy(records=u32(0)+u32(1)*14)[0],
                       policy(records=u32(0)+u32(1)*12+b'\x01\0\0')[0],
                       policy(records=u32(0)+u32(1)*12+named(b'foreign')+u32(1))[0]]
            valid, _ = policy()
            invalid += [valid[:12]+(7).to_bytes(4, 'little')+valid[16:],
                        valid[:16]+named(b'namespace')+b'\x05\x02\0x\0'+valid[16:], valid[:-1]]
            for raw in invalid:
                with self.subTest(raw_sha=hashlib.sha256(raw).hexdigest()), self.assertRaises(ValueError):
                    owner._bwrap_v5_profiles(raw)
        def no_load_userspace_transport_keeps_original_budget_and_kernel_route():
            owner = load('c5_userspace_transport', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
            fixed = ['/usr/sbin/apparmor_parser', '--config-file=/dev/null', '--skip-cache',
                     '--skip-read-cache', '--jobs=0', '--skip-kernel-load', '--stdout']
            for version in (b'4.0.1', b'5.0.2'):
                query = Namespace(returncode=0, stdout=b'AppArmor parser version '+version+b'\n', stderr=b'')
                result = Namespace(returncode=0, stdout=b'SYNTHETIC_WIRE_ONLY', stderr=b'')
                with mock.patch.object(owner.subprocess, 'run', side_effect=[query, result]) as run:
                    self.assertEqual(owner._bwrap_compile_userspace(b'SYNTHETIC_POLICY'), result.stdout)
                self.assertEqual(run.call_args_list[0].args[0], ['/usr/sbin/apparmor_parser', '--version'])
                expected = fixed + (['--zstd-compress-level=0'] if version.startswith(b'5') else [])
                self.assertEqual(run.call_args_list[1].args[0], expected)
                self.assertLessEqual(run.call_args_list[1].kwargs['timeout'], 20)
                self.assertEqual(run.call_args_list[1].kwargs['input'], b'SYNTHETIC_POLICY')
            bad = Namespace(returncode=0, stdout=b'unknown compiler\n', stderr=b'')
            with mock.patch.object(owner.subprocess, 'run', return_value=bad) as run, self.assertRaises(ValueError):
                owner._bwrap_compile_userspace(b'SYNTHETIC_POLICY')
            self.assertEqual(run.call_count, 1)
            query = Namespace(returncode=0, stdout=b'AppArmor parser version 5.0.2\n', stderr=b'')
            overflow = Namespace(returncode=0, stdout=b'x'*65536, stderr=b'')
            with mock.patch.object(owner.subprocess, 'run', side_effect=[query, overflow]), self.assertRaises(ValueError):
                owner._bwrap_compile_userspace(b'SYNTHETIC_POLICY')
            with mock.patch.object(owner.subprocess, 'run', return_value=query) as run:
                with mock.patch.object(owner.time, 'monotonic', side_effect=[0, 0, 21]), self.assertRaises(ValueError):
                    owner._bwrap_compile_userspace(b'SYNTHETIC_POLICY')
            self.assertEqual(run.call_count, 1)

        permission_table_records_are_closed_typed_and_context_bound()
        no_load_userspace_transport_keeps_original_budget_and_kernel_route()




    @unittest.skipUnless(sys.platform == 'linux' and Path('/usr/sbin/apparmor_parser').is_file(), 'AppArmor no-load compiler')
    def test_c5_compiled_opaque_attachment_is_bound_and_conservative(self):
        owner = load('c5_opaque_semantics', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        receive = getattr(owner, '_bwrap_v5_profiles', None)
        prove = getattr(owner, '_bwrap_prove_nonmatch', None)
        self.assertTrue(callable(receive) and callable(prove), 'bound compiled attachment receiving is absent')
        def compile_policy(attachment):
            source = ('abi <abi/4.0>,\nprofile ci-selected ' + attachment +
                      ' flags=(unconfined) { userns, }\n').encode()
            return owner._bwrap_compile_userspace(source)
        raw = compile_policy('/opt/selected/program')
        profiles = receive(raw)
        self.assertEqual(set(profiles), {'ci-selected'})
        row = dict(attach='<unknown>', mode='unconfined', sha256=profiles['ci-selected']['sha256'])
        proof = prove(raw, 'ci-selected', row)
        self.assertEqual(proof['targets'], ['/usr/bin/bwrap', '/bin/bwrap'])
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_delta({'ci-selected': row})
        owner.hosted_bwrap_policy_delta({'ci-selected': row}, opaque_proofs={'ci-selected': proof})
        for changed in (dict(proof, name='foreign'), dict(proof, profile_sha256='0' * 64),
                        dict(proof, targets=['/usr/bin/bwrap']), dict(proof, result=True)):
            with self.assertRaises(ValueError):
                owner.hosted_bwrap_policy_delta({'ci-selected': row}, opaque_proofs={'ci-selected': changed})
        with self.assertRaises(ValueError):
            prove(raw, 'foreign-name', row)
        with self.assertRaises(ValueError):
            prove(raw, 'ci-selected', dict(row, sha256='0' * 64))
        for changed in (raw[:-1], raw + b'\x00', b'x' * 65537):
            with self.assertRaises(ValueError):
                receive(changed)
        for attachment in ('/usr/bin/bwrap', '/bin/bwrap', '/usr/bin/*', '/**'):
            with self.subTest(attachment=attachment):
                competing = compile_policy(attachment)
                bound = receive(competing)['ci-selected']
                with self.assertRaisesRegex(ValueError, 'attachment'):
                    prove(competing, 'ci-selected', dict(row, sha256=bound['sha256']))

    @unittest.skipUnless(sys.platform == 'linux' and Path('/usr/sbin/apparmor_parser').is_file(), 'AppArmor no-load compiler')
    def test_c5_approved_compilation_binds_both_exact_profiles_without_loading(self):
        owner = load('c5_approved_compiled', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        receive = getattr(owner, '_bwrap_v5_profiles', None)
        self.assertTrue(callable(receive), 'compiled profile binding is absent')
        compiled = owner._bwrap_compile_userspace(owner.HOSTED_BWRAP_POLICY)
        profiles = receive(compiled)
        self.assertEqual(set(profiles), set(owner.HOSTED_BWRAP_NAMES))
        self.assertTrue(profiles[owner.HOSTED_BWRAP_NAMES[0]]['xmatch'])
        self.assertIsNone(profiles[owner.HOSTED_BWRAP_NAMES[1]]['xmatch'])
        self.assertEqual(len({row['sha256'] for row in profiles.values()}), 2)
        expected = {name: row['sha256'] for name, row in profiles.items()}
        loaded = {name: dict(attach='<unknown>' if row['xmatch'] else name,
                            mode='enforce', sha256=row['sha256']) for name, row in profiles.items()}
        owner.hosted_bwrap_policy_delta({}, loaded, expected_owned=expected)
        wrong = {name: dict(row) for name, row in loaded.items()}
        wrong[owner.HOSTED_BWRAP_NAMES[0]]['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_delta({}, wrong, expected_owned=expected)
        context = dict(global_state={'restricted': '1'}, files={})
        record = dict(schema='implementaudit.hosted-bwrap-policy.v2', state='ACTIVE',
            profile_sha256=owner.HOSTED_BWRAP_POLICY_SHA256, context=context,
            loaded=loaded, compiled_profiles=expected)
        owner.hosted_bwrap_policy_observation(record, context, loaded)
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_observation(dict(record, compiled_profiles=dict(expected,
                **{owner.HOSTED_BWRAP_NAMES[0]: '0' * 64})), context, loaded)
        legacy = dict(record, schema='implementaudit.hosted-bwrap-policy.v1')
        del legacy['compiled_profiles']
        with self.assertRaises(ValueError):
            owner.hosted_bwrap_policy_observation(legacy, context, loaded)

    @unittest.skipUnless(sys.platform == 'linux' and Path('/usr/sbin/apparmor_parser').is_file(), 'AppArmor no-load compiler')
    def test_c5_provision_consumes_fresh_proofs_and_retains_pending_on_wrong_loaded_hash(self):
        """Actual installer/receipt flow with constructed kernel observations; no policy load."""
        owner = load('c5_provision_compiled_flow', ROOT / 'scripts/qualify-work-graph-c5-setup.py')
        expected = owner._bwrap_expected_compilation()
        compiled = owner._bwrap_compile_userspace(b'abi <abi/4.0>,\nprofile ci-foreign /opt/other flags=(unconfined) { userns, }\n')
        foreign = dict(attach='<unknown>', mode='unconfined', sha256=owner._bwrap_v5_profiles(compiled)['ci-foreign']['sha256'])
        before = {'ci-foreign': foreign}
        proof = {'ci-foreign': owner._bwrap_prove_nonmatch(compiled, 'ci-foreign', foreign)}
        context = dict(global_state={'restricted': '1'}, files={})
        actual_open = os.open
        for corrupt in (False, True):
            with self.subTest(corrupt=corrupt), tempfile.TemporaryDirectory(prefix='ci-policy-receipt-') as temporary:
                receipt = Path(temporary) / owner.HOSTED_BWRAP_RECEIPT
                after = dict(before, **{name: dict(attach='<unknown>' if i == 0 else name,
                    mode='enforce', sha256=expected[name]) for i, name in enumerate(owner.HOSTED_BWRAP_NAMES)})
                if corrupt:
                    after[owner.HOSTED_BWRAP_NAMES[0]]['sha256'] = '0' * 64
                def open_private(path, *args, **kwargs):
                    return actual_open(temporary if os.fspath(path) == '/run' else path, *args, **kwargs)
                def simulated_add(mode):
                    self.assertEqual(mode, '--add')
                    pending = json.loads(receipt.read_bytes())
                    self.assertEqual(pending['state'], 'PENDING')
                    self.assertEqual(pending['compiled_profiles'], expected)
                    return dict(exit_code=0, stdout='', stderr='')
                with mock.patch.object(owner, '_bwrap_root'), \
                     mock.patch.object(owner, 'hosted_bwrap_policy_context', return_value=context), \
                     mock.patch.object(owner, 'hosted_bwrap_policy_inventory', side_effect=[before, before, after]), \
                     mock.patch.object(owner, '_bwrap_resolve_opaque', return_value=proof) as resolve, \
                     mock.patch.object(owner, '_bwrap_expected_compilation', return_value=expected), \
                     mock.patch.object(owner, 'hosted_bwrap_policy_parser', side_effect=simulated_add) as parser, \
                     mock.patch.object(owner.os, 'open', side_effect=open_private), contextlib.redirect_stdout(io.StringIO()):
                    if corrupt:
                        with self.assertRaisesRegex(ValueError, 'approved compilation'):
                            owner.provision_hosted_bwrap_policy()
                    else:
                        self.assertEqual(owner.provision_hosted_bwrap_policy(), 0)
                    self.assertEqual(parser.call_count, 1)
                    self.assertEqual(resolve.call_args_list, [mock.call(before), mock.call(after)])
                observed = json.loads(receipt.read_bytes())
                self.assertEqual(observed['state'], 'PENDING' if corrupt else 'ACTIVE')
                self.assertEqual(observed['schema'], 'implementaudit.hosted-bwrap-policy.v2')

    def test_native_binding_lookup_refuses_ambiguous_json(self):
        owner = load("native_binding_json", PEER / "host-session-binding.py")
        with tempfile.TemporaryDirectory(prefix="native-binding-json-") as temporary:
            root = Path(temporary)
            store, repo = root / "store", root / "repo"
            run, common = repo / "runs" / "fixture", repo / ".git"
            run.mkdir(parents=True)
            common.mkdir()
            key = dict(store=str(store), host_id="codex", host_session_id="fixture-session")

            def invoke(function, **arguments):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    function(Namespace(**arguments))
                return json.loads(output.getvalue())

            invoke(owner.command_init, store=str(store), owner_id="fixture-owner")
            bound = invoke(owner.command_bind, **key, owner_id="fixture-owner",
                           controller_id="fixture-controller", claim_id="1" * 32,
                           explicit_run_root=str(run), repository_identity=str(repo),
                           git_common_directory_identity=str(common), worktree_identity=str(repo),
                           activation_event_id="fixture-event", activation_receipt="fixture-receipt",
                           continuity_generation="G0002", continuity_receipt="fixture-continuity")
            self.assertFalse(bound["host_activation_proven"])
            cases = (
                (owner.owner_path(store), '"trusted": true', '"trusted": false, "trusted": true'),
                (owner.session_index_path(store, key["host_session_id"]),
                 '"host_session_id": "fixture-session"',
                 '"host_session_id": "foreign", "host_session_id": "fixture-session"'),
                (owner.state_path(store, key["host_id"], key["host_session_id"]),
                 '"controller_id": "fixture-controller"',
                 '"controller_id": "foreign", "controller_id": "fixture-controller"'),
            )
            for target, needle, ambiguous in cases:
                with self.subTest(target=target.name):
                    original = target.read_bytes()
                    self.assertEqual(original.count(needle.encode()), 1)
                    target.write_bytes(original.replace(needle.encode(), ambiguous.encode()))
                    output = io.StringIO()
                    try:
                        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as refusal:
                            owner.command_lookup(Namespace(**key))
                        self.assertEqual(refusal.exception.code, 2)
                        result = json.loads(output.getvalue())
                        self.assertEqual(result["status"], "UNAVAILABLE")
                        self.assertIn("duplicate JSON member", result["error"])
                    finally:
                        target.write_bytes(original)
                    self.assertEqual(invoke(owner.command_lookup, **key), bound)

    def test_nonprotected_fixed_policy_does_not_require_owned_stdio_capture(self):
        owner = load("nonprotected_policy_owner", PEER / "compaction-source-owner-codex-app.py")
        observation = load("nonprotected_policy_observation", PEER / "compaction-result-observation.py")
        helpers = load("nonprotected_policy_helpers", PEER / "bounded_source_owner.py")
        names = ("compaction-source-owner-codex-app.py", "codex-recovery-native-reader.py")
        pins = {str(Path("implementaudit/scripts") / name): hashlib.sha256((PEER / name).read_bytes()).hexdigest()
                for name in names}
        fixture_pin = {"path": str(PEER / names[0]), "bytes": (PEER / names[0]).stat().st_size,
                       "sha256": pins[str(Path("implementaudit/scripts") / names[0])]}
        # Only policy construction is under test. No private selection, native
        # process, canonical episode or accepting pending store is admitted.
        selected = dict(profile_id=owner.NONPROTECTED_PROFILE,
                        episode_owner={"module_pin": fixture_pin},
                        native_version="codex-cli 0.164.0-alpha.11.1", cli_version="0.163.0-alpha.10.2",
                        desktop_version="unadmitted-fixture", native_executable=fixture_pin,
                        desktop_executable=fixture_pin, desktop_asar=fixture_pin, config_file=fixture_pin)
        self.assertIsNone(owner.selected_source_pin_v1())
        with mock.patch.object(owner, "_np_runtime", return_value=(selected, None, None, helpers, None)) as runtime, \
                mock.patch.object(owner, "NONPROTECTED_SELECTION_PIN", fixture_pin):
            policy = owner.nonprotected_fixed_policy(observation, pins)
            runtime.assert_called_once_with(observation, pins)
            self.assertEqual(policy["descriptor"]["exact_host_tuple"]["source_header_cli_version"],
                             "0.163.0-alpha.10.2")
            self.assertEqual(policy["descriptor"]["exact_host_tuple"]["child_source_header_cli_version"],
                             "0.164.0-alpha.11.1")
            self.assertEqual(policy["descriptor"]["profile_id"], owner.NONPROTECTED_PROFILE)
            self.assertNotIn("producer_dependencies", policy["descriptor"]["provider_selection"])
            self.assertEqual(policy["policy_digest"], observation.digest(observation.canonical(
                {key: value for key, value in policy.items() if key != "policy_digest"})))
            with mock.patch.object(owner, "capture", {"schema": "implementaudit.owned-stdio-live-acquisition.v1"}, create=True):
                self.assertEqual(owner.nonprotected_fixed_policy(observation, pins), policy)
            changed = dict(pins)
            changed[str(Path("implementaudit/scripts") / names[0])] = "0" * 64
            with self.assertRaisesRegex(ValueError, "NONPROTECTED_PIN_CHANGED"):
                owner.nonprotected_fixed_policy(observation, changed)
        self.assertIsNone(owner.selected_source_pin_v1())

    def test_documented_peer_materialization_supplies_exact_episode_owner_sibling(self):
        with tempfile.TemporaryDirectory(prefix="nonprotected-source-overlay-") as temporary:
            root = Path(temporary)
            scripts = root / "skills/implementaudit/scripts"
            shutil.copytree(CORE, scripts, ignore=shutil.ignore_patterns("__pycache__"))
            for group in ("native-runtime", "route-graph"):
                manifest = json.loads((ROOT / "source-peers" / group / "SOURCE_MANIFEST.json").read_bytes())
                for entry in manifest["files"]:
                    raw = (ROOT / entry["path"]).read_bytes()
                    self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (entry["bytes"], entry["sha256"]))
                    target = root / entry["materialized_path"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                    target.chmod(int(entry["mode"], 8) & 0o777)
            owner = load("materialized_nonprotected_owner", scripts / "compaction-source-owner-codex-app.py")
            route = scripts / "route-transaction.py"
            raw = route.read_bytes()
            pin = dict(path=str(route), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            module = owner._np_module(pin, "route-transaction.py")
            self.assertEqual(Path(module.__file__).parent, owner.HERE)
            self.assertTrue(callable(module.read_current_episode_binding_v1))
            self.assertIsNone(owner.selected_source_pin_v1())
            foreign = dict(pin, path=str(ROOT / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"))
            with self.assertRaisesRegex(ValueError, "NONPROTECTED_MODULE_OWNER_PATH"):
                owner._np_module(foreign, "route-transaction.py")
            changed = b"raise AssertionError('UNSELECTED_ROUTE_EXECUTED')\n"
            route.write_bytes(changed + b"#" * (len(raw) - len(changed)))
            with self.assertRaisesRegex(ValueError, "NONPROTECTED_PIN_CHANGED"):
                owner._np_module(pin, "route-transaction.py")
            route.unlink()
            with self.assertRaises(FileNotFoundError):
                owner._np_module(pin, "route-transaction.py")

    @unittest.skipUnless(os.name == "posix", "fixed C5 no-follow source acquisition")
    def test_original_c5_profile_cannot_admit_the_current_composite(self):
        owner = load("strict_original_c5", ROOT / "scripts/load-work-graph-c5-executor.py")
        with tempfile.TemporaryDirectory(prefix="c5-profile-refusal-") as temp:
            output = Path(temp) / "unallocated"
            with mock.patch.object(owner._Engine, "load") as execute:
                with self.assertRaisesRegex(ValueError, "Unsupported fixed C5 execution member: scripts/qualify-work-graph-prefix.py"):
                    owner.create_genuine_c5_session(ROOT, output, expected_source={})
            execute.assert_not_called()
            self.assertFalse(output.exists())

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open"), "fixed C5 Linux pidfd constructor")
    def test_current_c5_entry_binds_current_inputs_before_execution(self):
        """Break caught: implicit historical fallback or stale compiler/provider binding."""
        # Materialize retained Git objects before fencing producer dispatch.
        frozen_source = self.c5_selected_source_fixture("R5_CURRENT_V4")
        current_source = self.c5_selected_source_fixture("R5_CURRENT_BUILDER_V10")
        successor_source = self.c5_selected_source_fixture("R5_CURRENT_COMPILER_V12")
        with self.current_c5_source_copy() as (legacy_root, _), \
                tempfile.TemporaryDirectory(prefix="c5-current-inputs-") as temporary, \
                mock.patch("subprocess.Popen", side_effect=AssertionError("input selection dispatched a producer")):
            legacy = load("historical_current_c5", legacy_root / "scripts/load-work-graph-c5-executor.py")
            create = getattr(legacy, "create_current_composite_c5_session_v1", None)
            self.assertTrue(callable(create), "explicit current C5 entry is absent")
            output = Path(temporary) / "evidence"
            # Schema-valid comparison data only; this constructor test never runs
            # source identity acquisition or treats this pair as a real commit.
            session = create(legacy_root, output, expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
            try:
                selected = type(session).__init__.__globals__
                base, provider = selected["B"], selected["D"]
                self.assertEqual(selected["PROFILE"], "FIXED_GENUINE_C5_PRODUCER_EFFECT_CURRENT_COMPOSITE_20261027_V1")
                self.assertEqual(base.PROFILE, "CURRENT_COMPOSITE_SYSTEM_PYTHON312_DATA_ONLY_20261027_V1")
                self.assertEqual(provider.PROFILE, "CURRENT_COMPOSITE_FIXED_PACKAGE_VENV_PYTHON312_DATA_ONLY_20261027_V1")
                self.assertEqual(str(provider.VENV), "/opt/implementaudit-c5-current-python312-v1")
                self.assertEqual(provider.SITE, "/opt/implementaudit-c5-current-python312-v1/lib/python3.12/site-packages")
                self.assertEqual(provider._ENVIRONMENT["PATH"], "/opt/implementaudit-c5-current-python312-v1/bin:/usr/bin:/bin")
                self.assertEqual(provider._ALIASES[:3], tuple(
                    "/opt/implementaudit-c5-current-python312-v1/bin/" + name for name in ("python", "python3", "python3.12")))
                compiler_sha = hashlib.sha256((legacy_root / "skills/implementaudit/scripts/compile-work-graph.py").read_bytes()).hexdigest()
                self.assertEqual(compiler_sha, "25f2c24645cc65ed4b9bfbd70bb2d0ce26eb6accc51de0af0df06b3bdff5b627")
                self.assertNotEqual(compiler_sha, hashlib.sha256((ROOT / "skills/implementaudit/scripts/compile-work-graph.py").read_bytes()).hexdigest())
                self.assertEqual(hashlib.sha256(selected["Q"].LOADED_COMPILER).hexdigest(), compiler_sha)
                self.assertEqual(selected["G"].COMPILER_SHA, compiler_sha)
                state = {"files": {name: {"sha256": hashlib.sha256((legacy_root / name).read_bytes()).hexdigest()}
                                   for name in set(base.SPEC["programs"]) | set(base.SPEC["payload_sources"])}}
                # CURRENT retains its historical producer selection. Its
                # constructor wiring is valid, but today's producer bytes must
                # not silently replace that selection.
                program = "scripts/repro-event-capture.py"
                self.assertNotEqual(state["files"][program]["sha256"], base.SPEC["programs"][program])
                with self.assertRaisesRegex(ValueError,
                        r"^C5 original producer source differs: scripts/repro-event-capture\.py$"):
                    base._producer_contract(state)
                self.assertEqual(len([name for name in state["files"] if name.startswith("skills/implementaudit/")]), 66)
                self.assertTrue(output.is_dir())
                self.assertEqual(list(output.iterdir()), [])
                self.assertFalse(session.attempted)
            finally:
                session.close()
            # Each R5 tuple keeps its own producer inputs in disposable source.
            # V4 receives the actual changed builder beside its retained wrapper,
            # so the intended builder refusal is independent of wrapper drift.
            # These are source controls only, not native image qualification.
            # V4 keeps its exact historical base. It still loads, but it must
            # refuse the actual builder instead of silently adopting it.
            builder = "scripts/package-contract.py"
            frozen_output = Path(temporary) / "frozen-v4-evidence"
            frozen_owner = load("frozen_c5_selected_r5_v4", frozen_source / "scripts/load-work-graph-c5-executor.py")
            frozen = frozen_owner.create_r5_hosted_ubuntu24_inner_capture_c5_session_v4(
                frozen_source, frozen_output, expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
            try:
                base = type(frozen).__init__.__globals__["B"]
                self.assertEqual(base.SPEC["programs"][builder],
                                 "ed7a1b3cc5d02660b6fef32a40a99d51e41ee3cf302a56548de8a4aca0c03960")
                state = {"files": {name: {"sha256": hashlib.sha256((frozen_source / name).read_bytes()).hexdigest()}
                                   for name in set(base.SPEC["programs"]) | set(base.SPEC["payload_sources"])}}
                self.assertNotEqual(state["files"][builder]["sha256"], base.SPEC["programs"][builder])
                with self.assertRaisesRegex(ValueError,
                        r"^C5 original producer source differs: scripts/package-contract\.py$"):
                    base._producer_contract(state)
                self.assertEqual(list(frozen_output.iterdir()), [])
                self.assertFalse(frozen.attempted)
            finally:
                frozen.close()
            current_output = Path(temporary) / "correspondence-evidence"
            current_owner = load("current_c5_selected_r5_builder", current_source / "scripts/load-work-graph-c5-executor.py")
            current = current_owner._Engine(current_owner.R5_HOSTED_PROFILE,
                source_revision=current_owner.R5_BUDGET5_BUILDER_SOURCE_REVISION).load().GenuineC5Session(
                current_source, current_output, expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
            try:
                base = type(current).__init__.__globals__["B"]
                state = {"files": {name: {"sha256": hashlib.sha256((current_source / name).read_bytes()).hexdigest()}
                                   for name in set(base.SPEC["programs"]) | set(base.SPEC["payload_sources"])}}
                self.assertEqual(state["files"][builder]["sha256"], base.SPEC["programs"][builder])
                contract = base._producer_contract(state)
                self.assertEqual(contract["expected_archive_members"], {"canonical_plugin": 75, "standalone_compatibility": 72})
                self.assertEqual(len(contract["selected_programs"]), 6)
                self.assertEqual(len(contract["roles"]), 19)
                self.assertEqual(list(current_output.iterdir()), [])
                self.assertFalse(current.attempted)
            finally:
                current.close()
            # Both predecessors keep their own compilers through retained members.
            compiler = current_owner.COMPILER
            actual_compiler = hashlib.sha256((ROOT / compiler).read_bytes()).hexdigest()
            self.assertEqual(hashlib.sha256((current_source / compiler).read_bytes()).hexdigest(),
                             current_owner.R5_BUDGET5_BUILDER_PINS[compiler])
            self.assertNotEqual(current_owner.R5_BUDGET5_BUILDER_PINS[compiler], actual_compiler)
            successor_output = Path(temporary) / "successor-evidence"
            successor_owner = load("current_c5_selected_r5_compiler", successor_source / "scripts/load-work-graph-c5-executor.py")
            retained_compiler = successor_owner.R5_NATIVE_OWNER_PROFILE_COMPILER_SHA256
            self.assertEqual(dict(successor_owner.R5_NATIVE_OWNER_PROFILE_PINS),
                             dict(successor_owner.R5_BUDGET5_BUILDER_PINS, **{compiler: retained_compiler}))
            self.assertEqual(hashlib.sha256((successor_source / compiler).read_bytes()).hexdigest(), retained_compiler)
            successor = successor_owner._Engine(successor_owner.R5_HOSTED_PROFILE,
                source_revision=successor_owner.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION).load().GenuineC5Session(
                successor_source, successor_output, expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
            try:
                base = type(successor).__init__.__globals__["B"]
                state = {"files": {name: {"sha256": hashlib.sha256((successor_source / name).read_bytes()).hexdigest()}
                                   for name in set(base.SPEC["programs"]) | set(base.SPEC["payload_sources"])}}
                self.assertEqual(state["files"][builder]["sha256"], base.SPEC["programs"][builder])
                contract = base._producer_contract(state)
                self.assertEqual(contract["expected_archive_members"], {"canonical_plugin": 75, "standalone_compatibility": 72})
                self.assertEqual(len(contract["selected_programs"]), 6)
                self.assertEqual(len(contract["roles"]), 19)
                self.assertEqual(list(successor_output.iterdir()), [])
                self.assertFalse(successor.attempted)
            finally:
                successor.close()

    @contextlib.contextmanager
    def current_c5_source_copy(self):
        """Real bounded source inputs for refusals; no fabricated Git identity."""
        owner = load("current_c5_copy_owner", ROOT / "scripts/load-work-graph-c5-executor.py")
        self.assertTrue(callable(getattr(owner, "create_current_composite_c5_session_v1", None)),
                        "explicit current C5 entry is absent")
        fixture = load("legacy_current_c5_source_fixture", ROOT / "tests/c5-selected-source-fixture.py")
        pre_f = fixture.pre_f_members(ROOT)
        selection = json.loads((ROOT / "fixtures/work-graph-c5-inputs/execution-current-composite-python312.json").read_bytes())
        members = {owner.LOADER, *owner.CURRENT_PINS, *selection["programs"], *selection["payload_sources"]}
        with tempfile.TemporaryDirectory(prefix="c5-current-source-") as temporary:
            root = Path(temporary) / "source"
            root.mkdir()
            for name in sorted(members):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                selected = ROOT / name
                if name in (owner.LOADER, owner.EXECUTOR):
                    selected = ROOT / "test-support/work-graph-c5-profile-history/pro-dg16-public-cost-20261101" / name
                elif name in (owner.BASE, owner.PROVIDER, owner.GATE):
                    selected = ROOT / "test-support/work-graph-c5-profile-history/pre-r4-fresh-canary-20261104" / name
                elif name == "scripts/package-contract.py":
                    selected = ROOT / "fixtures/work-graph-c5-inputs/r4-package-contract-before-build-cache.py"
                elif name == "scripts/build-release-asset.sh":
                    raw, mode = fixture.read_retained_member(ROOT, name, selection["programs"][name], pre_f)
                    target.write_bytes(raw)
                    target.chmod(mode)
                    continue
                elif name == owner.QUALIFIER:
                    selected = ROOT / "test-support/work-graph-c5-profile-history/pre-current105-qualifier-20261104" / name
                elif name == owner.COMPILER:
                    selected = ROOT / "test-support/work-graph-c5-profile-history/pre-composed-compiler-20261104" / name
                elif name == owner.COMPLETION:
                    raw, mode = fixture.read_retained_member(ROOT, name, owner.CURRENT_PINS[name], pre_f)
                    target.write_bytes(raw)
                    target.chmod(mode)
                    continue
                elif name == owner.PREFIX:
                    archived = "test-support/r5-verifier-scan-history/v12-source/" + name
                    raw, mode = read_omitted_history(ROOT, archived, owner.CURRENT_PINS[name])
                    target.write_bytes(raw)
                    target.chmod(mode)
                    continue
                shutil.copyfile(selected, target)
            yield root, Path(temporary) / "evidence"

    @contextlib.contextmanager
    def correspondence_c5_source_copy(self):
        """Current producer inputs under the separately explicit current R5 tuple."""
        root = self.c5_selected_source_fixture("R5_CURRENT_BUILDER_V10")
        yield root, root.parent / "evidence"


    @unittest.skipUnless(os.name == "posix", "held C5 source loading")
    def test_hosted_current_reader_loads_actual_source_without_dispatch(self):
        """A stale loader pin must fail even if CI receiving continues on error."""
        owner = load("hosted_current_source_reader", ROOT / "scripts/qualify-work-graph-c5-setup.py")
        live_loader = load("hosted_scan_source_loader", ROOT / "scripts/load-work-graph-c5-executor.py")
        fixture = load("retained_c5_selector_fixture", ROOT / "tests/c5-selected-source-fixture.py")
        archive = fixture.pre_f_members(ROOT)
        historical = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="c5-retained-profiles-")))
        revisions = (
            live_loader.R5_HOST02_RUNTIME_SOURCE_REVISION, live_loader.R5_CANONICAL02_RUNTIME_SOURCE_REVISION,
            live_loader.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION, live_loader.R5_SCAN_REPAIRED_SOURCE_REVISION,
            live_loader.R5_N07_SOURCE_REVISION, live_loader.R5_CURRENT_PHASE_SOURCE_REVISION,
            live_loader.R5_SHARED_SUCCESSOR_SOURCE_REVISION, live_loader.R5_FINAL_SUCCESSOR_SOURCE_REVISION,
            live_loader.R5_T14_SUCCESSOR_SOURCE_REVISION, live_loader.R5_SEALED_QUALIFIER_SOURCE_REVISION,
            live_loader.R5_STAGE_B_COMPILER_SOURCE_REVISION,
        )
        members = set(archive) | {live_loader.R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_MEMBER}
        for revision in revisions:
            members.update(live_loader._selection(live_loader.R5_HOSTED_PROFILE, revision)[0])
        for attr in fixture.HISTORIES:
            members.update(name for name, _ in getattr(live_loader, attr).values())
        for name in sorted(members):
            data, mode = archive[name] if name in archive else fixture.read_member(ROOT, name, include_omitted=True)
            predecessor = ROOT / "test-support/v041-predecessor" / name
            if name not in archive and predecessor.is_file():
                # Retained loaders predate runtime 0.4.1; they select the exact predecessor bytes.
                data = predecessor.read_bytes()
            target = historical / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(mode)
        loader = load("retained_scan_source_loader", historical / live_loader.LOADER)
        with mock.patch("subprocess.Popen", side_effect=AssertionError("source loading dispatched a producer")):
            selected = owner.hosted_current_owner(ROOT)
            self.assertTrue(callable(selected.GenuineC5Session))
            self.assertEqual(set(selected.SOURCES),
                             {live_loader.LOADER, *live_loader.R5_DG18_STRUCTURE96_PINS})
            self.assertEqual(selected.SPEC["selection_origins"],
                             dict(live_loader.R5_DG18_BUDGET11_ORIGINS))
            for name in (loader.COMPILER, loader.COMPLETION, loader.PREFIX, loader.QUALIFIER, loader.R5_SCAN_REGISTRY, loader.R5_SCAN_FINITE_LEAF,
                         live_loader.R5_DG18_BUDGET11_BASE_SELECTION, loader.R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                         live_loader.R5_DG18_BUDGET11_EXECUTION_SELECTION):
                self.assertEqual(selected.SOURCES[name][0], (ROOT / name).read_bytes())
            retained_host02 = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_HOST02_RUNTIME_SOURCE_REVISION).load()
            for name in (loader.R5_HOST02_RUNTIME_BASE_SELECTION,
                         loader.R5_HOST02_RUNTIME_PROVIDER_SELECTION,
                         loader.R5_HOST02_RUNTIME_EXECUTION_SELECTION):
                self.assertEqual(retained_host02.SOURCES[name][0], (ROOT / name).read_bytes())
            retained_canonical02 = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_CANONICAL02_RUNTIME_SOURCE_REVISION).load()
            for name in (loader.R5_CANONICAL02_RUNTIME_BASE_SELECTION,
                         loader.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,
                         loader.R5_CANONICAL02_RUNTIME_EXECUTION_SELECTION):
                self.assertEqual(retained_canonical02.SOURCES[name][0], (ROOT / name).read_bytes())
            builder = "scripts/package-contract.py"
            self.assertEqual(selected.B.SPEC["programs"][builder], hashlib.sha256((ROOT / builder).read_bytes()).hexdigest())
            historical_v56 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_BUDGET8_SOURCE_REVISION).load()
            budget8_programs = {**selected.B.SPEC["programs"],
                                builder: "b21ca35ff020d2b458a49fa529744116d8aa7251705cad52417571bf7723e684"}
            self.assertNotEqual(budget8_programs[builder], selected.B.SPEC["programs"][builder])
            self.assertEqual(historical_v56.SPEC["selection_origins"],
                             dict(live_loader.R5_DG18_BUDGET8_ORIGINS))
            self.assertEqual(historical_v56.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v56.Q.LOADED_COMPILER).hexdigest(),
                             "20b11b468aa0de7a1b1034c70063993ea4eb02f5f5ccc4538a3571c4d2173c0c")
            self.assertNotEqual(historical_v56.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v57 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_DISCOVERY_SOURCE_REVISION).load()
            self.assertEqual(historical_v57.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v57.Q.LOADED_COMPILER).hexdigest(),
                             "26154ad4f6d795fe7d39308706b99c211bcd0b4f100b97c272022c7be456f857")
            self.assertNotEqual(historical_v57.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v58 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_PROJECTION_SOURCE_REVISION).load()
            self.assertEqual(historical_v58.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v58.Q.LOADED_COMPILER).hexdigest(),
                             "e2913d6500b37fde7875097b9443eefb2cb840d80f49aef334a366e04f5c6dfc")
            self.assertNotEqual(historical_v58.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v59 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_EXCLUSIVE_SOURCE_REVISION).load()
            self.assertEqual(historical_v59.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v59.Q.LOADED_COMPILER).hexdigest(),
                             "a29e0c789da24c0d44a766c239c9e524f965773c45b09abb830d0bc317f2ff25")
            self.assertNotEqual(historical_v59.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v60 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION).load()
            self.assertEqual(historical_v60.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v60.Q.LOADED_COMPILER).hexdigest(),
                             "79fae033ce8ba96be13bb7f88c06c44c63292897641d9ccde36d88dac0b41231")
            self.assertNotEqual(historical_v60.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v61 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_CAPTURE_SOURCE_REVISION).load()
            self.assertEqual(historical_v61.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v61.Q.LOADED_COMPILER).hexdigest(),
                             "951dca58d900f8139056df16813868ca2e00147d85d8c72f8d306228ff985d25")
            self.assertNotEqual(historical_v61.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v62 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_STREAM_SOURCE_REVISION).load()
            self.assertEqual(historical_v62.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v62.Q.LOADED_COMPILER).hexdigest(),
                             "d86b0d38500aab80b05d794500122d17ed6e15ad22a0cb3062497be19aee5a72")
            self.assertNotEqual(historical_v62.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v63 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_DECLARATION_SOURCE_REVISION).load()
            self.assertEqual(historical_v63.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v63.Q.LOADED_COMPILER).hexdigest(),
                             "5c3933ec796875e60661981a7c813b16f43f9c247925d062734a1d2daa04c039")
            self.assertNotEqual(historical_v63.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v64 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_COMMENT_SOURCE_REVISION).load()
            self.assertEqual(historical_v64.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v64.Q.LOADED_COMPILER).hexdigest(),
                             "cc0970452e0b0151e593526ff96e53b254bbd0406eefd770e6184929f62c16b1")
            self.assertNotEqual(historical_v64.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v65 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_EXTENT_SOURCE_REVISION).load()
            self.assertEqual(historical_v65.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v65.Q.LOADED_COMPILER).hexdigest(),
                             "4cf18098fe8a06152114d9d7fb4b5db8f71eaa75833660777bc7884b61acfd44")
            self.assertNotEqual(historical_v65.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v66 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_INVOCATION_SOURCE_REVISION).load()
            self.assertEqual(historical_v66.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v66.Q.LOADED_COMPILER).hexdigest(),
                             "e704f8e405ce9ee468cb3e2367ead2fc0f462676b0b55ce8f4617587860a89ef")
            self.assertNotEqual(historical_v66.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v67 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_WRITERS_SOURCE_REVISION).load()
            self.assertEqual(historical_v67.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v67.Q.LOADED_COMPILER).hexdigest(),
                             "9ffc3ab649174397aec05fa069d6108175af257eb1303f8f65c557ca9b169518")
            self.assertNotEqual(historical_v67.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v74 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_SCALAR_SOURCE_REVISION).load()
            self.assertEqual(historical_v74.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v74.Q.LOADED_COMPILER).hexdigest(),
                             "96c2ff41861a50173def3942eaeb9d0201f9e19ac521bc56a47e57007773ec26")
            self.assertNotEqual(historical_v74.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v75 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_BATTERY_SOURCE_REVISION).load()
            self.assertEqual(historical_v75.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v75.Q.LOADED_COMPILER).hexdigest(),
                             "01f8b6bb1fdf2b46674208d2c41a51df419aa4b2499ebf01211deb6bf97de815")
            self.assertNotEqual(historical_v75.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v78 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_CUSTODY_SOURCE_REVISION).load()
            self.assertEqual(historical_v78.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v78.Q.LOADED_COMPILER).hexdigest(),
                             "480dbd7347d69f0557e79d2d338b09c4a4cb71ab5898075ec33424925ebdcf2e")
            self.assertNotEqual(historical_v78.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v79 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_DISCOVERY79_SOURCE_REVISION).load()
            self.assertEqual(historical_v79.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v79.Q.LOADED_COMPILER).hexdigest(),
                             "bc44768baa84a70f26290453cfc804eac4c5ad219060eb328ead457b9124d5bf")
            self.assertNotEqual(historical_v79.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v80 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_SNAPSHOT80_SOURCE_REVISION).load()
            self.assertEqual(historical_v80.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v80.Q.LOADED_COMPILER).hexdigest(),
                             "1b063297e298094fcea26971462aa903234e0b3661eada535563d11e57380e49")
            self.assertNotEqual(historical_v80.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v81 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_MEMBER81_SOURCE_REVISION).load()
            self.assertEqual(historical_v81.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v81.Q.LOADED_COMPILER).hexdigest(),
                             "3d78f9f2310c87ab53a28661849324e640e7aac0b416bfbaee8194af92563c14")
            self.assertNotEqual(historical_v81.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v82 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_LIVE82_SOURCE_REVISION).load()
            self.assertEqual(historical_v82.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v82.Q.LOADED_COMPILER).hexdigest(),
                             "d10aa6b3c9b0adcba61a37e933f9dbb0f282b15ada2defdcd2b4eaae947a706e")
            self.assertNotEqual(historical_v82.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v83 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_SCOPE83_SOURCE_REVISION).load()
            self.assertEqual(historical_v83.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v83.Q.LOADED_COMPILER).hexdigest(),
                             "6df6238326b26e8d3ce8481fcb8465bba9024fdbe45708babeba01a00357b082")
            self.assertNotEqual(historical_v83.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v84 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_RECORD84_SOURCE_REVISION).load()
            self.assertEqual(historical_v84.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v84.Q.LOADED_COMPILER).hexdigest(),
                             "77360b31a89c0065434761ea514df8c66ce84c87f701c828bf17bbfc3c096979")
            self.assertNotEqual(historical_v84.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v85 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_LAYOUT85_SOURCE_REVISION).load()
            self.assertEqual(historical_v85.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v85.Q.LOADED_COMPILER).hexdigest(),
                             "66e1c04f00392075f3ebcf88fe36ed7be3d627226460cee4b62efb0c2ea572bb")
            self.assertNotEqual(historical_v85.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v86 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_LINE86_SOURCE_REVISION).load()
            self.assertEqual(historical_v86.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v86.Q.LOADED_COMPILER).hexdigest(),
                             "ae5c00edc1baba90cfc423ccfa30649395d472eab89d92df1a2937e29759d022")
            self.assertNotEqual(historical_v86.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v87 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_BIND87_SOURCE_REVISION).load()
            self.assertEqual(historical_v87.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v87.Q.LOADED_COMPILER).hexdigest(),
                             "47c2065cd1145911a837a4d7841a9ffd64bfd8b9dd722111d4bf9bce9bb8b83c")
            self.assertNotEqual(historical_v87.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v88 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_OWNER88_SOURCE_REVISION).load()
            self.assertEqual(historical_v88.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v88.Q.LOADED_COMPILER).hexdigest(),
                             "40e7e779f4bbdf2085d6c53fb2542fe65170e45374f12acb680d9e77f3a00d1c")
            self.assertNotEqual(historical_v88.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v89 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_PROOF89_SOURCE_REVISION).load()
            self.assertEqual(historical_v89.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v89.Q.LOADED_COMPILER).hexdigest(),
                             "1578f91f7871fcc6d7e02ea0002d1e5c5dcc2edaee29f856da6cf5b36d463960")
            self.assertNotEqual(historical_v89.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v90 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_CHAIN90_SOURCE_REVISION).load()
            self.assertEqual(historical_v90.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v90.Q.LOADED_COMPILER).hexdigest(),
                             "5d1616b1c7cc92a0d4ec7d5e8f3c879ba18137c0b132c6e2740991b1c598312d")
            self.assertNotEqual(historical_v90.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v91 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_DOMAIN91_SOURCE_REVISION).load()
            self.assertEqual(historical_v91.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v91.Q.LOADED_COMPILER).hexdigest(),
                             "caf8c86721a00b93247ce14e7f064eb1876ee3575e3a71264e04a7e3b0e64a67")
            self.assertNotEqual(historical_v91.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v92 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_INPUT92_SOURCE_REVISION).load()
            self.assertEqual(historical_v92.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v92.Q.LOADED_COMPILER).hexdigest(),
                             "7397a41be28ab9929290a0aa76cbea0bd5ef9c448233d228fd1f4c48dc248aa8")
            self.assertNotEqual(historical_v92.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v93 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_NARROW93_SOURCE_REVISION).load()
            self.assertEqual(historical_v93.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v93.Q.LOADED_COMPILER).hexdigest(),
                             "01504daf58da78d84731787798903c0676beb3750ce71d6b854fa4cf8e40982d")
            self.assertNotEqual(historical_v93.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v94 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_GRAMMAR94_SOURCE_REVISION).load()
            self.assertEqual(historical_v94.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v94.Q.LOADED_COMPILER).hexdigest(),
                             "1fb9c2e0b1c203912c69a1c5f4f4104b264c3bd7707d946f9313feb3da31c456")
            self.assertNotEqual(historical_v94.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v95 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_RECEIVING95_SOURCE_REVISION).load()
            self.assertEqual(historical_v95.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v95.Q.LOADED_COMPILER).hexdigest(),
                             "2488d12c294f44065b976e8b367ce9ad0255ea9a1bd3a501d2b6772d0b67a901")
            self.assertNotEqual(historical_v95.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v73 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_APOSTROPHE_SOURCE_REVISION).load()
            self.assertEqual(historical_v73.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v73.Q.LOADED_COMPILER).hexdigest(),
                             "534a00c54708d2a6d130eb4ac181f19a5b844c800dd9eb0da3f8b82785cd41cd")
            self.assertNotEqual(historical_v73.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v72 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_ALIAS_SOURCE_REVISION).load()
            self.assertEqual(historical_v72.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v72.Q.LOADED_COMPILER).hexdigest(),
                             "f4a10bde994bdb997521d75b2acbc09ac64f8b3c4233f13899e0a78e177a9809")
            self.assertNotEqual(historical_v72.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v71 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_WRAPPER_SOURCE_REVISION).load()
            self.assertEqual(historical_v71.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v71.Q.LOADED_COMPILER).hexdigest(),
                             "f604fd4ece54d3a170113d7273cf08abf28c3269c9a3b7c60f8422ce8f21a61d")
            self.assertNotEqual(historical_v71.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v70 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_READING_SOURCE_REVISION).load()
            self.assertEqual(historical_v70.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v70.Q.LOADED_COMPILER).hexdigest(),
                             "175df22a7c1a321990c6d14c2304f95dc313de6881dab0252bc2fc760b2cb0a8")
            self.assertNotEqual(historical_v70.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v69 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_DOMAIN_SOURCE_REVISION).load()
            self.assertEqual(historical_v69.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v69.Q.LOADED_COMPILER).hexdigest(),
                             "9947a15c59b906f16e6b764b99f82450cce0e6b500fc73c051911201b6f79e02")
            self.assertNotEqual(historical_v69.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v68 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG18_OWNERSHIP_SOURCE_REVISION).load()
            self.assertEqual(historical_v68.B.SPEC["programs"], budget8_programs)
            self.assertEqual(hashlib.sha256(historical_v68.Q.LOADED_COMPILER).hexdigest(),
                             "9e7f59a77b1449534c3ed98bc032017bd8464357d253e321310b52872a4ed294")
            self.assertNotEqual(historical_v68.Q.LOADED_COMPILER, selected.Q.LOADED_COMPILER)
            historical_v55 = live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                source_revision=live_loader.R5_DG21_COMPOSED_SOURCE_REVISION).load()
            self.assertEqual(historical_v55.B.SPEC["programs"][builder],
                             "687b6ae588708b90b074abca94c9cd7717e80aff86214261787fe792f1c8f5d4")
            self.assertNotEqual(historical_v55.B.SPEC["programs"][builder], selected.B.SPEC["programs"][builder])
            self.assertNotEqual(historical_v55.B.SPEC["programs"][builder], budget8_programs[builder])
            self.assertEqual(historical_v95.SPEC["selection_origins"],
                             dict(live_loader.R5_DG18_BUDGET8_ORIGINS))
            self.assertEqual(selected.B.SPEC["programs"],
                             {**historical_v95.B.SPEC["programs"], builder: hashlib.sha256((ROOT / builder).read_bytes()).hexdigest()})
            self.assertNotIn(live_loader.R5_DG18_BUDGET8_BASE_SELECTION, selected.SOURCES)
            self.assertNotIn(live_loader.R5_DG18_BUDGET8_EXECUTION_SELECTION, selected.SOURCES)
            self.assertEqual({k:v for k,v in historical_v55.B.SPEC["programs"].items() if k != builder},
                             {k:v for k,v in selected.B.SPEC["programs"].items() if k != builder})
            # Exchange just one observed member, leaving the selected pins
            # and physical observation of every other dependency untouched.
            capture = live_loader._read
            for member, predecessor_member in (
                    (live_loader.R5_DG18_BUDGET8_BASE_SELECTION, live_loader.R5_DG21_COMPOSED_BASE_SELECTION),
                    (live_loader.R5_DG18_BUDGET8_EXECUTION_SELECTION, live_loader.R5_DG21_COMPOSED_EXECUTION_SELECTION)):
                def mixed(name, profile, source_revision):
                    data, identity, ancestors = capture(name, profile, source_revision)
                    if name == member:
                        data = historical_v55.SOURCES[predecessor_member][0]
                    return data, identity, ancestors
                with self.subTest(member=member), mock.patch.object(live_loader, "_read", mixed):
                    with self.assertRaises(ValueError) as refusal:
                        live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                            source_revision=live_loader.R5_DG18_BUDGET8_SOURCE_REVISION)
                    self.assertEqual(str(refusal.exception), "Unsupported fixed C5 execution member: " + member)
            for member, predecessor_member in (
                    (live_loader.R5_DG18_BUDGET11_BASE_SELECTION, live_loader.R5_DG18_BUDGET8_BASE_SELECTION),
                    (live_loader.R5_DG18_BUDGET11_EXECUTION_SELECTION, live_loader.R5_DG18_BUDGET8_EXECUTION_SELECTION)):
                def mixed(name, profile, source_revision):
                    data, identity, ancestors = capture(name, profile, source_revision)
                    if name == member:
                        data = historical_v95.SOURCES[predecessor_member][0]
                    return data, identity, ancestors
                with self.subTest(member=member), mock.patch.object(live_loader, "_read", mixed):
                    with self.assertRaises(ValueError) as refusal:
                        live_loader._Engine(live_loader.R5_HOSTED_PROFILE,
                            source_revision=live_loader.R5_DG18_STRUCTURE96_SOURCE_REVISION)
                    self.assertEqual(str(refusal.exception), "Unsupported fixed C5 execution member: " + member)
            wrapper = "scripts/build-release-asset.sh"
            self.assertEqual(selected.B.SPEC["programs"][wrapper], hashlib.sha256((ROOT / wrapper).read_bytes()).hexdigest())
            predecessor = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION).load()
            for name, (path, pin) in loader.R5_SCAN_PHYSICAL_HISTORY.items():
                raw = predecessor.SOURCES[name][0]
                self.assertEqual(raw, (historical / path).read_bytes())
                self.assertEqual(hashlib.sha256(raw).hexdigest(), pin)
                self.assertNotEqual(raw, selected.SOURCES[name][0])
            retained_scan = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_SCAN_REPAIRED_SOURCE_REVISION).load()
            path, pin = loader.R5_N07_PHYSICAL_HISTORY[loader.COMPILER]
            self.assertEqual(retained_scan.SOURCES[loader.COMPILER][0], (historical / path).read_bytes())
            self.assertEqual(hashlib.sha256(retained_scan.SOURCES[loader.COMPILER][0]).hexdigest(), pin)
            self.assertNotEqual(retained_scan.SOURCES[loader.COMPILER][0], selected.SOURCES[loader.COMPILER][0])
            retained_n07 = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_N07_SOURCE_REVISION).load()
            path, pin = loader.R5_CURRENT_PHASE_PHYSICAL_HISTORY[loader.COMPILER]
            self.assertEqual(retained_n07.SOURCES[loader.COMPILER][0], (historical / path).read_bytes())
            self.assertEqual(hashlib.sha256(retained_n07.SOURCES[loader.COMPILER][0]).hexdigest(), pin)
            self.assertNotEqual(retained_n07.SOURCES[loader.COMPILER][0], selected.SOURCES[loader.COMPILER][0])
            retained_phase = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_CURRENT_PHASE_SOURCE_REVISION).load()
            for member, (phase_path, phase_pin) in loader.R5_SHARED_SUCCESSOR_PHYSICAL_HISTORY.items():
                self.assertEqual(retained_phase.SOURCES[member][0], (historical / phase_path).read_bytes())
                self.assertEqual(hashlib.sha256(retained_phase.SOURCES[member][0]).hexdigest(), phase_pin)
                self.assertNotEqual(retained_phase.SOURCES[member][0], selected.SOURCES[member][0])
            retained_shared = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_SHARED_SUCCESSOR_SOURCE_REVISION).load()
            retained_final = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_FINAL_SUCCESSOR_SOURCE_REVISION).load()
            retained_t14 = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_T14_SUCCESSOR_SOURCE_REVISION).load()
            retained_sealed = loader._Engine(loader.R5_HOSTED_PROFILE,
                source_revision=loader.R5_SEALED_QUALIFIER_SOURCE_REVISION).load()
            for member, (sealed_path, sealed_pin) in loader.R5_STAGE_B_COMPILER_PHYSICAL_HISTORY.items():
                self.assertEqual(retained_sealed.SOURCES[member][0], (historical / sealed_path).read_bytes())
                self.assertEqual(hashlib.sha256(retained_sealed.SOURCES[member][0]).hexdigest(), sealed_pin)
                self.assertNotEqual(retained_sealed.SOURCES[member][0], selected.SOURCES[member][0])
            path, pin = loader.R5_5S_SUCCESSOR_PHYSICAL_HISTORY[loader.COMPILER]
            self.assertEqual(retained_t14.SOURCES[loader.COMPILER][0], (historical / path).read_bytes())
            self.assertEqual(hashlib.sha256(retained_t14.SOURCES[loader.COMPILER][0]).hexdigest(), pin)
            self.assertNotEqual(retained_t14.SOURCES[loader.COMPILER][0], selected.SOURCES[loader.COMPILER][0])
            path, pin = loader.R5_T14_SUCCESSOR_PHYSICAL_HISTORY[loader.COMPILER]
            self.assertEqual(retained_final.SOURCES[loader.COMPILER][0], (historical / path).read_bytes())
            self.assertEqual(hashlib.sha256(retained_final.SOURCES[loader.COMPILER][0]).hexdigest(), pin)
            self.assertNotEqual(retained_final.SOURCES[loader.COMPILER][0], selected.SOURCES[loader.COMPILER][0])
            for member, (shared_path, shared_pin) in loader.R5_FINAL_SUCCESSOR_PHYSICAL_HISTORY.items():
                self.assertEqual(retained_shared.SOURCES[member][0], (historical / shared_path).read_bytes())
                self.assertEqual(hashlib.sha256(retained_shared.SOURCES[member][0]).hexdigest(), shared_pin)
                self.assertNotEqual(retained_shared.SOURCES[member][0], selected.SOURCES[member][0])
            original_read = loader._read
            def mixed(name, profile, source_revision):
                if name == loader.PREFIX:
                    source_revision = loader.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION
                return original_read(name, profile, source_revision)
            with mock.patch.object(loader, "_read", side_effect=mixed):
                with self.assertRaisesRegex(ValueError, "Unsupported fixed C5 execution member:.*prefix"):
                    loader._Engine(loader.R5_HOSTED_PROFILE,
                        source_revision=loader.R5_STAGE_B_COMPILER_SOURCE_REVISION)

    def test_current_c5_unknown_selection_refuses(self):
        """Break caught: a caller can supply an unreviewed source policy."""
        owner = load("unknown_current_c5", ROOT / "scripts/load-work-graph-c5-executor.py")
        self.assertTrue(callable(getattr(owner, "create_current_composite_c5_session_v1", None)),
                        "explicit current C5 entry is absent")
        for value in ("unreviewed", {"pins": {}}, None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Unknown fixed C5 execution profile"):
                owner._Engine(value)

    @unittest.skipUnless(os.name == "posix", "fixed C5 source loading")
    def test_current_c5_runtime_layout_refuses_private_mount_shadowing(self):
        """Break caught: a later private mount hides selected runtime bytes/aliases."""
        owner = load("current_c5_layout", self.c5_selected_source_fixture("R4_CURRENT") / "scripts/load-work-graph-c5-executor.py")
        selected = owner._Engine(owner.CURRENT_PROFILE, source_revision=owner.R4_COMPOSED_SOURCE_REVISION).load()
        def layout(logical, resolved=None, links=None):
            resolved = resolved or logical
            # Constructed layout inputs only, never physical custody evidence.
            # Match the selected directory policy so it cannot mask the
            # independent private-mount collision predicate under test.
            modes = {"/": 0o755, **selected.SPEC["directory_mode_policy"]["exceptions"]}
            topology = {"directories": {name: ["0", "0", 0o40000 | mode, 1, 0, 0, 0, 0, 0]
                                        for name, mode in modes.items()},
                        "links": {name: {"target": target} for name, target in (links or {}).items()},
                        "selected": {logical: {"kind": "FILE", "resolved": resolved}}}
            runtime = {"files": {logical: {"resolved": resolved, "bytes": 1,
                                           "sha256": hashlib.sha256(b"x").hexdigest(), "mode": 0o644}}}
            return selected.runtime_layout(runtime, topology)
        for path in ("/opt/c5-provider/file", "/tmp-provider/file"):
            self.assertIn(path, layout(path)["files"])
        for mount in ("/work", "/c5-work", "/tmp"):
            with self.subTest(mount=mount), self.assertRaises(ValueError):
                layout(mount + "/c5-provider/file")
        with self.assertRaises(ValueError):
            layout("/usr/lib/c5-provider/file", "/tmp/c5-provider/file",
                   {"/usr/lib/c5-provider": "/tmp/c5-provider"})
        with self.assertRaises(ValueError):
            layout("/tmp/c5-provider/file", "/opt/c5-provider/file",
                   {"/tmp/c5-provider": "/opt/c5-provider"})

    @unittest.skipUnless(os.name == "posix" and Path("/opt/implementaudit-c5-current-python312-v1").is_dir(),
                         "fixed current provider data input absent; no provider-layout credit")
    def test_current_c5_actual_provider_layout_preserves_bytes_and_ancestry(self):
        """Break caught: the selected real provider is hidden or its alias/modes change."""
        owner = load("current_c5_provider_layout", self.c5_selected_source_fixture("R4_CURRENT") / "scripts/load-work-graph-c5-executor.py")
        with mock.patch("subprocess.Popen", side_effect=AssertionError("provider layout dispatched a producer")):
            selected = owner._Engine(owner.CURRENT_PROFILE, source_revision=owner.R4_COMPOSED_SOURCE_REVISION).load()
            self.assertEqual(selected.D.VENV, Path("/opt/implementaudit-c5-current-python312-v1"))
            objects = {}
            tree = selected.D._capture_tree(selected.D.VENV, objects)
            runtime = {"files": {str(selected.D.VENV / name): row for name, row in tree["files"].items()},
                       "directories": {}, "provider": {"installation": tree}}
            topology = selected.runtime_topology(runtime)
            layout = selected.runtime_layout(runtime, topology)
            self.assertEqual(len(layout["files"]), 22)
            self.assertEqual(layout["directories"]["/opt"], 0o755)
            self.assertEqual(layout["links"]["/opt/implementaudit-c5-current-python312-v1/lib64"], "lib")
            self.assertEqual(layout["files"]["/opt/implementaudit-c5-current-python312-v1/bin/python"]["sha256"],
                             "a92f0f95e883390c7256b2e441484aac06b1002dbe1d924141a77c8d82f96223")
            self.assertEqual(tree, selected.D._capture_tree(selected.D.VENV, {}))
            # Only this actual provider subset is represented; no complete
            # execution image, source stage, bootstrap or session run is made.

    @unittest.skipUnless(os.name == "posix", "fixed C5 no-follow source acquisition")
    def test_current_c5_changed_source_or_selection_refuses_before_output(self):
        """Break caught: current branch omits a code/fixture pin or admits late."""
        cases = ("scripts/qualify-work-graph-prefix.py",
                 "fixtures/work-graph-c5-inputs/execution-current-composite-python312.json",
                 "fixtures/work-graph-c5-inputs/package-current-venv-python312.json",
                 "fixtures/work-graph-c5-inputs/genuine-current-execution-profile.json")
        for member in cases:
            with self.subTest(member=member), self.current_c5_source_copy() as (root, output):
                path = root / member
                path.write_bytes(path.read_bytes() + b"\n")
                owner = load("tampered_current_c5", root / "scripts/load-work-graph-c5-executor.py")
                with mock.patch("subprocess.Popen", side_effect=AssertionError("changed input dispatched a producer")):
                    with self.assertRaisesRegex(ValueError, "Unsupported fixed C5 execution member"):
                        owner.create_current_composite_c5_session_v1(root, output,
                            expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
                self.assertFalse(output.exists())

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open"), "fixed C5 Linux pidfd constructor")
    def test_current_c5_actual_program_and_payload_drift_refuse_acquisition(self):
        """Break caught: selected producer/payload data bypasses pre-dispatch acquisition."""
        for change, message in (("program", r"^C5 original producer source differs: scripts/package-contract\.py$"),
                                ("payload", r"^C5 actual package source selector population differs$")):
            with self.subTest(change=change), self.correspondence_c5_source_copy() as (root, output):
                owner = load("drifted_current_c5", root / "scripts/load-work-graph-c5-executor.py")
                with mock.patch("subprocess.Popen", side_effect=AssertionError("drifted input dispatched a producer")):
                    self.assertEqual(dict(owner.R5_QUALIFIER_REPAIR_PINS),
                                     dict(owner.R5_HOSTED_PINS, **{owner.QUALIFIER:
                                         "cff5376a90dbffdd18e762234c59b62285d8a26d35a916243a085bcf99c48b4c"}))
                    self.assertEqual(owner.R5_HOSTED_PINS[owner.QUALIFIER],
                                     "8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b")
                    self.assertEqual(dict(owner.R5_CONTINUITY_RECEIVER_PINS),
                                     dict(owner.R5_QUALIFIER_REPAIR_PINS, **{owner.COMPILER:
                                         "0aa4572a03c7270c538b954d435569b882be59674c9d8275b002402cf9f8d78d"}))
                    self.assertEqual(owner.R5_BUDGET5_BUILDER_PINS[owner.COMPILER],
                                     hashlib.sha256((root / owner.COMPILER).read_bytes()).hexdigest())
                    self.assertEqual(dict(owner.R5_INNER_CAPTURE_PINS),
                                     dict(owner.R5_CONTINUITY_RECEIVER_PINS, **{owner.QUALIFIER:
                                         "79e3250a654abff1c5c326908875da1fea575686bdfb0c1a291c73bc525ed33b"}))
                    self.assertEqual({name: pin for name, pin in owner.R5_BUDGET5_BUILDER_PINS.items()
                                      if name not in (owner.R5_BUDGET5_BUILDER_BASE_SELECTION,
                                                      owner.R5_BUDGET5_BUILDER_EXECUTION_SELECTION)},
                                     {name: pin for name, pin in owner.R5_DG17_COMPOSED_PINS.items()
                                      if name not in (owner.R5_HOSTED_BASE_SELECTION,
                                                      owner.R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION)})
                    session = owner._Engine(owner.R5_HOSTED_PROFILE,
                        source_revision=owner.R5_BUDGET5_BUILDER_SOURCE_REVISION).load().GenuineC5Session(root, output,
                        expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
                    try:
                        base = type(session).__init__.__globals__["B"]
                        state = {"files": {name: {"sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
                                           for name in set(base.SPEC["programs"]) | set(base.SPEC["payload_sources"])}}
                        contract = base._producer_contract(state)
                        self.assertEqual(contract["expected_archive_members"], {"canonical_plugin": 75, "standalone_compatibility": 72})
                        if change == "program":
                            path = root / "scripts/package-contract.py"
                            path.write_bytes(path.read_bytes() + b"\n")
                        else:
                            (root / "skills/implementaudit/scripts/validate-audit-implement-return.py").unlink()
                        with self.assertRaisesRegex(ValueError, message):
                            session._acquire()
                        self.assertTrue(output.is_dir())
                        self.assertEqual(list(output.iterdir()), [])
                        self.assertFalse(session.attempted)
                    finally:
                        session.close()

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open")
                         and Path("/opt/implementaudit-c5-current-python312-v1").is_dir(),
                         "fixed current provider data input absent; no provider-scope credit")
    def test_current_c5_actual_provider_drift_refuses_acquisition(self):
        """Break caught: provider byte substitution reaches producer dispatch."""
        with self.current_c5_source_copy() as (root, output):
            owner = load("provider_drift_current_c5", root / "scripts/load-work-graph-c5-executor.py")
            with mock.patch("subprocess.Popen", side_effect=AssertionError("changed provider dispatched a producer")):
                session = owner.create_current_composite_c5_session_v1(root, output,
                    expected_source={"source_commit": "0" * 40, "source_tree": "1" * 40})
                try:
                    provider = type(session).__init__.__globals__["D"]
                    copied = output.parent / "provider-copy"
                    shutil.copytree(provider.VENV, copied, symlinks=True)
                    changed = copied / "lib/python3.12/site-packages/zopfli/_version.py"
                    changed.write_bytes(changed.read_bytes() + b"\n")
                    capture_tree = provider._capture_tree
                    # Redirect only the filesystem subject to a real disposable
                    # copy; all provider byte/namespace/RECORD predicates stay real.
                    with mock.patch.object(provider, "_capture_tree", side_effect=lambda _root, objects: capture_tree(copied, objects)):
                        with self.assertRaisesRegex(ValueError, "C5 provider file differs from fixed installed bytes"):
                            session._acquire()
                    self.assertTrue(output.is_dir())
                    self.assertFalse(session.attempted)
                finally:
                    session.close()

    def test_prior_windows_load_binding_profile_has_exact_physical_members(self):
        """Preserve the actual previous files; no native qualification transfer."""
        import ast
        nodes = ast.parse((ROOT / "scripts/work-graph-continuity-transport.py").read_bytes()).body
        selected = [node for node in nodes if isinstance(node, ast.Assign)
                    and len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript)
                    and isinstance(node.targets[0].value, ast.Name)
                    and node.targets[0].value.id == "SOURCE_PROFILES_V1"
                    and ast.literal_eval(node.targets[0].slice) == "composite-20261105-r5-windows-load-binding-v1-core"]
        self.assertEqual(len(selected), 1)
        profile = ast.literal_eval(selected[0].value)
        history = ROOT / "test-support/r5-h0-template-history/eb504b84-source/skills/implementaudit/scripts"
        prior_validator = ROOT / "test-support/dg17-validator-history/pre-composed-owner-20261112/skills/implementaudit/scripts/validate-run-root.sh"
        prior_shared = ROOT / "test-support/native-owner-profile-history/pre-dg18-source/skills/implementaudit/scripts"
        # Both historical profiles pin the hot projection retained at bb781f62.
        prior_hot = ROOT / "test-support/native-owner-profile-history/windows-shared-hot-projection.py.fixture"
        historical = {"validate-run-root.sh": prior_validator, "canonical_hot_projection.py": prior_hot,
                      **{name: prior_shared / name for name in ("rotate-canonical-state.py", "read-canonical-pair.py")},
                      # Retained pre-OR body; the OR core changed the live member.
                      "canonical_rotation_inputs.py": ROOT / "test-support/dg18-or-history/pre-or-source/skills/implementaudit/scripts/canonical_rotation_inputs.py"}
        overrides = {"claim-run.sh", "claim-run-rotation.py"}
        self.assertEqual({path.name for path in history.iterdir()}, overrides)
        for name, size, digest, mode in profile:
            path = historical.get(name, (history if name in overrides else CORE) / name)
            raw = historical_fixture_bytes(path, digest)
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (size, digest))
        for name in overrides:
            self.assertNotEqual((history / name).read_bytes(), (CORE / name).read_bytes())
        self.assertNotEqual(prior_validator.read_bytes(), (CORE / "validate-run-root.sh").read_bytes())
        self.assertNotEqual(historical_fixture_bytes(prior_hot), (CORE / "canonical_hot_projection.py").read_bytes())

    def test_prior_windows_capture_profile_has_exact_physical_members(self):
        """Actual copied file bytes; profile selection only, no native qualification."""
        import ast
        transport_source = ROOT / "scripts/work-graph-continuity-transport.py"
        profile_name = "composite-20261105-r5-windows-companion-capture-v1-core"
        declarations = [node for node in ast.parse(transport_source.read_bytes()).body
                        if isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Subscript)
                        and isinstance(node.targets[0].value, ast.Name)
                        and node.targets[0].value.id == "SOURCE_PROFILES_V1"
                        and ast.literal_eval(node.targets[0].slice) == profile_name]
        self.assertEqual(len(declarations), 1)
        profile = ast.literal_eval(declarations[0].value)
        history = ROOT / "test-support/r5-windows-load-binding-history/35bf982-source/skills/implementaudit/scripts"
        prior_validator = ROOT / "test-support/dg17-validator-history/pre-composed-owner-20261112/skills/implementaudit/scripts/validate-run-root.sh"
        prior_shared = ROOT / "test-support/native-owner-profile-history/pre-dg18-source/skills/implementaudit/scripts"
        # Both historical profiles pin the hot projection retained at bb781f62.
        prior_hot = ROOT / "test-support/native-owner-profile-history/windows-shared-hot-projection.py.fixture"
        historical = {"validate-run-root.sh": prior_validator, "canonical_hot_projection.py": prior_hot,
                      **{name: prior_shared / name for name in ("rotate-canonical-state.py", "read-canonical-pair.py")},
                      # Retained pre-OR body; the OR core changed the live member.
                      "canonical_rotation_inputs.py": ROOT / "test-support/dg18-or-history/pre-or-source/skills/implementaudit/scripts/canonical_rotation_inputs.py"}
        overrides = {"claim-run.sh", "claim-run-rotation.py"}
        self.assertEqual({path.name for path in history.iterdir()}, overrides)
        self.assertEqual(profile[0][1:3],
                         (32290, "dce0e6af8ce69e63283d0ed5ad1496779d5f2c1b90024c79228af5e22df75d4c"))
        self.assertEqual(profile[2][1:3],
                         (288439, "ce40c4410011e46b209df718207b58c15d18e60db1379e7b66b24f04616637f9"))
        with tempfile.TemporaryDirectory(prefix="prior-windows-capture-source-") as temporary:
            destination = Path(temporary)
            for name, size, digest, mode in profile:
                selected = historical.get(name, (history if name in overrides else CORE) / name)
                raw = historical_fixture_bytes(selected, digest)
                self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (size, digest))
                target = destination / name
                target.write_bytes(raw)
                target.chmod(mode)
                self.assertEqual(target.read_bytes(), raw)
            observed = tuple((name, len((destination / name).read_bytes()),
                              hashlib.sha256((destination / name).read_bytes()).hexdigest(), mode)
                             for name, _, _, mode in profile)
            self.assertEqual(observed, profile)
            self.assertEqual(len(observed), 8)
        for name in overrides:
            self.assertNotEqual((history / name).read_bytes(), (CORE / name).read_bytes())
        self.assertNotEqual(prior_validator.read_bytes(), (CORE / "validate-run-root.sh").read_bytes())
        self.assertNotEqual(historical_fixture_bytes(prior_hot), (CORE / "canonical_hot_projection.py").read_bytes())


    def test_commission03_binding_chain_preserves_all_prior_source_maps(self):
        historical_root = self.commission03_binding_root()
        historical_core = historical_root / "skills/implementaudit/scripts"
        transport = load("commission03_transport", historical_root / "scripts/work-graph-continuity-transport.py")
        owner = load("commission03_receiver", historical_root / "scripts/operational-evidence.py")
        route = load("commission03_route", historical_root / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py")
        digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        profile = transport.SOURCE_PROFILES_V1["composite-20261208-commission03-closure-binding-v1-core"]
        self.assertEqual(profile, tuple((name, len((historical_core / name).read_bytes()),
                         hashlib.sha256((historical_core / name).read_bytes()).hexdigest(), mode)
                         for name, _, _, mode in profile))
        self.assertEqual(len(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1), 61)
        self.assertEqual(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[-1], profile)
        self.assertEqual(digest(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[:-1]), "271b3a76b3a092f7ea9c0cd7521de04c0f7a316b4b3a89222331d7a8509504ed")
        self.assertNotIn(transport.SOURCE_PROFILES_V1["composite-20261123-dg18-a5-v1-original14"],
                         owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        transport_raw = (historical_root / "scripts/work-graph-continuity-transport.py").read_bytes()
        transport_sha = hashlib.sha256(transport_raw).hexdigest()
        retained_transport = dict(owner._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1)
        self.assertEqual(retained_transport.pop(transport_sha), len(transport_raw))
        self.assertEqual(len(retained_transport), 43)
        self.assertEqual(digest(retained_transport), "ada647488aa7da746788c1c343b37160193bfc038e5cefdf12866537c95761cd")
        windows = {name: value for name, value in vars(transport).items()
                   if name.startswith("_WINDOWS_") and name.endswith("_PAIR_V1")}
        self.assertEqual(windows.pop("_WINDOWS_COMMISSION03_CLOSURE_CORE8_PAIR_V1"),
                         (profile[0][2], profile[1][2]))
        self.assertEqual(len(windows), 25)
        self.assertEqual(digest(windows), "6caa571f07c2768cbb363454d07f37d8f02144c3e470b89a68895bc3138218cc")
        pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
        self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[-1], pair)
        self.assertEqual(len(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1), 35)
        self.assertEqual(digest(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[:-1]), "1b8659ca83cf2c7edcebb459e22feeb9b315bd129b0b585c447b2b713b0f85b4")
        receiver_raw = (historical_root / "scripts/operational-evidence.py").read_bytes()
        receiver_sha = hashlib.sha256(receiver_raw).hexdigest()
        route_raw = (historical_root / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py").read_bytes()
        route_sha = hashlib.sha256(route_raw).hexdigest()
        for name, expected_owners, expected_routes in (
            ("skills/implementaudit/scripts/compile-work-graph.py",
             "834e1cf0f161d1035e308bbb08c92756d5fa048ba6b956b05f7228b530d59cf8", "7abf0a309b6ce6633aeaec176ee7fab72a9c310186ee65f2d0fd0e147ce8c682"),
            ("source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py",
             "834e1cf0f161d1035e308bbb08c92756d5fa048ba6b956b05f7228b530d59cf8", "b8a31c56bf76600b14e7113da51661783b3132c3ae47faa19ca89c7736f5ca90"),
        ):
            with self.subTest(compiler=name):
                compiler = load("commission03_compiler_" + name.replace("/", "_"), historical_root / name)
                self.assertLessEqual(len((historical_root / name).read_bytes()), 262144)
                self.assertEqual((compiler._NATIVE_STATIC_OWNER_BYTES, compiler._NATIVE_STATIC_OWNER_SHA256),
                                 (len(receiver_raw), receiver_sha))
                self.assertEqual((compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES, compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256),
                                 (len(transport_raw), transport_sha))
                owners = dict(compiler._NATIVE_STATIC_OWNER_PROFILES_V1)
                self.assertEqual(owners.pop(receiver_sha), len(receiver_raw))
                self.assertEqual(len(owners), 4)
                self.assertEqual(digest(owners), expected_owners)
                routes = dict(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1)
                self.assertEqual(routes.pop(route_sha), len(route_raw))
                self.assertEqual(len(routes), 39)
                self.assertEqual(digest(routes), expected_routes)


    @retained_complementary_subject
    def test_complementary_current_tuple_closes_actual_sources_and_preserves_the_union(self):
        transport_path = ROOT / "scripts/work-graph-continuity-transport.py"
        receiver_path = ROOT / "scripts/operational-evidence.py"
        route_path = ROOT / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
        transport = load("complementary_transport", transport_path)
        owner = load("complementary_receiver", receiver_path)
        route = load("complementary_route", route_path)
        digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        profile = transport.SOURCE_PROFILES_V1[COMPLEMENTARY_PROFILE]
        self.assertEqual(len(profile), 8)
        observed = tuple((name, len((CORE / name).read_bytes()), hashlib.sha256((CORE / name).read_bytes()).hexdigest(),
                          (CORE / name).stat().st_mode & 0o777) for name, _, _, _ in profile)
        self.assertEqual(profile, observed)
        self.assertEqual(self.selected_core_continuity_profile(transport), COMPLEMENTARY_PROFILE)
        retained = dict(transport.SOURCE_PROFILES_V1)
        self.assertEqual(retained.pop(COMPLEMENTARY_PROFILE), profile)
        self.assertEqual((len(retained), digest(retained)), (69, '44cb73597201bfb0ebede1dbc6ae87a5c1a61b8c147b9f085267d43374e89975'))
        self.assertEqual(transport._WINDOWS_DG18_COMPLEMENTARY_ADOPTED_PAIR_V1, (profile[0][2], profile[1][2]))
        self.assertTrue(transport._windows_core_profile_v1(profile))
        self.assert_windows_pair_selects_held_contract(COMPLEMENTARY_PROFILE)
        windows = {name: value for name, value in vars(transport).items()
                   if name.startswith("_WINDOWS_") and name.endswith("_PAIR_V1")}
        self.assertEqual(windows.pop("_WINDOWS_DG18_COMPLEMENTARY_ADOPTED_PAIR_V1"), (profile[0][2], profile[1][2]))
        self.assertEqual((len(windows), digest(windows)), (33, '7c45fd2aa837cc68867767f778410a64c2562dd4e2f091d046ca72fe7be0d586'))
        self.assertEqual(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[-1], profile)
        historical_profiles = owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[:-1]
        self.assertEqual((len(historical_profiles), digest(historical_profiles)), (68, '3d1316cc1752dafbb12723efdfca044ef29bf7d570b85d2f7bfa96da0e1979eb'))
        self.assertNotIn(transport.SOURCE_PROFILES_V1["composite-20261123-dg18-a5-v1-original14"],
                         owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        transport_raw = transport_path.read_bytes()
        transport_sha = hashlib.sha256(transport_raw).hexdigest()
        transports = dict(owner._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1)
        self.assertEqual(transports.pop(transport_sha), len(transport_raw))
        self.assertEqual((len(transports), digest(transports)), (51, 'c86ea8f72f9bd713c2da4fd736eafe7e6b28d7300ddf9f3b21109a137f87ae83'))
        pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
        self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[-1], pair)
        historical_pairs = route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[:-1]
        self.assertEqual((len(historical_pairs), digest(historical_pairs)), (42, '2bf77c766525667af5b3f027b8d2a4c5ea44c69b9f84fe3468e0bb52aae3f580'))
        receiver_raw = receiver_path.read_bytes()
        receiver_sha = hashlib.sha256(receiver_raw).hexdigest()
        route_raw = route_path.read_bytes()
        route_sha = hashlib.sha256(route_raw).hexdigest()
        for name, expected_owners, expected_routes in (
            ("skills/implementaudit/scripts/compile-work-graph.py", (12, 'f10ece15133c3e9f7c97eb660582dabb092da3822746ca26a0f60082dbcd8358'), (47, 'a62e777a0f5e43afa6398c6c0a8776eb5232ce2fcd1f9e595fe4a666238325a9')),
            ("source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py", (12, 'f10ece15133c3e9f7c97eb660582dabb092da3822746ca26a0f60082dbcd8358'), (47, '7f0cb992a19e59e153f222d86db2699d0fc4791d5bbaa6136e31e611e042d188')),
        ):
            with self.subTest(compiler=name):
                compiler = load("complementary_compiler_" + name.replace("/", "_"), ROOT / name)
                self.assertLessEqual(len((ROOT / name).read_bytes()), 524288)
                self.assertEqual((compiler._NATIVE_STATIC_OWNER_BYTES, compiler._NATIVE_STATIC_OWNER_SHA256),
                                 (len(receiver_raw), receiver_sha))
                self.assertEqual((compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES, compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256),
                                 (len(transport_raw), transport_sha))
                owners = dict(compiler._NATIVE_STATIC_OWNER_PROFILES_V1)
                self.assertEqual(owners.pop(receiver_sha), len(receiver_raw))
                self.assertEqual((len(owners), digest(owners)), expected_owners)
                routes = dict(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1)
                self.assertEqual(routes.pop(route_sha), len(route_raw))
                self.assertEqual((len(routes), digest(routes)), expected_routes)


    @retained_native_compatibility_subject
    def test_native_compatibility_tuple_closes_actual_sources_and_preserves_all_predecessors(self):
        transport_path = ROOT / "scripts/work-graph-continuity-transport.py"
        receiver_path = ROOT / "scripts/operational-evidence.py"
        route_path = ROOT / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
        transport = load("complementary_transport", transport_path)
        owner = load("complementary_receiver", receiver_path)
        route = load("complementary_route", route_path)
        digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        profile = transport.SOURCE_PROFILES_V1[NATIVE_COMPATIBILITY_PROFILE]
        self.assertEqual(len(profile), 8)
        observed = tuple((name, len((CORE / name).read_bytes()), hashlib.sha256((CORE / name).read_bytes()).hexdigest(),
                          (CORE / name).stat().st_mode & 0o777) for name, _, _, _ in profile)
        self.assertEqual(profile, observed)
        self.assertEqual(self.selected_core_continuity_profile(transport), NATIVE_COMPATIBILITY_PROFILE)
        retained = dict(transport.SOURCE_PROFILES_V1)
        self.assertEqual(retained.pop(NATIVE_COMPATIBILITY_PROFILE), profile)
        self.assertEqual((len(retained), digest(retained)), (70, '23f2233521a68e92edd6ee28ab19465b4e0f5ccd74652e682601a8be7f23b32e'))
        self.assertEqual(transport._WINDOWS_DG18_NATIVE_COMPATIBILITY_PAIR_V1, (profile[0][2], profile[1][2]))
        self.assertTrue(transport._windows_core_profile_v1(profile))
        self.assert_windows_pair_selects_held_contract(NATIVE_COMPATIBILITY_PROFILE)
        windows = {name: value for name, value in vars(transport).items()
                   if name.startswith("_WINDOWS_") and name.endswith("_PAIR_V1")}
        self.assertEqual(windows.pop("_WINDOWS_DG18_NATIVE_COMPATIBILITY_PAIR_V1"), (profile[0][2], profile[1][2]))
        self.assertEqual((len(windows), digest(windows)), (34, '8fe019bb4ddede2f2ac41c4d96fd51d9f86ec4f72abe9802c77966a9999794b9'))
        self.assertEqual(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[-1], profile)
        historical_profiles = owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[:-1]
        self.assertEqual((len(historical_profiles), digest(historical_profiles)), (69, '2616e395e5dfafedf385959f3e8d7d50abe0b96963af70b082e0535b80c722c8'))
        self.assertNotIn(transport.SOURCE_PROFILES_V1["composite-20261123-dg18-a5-v1-original14"],
                         owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        transport_raw = transport_path.read_bytes()
        transport_sha = hashlib.sha256(transport_raw).hexdigest()
        transports = dict(owner._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1)
        self.assertEqual(transports.pop(transport_sha), len(transport_raw))
        self.assertEqual((len(transports), digest(transports)), (52, '2a39f8e929db6437df2adad7f62079f9570a2b23cda93b838f8b5e3863226a7c'))
        pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
        self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[-1], pair)
        historical_pairs = route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[:-1]
        self.assertEqual((len(historical_pairs), digest(historical_pairs)), (43, 'b80b6f18ecb1ce165948eb5a105cd2935a475c367da55c037d8a245483057677'))
        receiver_raw = receiver_path.read_bytes()
        receiver_sha = hashlib.sha256(receiver_raw).hexdigest()
        route_raw = route_path.read_bytes()
        route_sha = hashlib.sha256(route_raw).hexdigest()
        for name, expected_owners, expected_routes in (
            ("skills/implementaudit/scripts/compile-work-graph.py", (13, 'aca6303650fc024a3f59dbb0882f9afbecc333f794dc872266a9380d45a517a4'), (48, 'c204c70ea416f0269c0d6c9525a4d8f0d8a1c58fd56a1b71fbb5df99c960b88b')),
            ("source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py", (13, 'aca6303650fc024a3f59dbb0882f9afbecc333f794dc872266a9380d45a517a4'), (48, '3fdd3549014282e82338a76eb61a8af15c0a44c4a02fef855af4fbf505763a03')),
        ):
            with self.subTest(compiler=name):
                compiler = load("complementary_compiler_" + name.replace("/", "_"), ROOT / name)
                self.assertLessEqual(len((ROOT / name).read_bytes()), 524288)
                self.assertEqual((compiler._NATIVE_STATIC_OWNER_BYTES, compiler._NATIVE_STATIC_OWNER_SHA256),
                                 (len(receiver_raw), receiver_sha))
                self.assertEqual((compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES, compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256),
                                 (len(transport_raw), transport_sha))
                owners = dict(compiler._NATIVE_STATIC_OWNER_PROFILES_V1)
                self.assertEqual(owners.pop(receiver_sha), len(receiver_raw))
                self.assertEqual((len(owners), digest(owners)), expected_owners)
                routes = dict(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1)
                self.assertEqual(routes.pop(route_sha), len(route_raw))
                self.assertEqual((len(routes), digest(routes)), expected_routes)


    @retained_managed_named_subject
    def test_managed_named_tuple_closes_actual_sources_and_preserves_all_predecessors(self):
        transport_path = ROOT / "scripts/work-graph-continuity-transport.py"
        receiver_path = ROOT / "scripts/operational-evidence.py"
        route_path = ROOT / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
        transport = load("complementary_transport", transport_path)
        owner = load("complementary_receiver", receiver_path)
        route = load("complementary_route", route_path)
        digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        profile = transport.SOURCE_PROFILES_V1[MANAGED_NAMED_PROFILE]
        self.assertEqual(len(profile), 8)
        observed = tuple((name, len((CORE / name).read_bytes()), hashlib.sha256((CORE / name).read_bytes()).hexdigest(),
                          (CORE / name).stat().st_mode & 0o777) for name, _, _, _ in profile)
        self.assertEqual(profile, observed)
        self.assertEqual(self.selected_core_continuity_profile(transport), MANAGED_NAMED_PROFILE)
        retained = dict(transport.SOURCE_PROFILES_V1)
        self.assertEqual(retained.pop(MANAGED_NAMED_PROFILE), profile)
        self.assertEqual((len(retained), digest(retained)), (71, 'd21e6b16aae0cfc3717e656041b0e955cffb02c0cc39e45f52b55bddeeaea8ea'))
        self.assertEqual(transport._WINDOWS_DG18_MANAGED_NAMED_PAIR_V1, (profile[0][2], profile[1][2]))
        self.assertTrue(transport._windows_core_profile_v1(profile))
        self.assert_windows_pair_selects_held_contract(MANAGED_NAMED_PROFILE)
        windows = {name: value for name, value in vars(transport).items()
                   if name.startswith("_WINDOWS_") and name.endswith("_PAIR_V1")}
        self.assertEqual(windows.pop("_WINDOWS_DG18_MANAGED_NAMED_PAIR_V1"), (profile[0][2], profile[1][2]))
        self.assertEqual((len(windows), digest(windows)), (35, 'bf6a42f2e2c4da1a6902b14ca1d33d9be4105d4a3596cc89afc4d2a7d5e51e85'))
        self.assertEqual(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[-1], profile)
        historical_profiles = owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[:-1]
        self.assertEqual((len(historical_profiles), digest(historical_profiles)), (70, '07c89d4360e9f35da9e617a8ef5aab2b006cdd87b31e971985c1f2484df33246'))
        self.assertNotIn(transport.SOURCE_PROFILES_V1["composite-20261123-dg18-a5-v1-original14"],
                         owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        transport_raw = transport_path.read_bytes()
        transport_sha = hashlib.sha256(transport_raw).hexdigest()
        transports = dict(owner._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1)
        self.assertEqual(transports.pop(transport_sha), len(transport_raw))
        self.assertEqual((len(transports), digest(transports)), (53, '7280c57fc6a3d72901ec96cabd29a164462426523dcdfc7faaa854db4dcbadb0'))
        pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
        self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[-1], pair)
        historical_pairs = route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[:-1]
        self.assertEqual((len(historical_pairs), digest(historical_pairs)), (44, '341ded261bbb2887b5e52a697574c75e06a8b40c452818eb743e443b56f6bb28'))
        receiver_raw = receiver_path.read_bytes()
        receiver_sha = hashlib.sha256(receiver_raw).hexdigest()
        route_raw = route_path.read_bytes()
        route_sha = hashlib.sha256(route_raw).hexdigest()
        for name, expected_owners, expected_routes in (
            ("skills/implementaudit/scripts/compile-work-graph.py", (14, '5085ce40d6b5f92bb6a8d0d41de55ed92163c170be23ddb020dcb3f5a8c01046'), (49, '547634fd8db8acab484012b544d5627efb4402e7ecc278e2f1674b0f5b772de7')),
            ("source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py", (14, '5085ce40d6b5f92bb6a8d0d41de55ed92163c170be23ddb020dcb3f5a8c01046'), (49, 'b9ca083b86b36b4ddb246c3d611262159550960dbe8f36032ed321f59bdd0432')),
        ):
            with self.subTest(compiler=name):
                compiler = load("complementary_compiler_" + name.replace("/", "_"), ROOT / name)
                self.assertLessEqual(len((ROOT / name).read_bytes()), 524288)
                self.assertEqual((compiler._NATIVE_STATIC_OWNER_BYTES, compiler._NATIVE_STATIC_OWNER_SHA256),
                                 (len(receiver_raw), receiver_sha))
                self.assertEqual((compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES, compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256),
                                 (len(transport_raw), transport_sha))
                owners = dict(compiler._NATIVE_STATIC_OWNER_PROFILES_V1)
                self.assertEqual(owners.pop(receiver_sha), len(receiver_raw))
                self.assertEqual((len(owners), digest(owners)), expected_owners)
                routes = dict(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1)
                self.assertEqual(routes.pop(route_sha), len(route_raw))
                self.assertEqual((len(routes), digest(routes)), expected_routes)


    @retained_realhost_0175_subject
    def test_realhost_0175_tuple_closes_actual_sources_and_preserves_all_predecessors(self):
        transport_path = ROOT / "scripts/work-graph-continuity-transport.py"
        receiver_path = ROOT / "scripts/operational-evidence.py"
        route_path = ROOT / "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
        transport = load("complementary_transport", transport_path)
        owner = load("complementary_receiver", receiver_path)
        route = load("complementary_route", route_path)
        digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        profile = transport.SOURCE_PROFILES_V1[REALHOST_0175_PROFILE]
        self.assertEqual(len(profile), 8)
        observed = tuple((name, len((CORE / name).read_bytes()), hashlib.sha256((CORE / name).read_bytes()).hexdigest(),
                          (CORE / name).stat().st_mode & 0o777) for name, _, _, _ in profile)
        self.assertEqual(profile, observed)
        self.assertEqual(self.selected_core_continuity_profile(transport), REALHOST_0175_PROFILE)
        retained = dict(transport.SOURCE_PROFILES_V1)
        self.assertEqual(retained.pop(REALHOST_0175_PROFILE), profile)
        self.assertEqual((len(retained), digest(retained)), (72, 'f2ba891b21cb077178cde41e2fa34f916a9646ef5afcdbfbdf9202da7ab1884f'))
        self.assertEqual(transport._WINDOWS_DG18_REALHOST_0175_PAIR_V1, (profile[0][2], profile[1][2]))
        self.assertTrue(transport._windows_core_profile_v1(profile))
        self.assert_windows_pair_selects_held_contract(REALHOST_0175_PROFILE)
        windows = {name: value for name, value in vars(transport).items()
                   if name.startswith("_WINDOWS_") and name.endswith("_PAIR_V1")}
        self.assertEqual(windows.pop("_WINDOWS_DG18_REALHOST_0175_PAIR_V1"), (profile[0][2], profile[1][2]))
        self.assertEqual((len(windows), digest(windows)), (36, '5fd1622cdd64e8f33dd5f0c2964f99710f4833dd391d6f0ffec24fc9f39269df'))
        self.assertEqual(owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[-1], profile)
        historical_profiles = owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1[:-1]
        self.assertEqual((len(historical_profiles), digest(historical_profiles)), (71, '16cec7ec2746bfe4c6f6daec0fe5faadbc39e9c60cad901bfcf9024533bc70ea'))
        self.assertNotIn(transport.SOURCE_PROFILES_V1["composite-20261123-dg18-a5-v1-original14"],
                         owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        transport_raw = transport_path.read_bytes()
        transport_sha = hashlib.sha256(transport_raw).hexdigest()
        transports = dict(owner._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1)
        self.assertEqual(transports.pop(transport_sha), len(transport_raw))
        self.assertEqual((len(transports), digest(transports)), (54, '0db5b1a7b68add59ccd172b0fbbe57332a19ad2b43b97b2286425af28c70e18e'))
        pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
        self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[-1], pair)
        historical_pairs = route._R0039_RETAINED_PREDECESSOR_OWNERS_V1[:-1]
        self.assertEqual((len(historical_pairs), digest(historical_pairs)), (45, '0adc62a49b44516350ad4d156648ed5dee3fe126f20edf3420102a095165c7d7'))
        receiver_raw = receiver_path.read_bytes()
        receiver_sha = hashlib.sha256(receiver_raw).hexdigest()
        route_raw = route_path.read_bytes()
        route_sha = hashlib.sha256(route_raw).hexdigest()
        for name, expected_owners, expected_routes in (
            ("skills/implementaudit/scripts/compile-work-graph.py", (15, 'd89eb744faef9e8772a668e22ce34a4ef1ec11f7be9eb46dd9b989c6ca934228'), (50, 'f3dd103a030ffb062165da29e91349814744a8f5faacff53cc9f683c5b1f3066')),
            ("source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py", (15, 'd89eb744faef9e8772a668e22ce34a4ef1ec11f7be9eb46dd9b989c6ca934228'), (50, '86475e57667c511ca74e891883a8ef6ca1994fd507a382c66be8e9c9e74a7b13')),
        ):
            with self.subTest(compiler=name):
                compiler = load("complementary_compiler_" + name.replace("/", "_"), ROOT / name)
                self.assertLessEqual(len((ROOT / name).read_bytes()), 524288)
                self.assertEqual((compiler._NATIVE_STATIC_OWNER_BYTES, compiler._NATIVE_STATIC_OWNER_SHA256),
                                 (len(receiver_raw), receiver_sha))
                self.assertEqual((compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES, compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256),
                                 (len(transport_raw), transport_sha))
                owners = dict(compiler._NATIVE_STATIC_OWNER_PROFILES_V1)
                self.assertEqual(owners.pop(receiver_sha), len(receiver_raw))
                self.assertEqual((len(owners), digest(owners)), expected_owners)
                routes = dict(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1)
                self.assertEqual(routes.pop(route_sha), len(route_raw))
                self.assertEqual((len(routes), digest(routes)), expected_routes)

    def test_final_admission_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _ordinary_progress_fixture["materialize"](checkout, Path(td) / "v48", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _final_admission_fixture["materialize"](checkout, Path(td) / "v47", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(FINAL_ADMISSION_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), FINAL_ADMISSION_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(FINAL_ADMISSION_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_ordinary_progress_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _typed_continuity_fixture["materialize"](checkout, Path(td) / "v49", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _ordinary_progress_fixture["materialize"](checkout, Path(td) / "v48", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(ORDINARY_PROGRESS_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), ORDINARY_PROGRESS_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(ORDINARY_PROGRESS_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_typed_continuity_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _selected_action_fixture["materialize"](checkout, Path(td) / "v50", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _typed_continuity_fixture["materialize"](checkout, Path(td) / "v49", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(TYPED_CONTINUITY_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), TYPED_CONTINUITY_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(TYPED_CONTINUITY_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_selected_action_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _serial_archive_fixture["materialize"](checkout, Path(td) / "v51", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _selected_action_fixture["materialize"](checkout, Path(td) / "v50", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(SELECTED_ACTION_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), SELECTED_ACTION_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(SELECTED_ACTION_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_serial_archive_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _receiving_fixture["materialize"](checkout, Path(td) / "v52", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _serial_archive_fixture["materialize"](checkout, Path(td) / "v51", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(SERIAL_ARCHIVE_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), SERIAL_ARCHIVE_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(SERIAL_ARCHIVE_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_receiving_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _lifecycle_fixture["materialize"](checkout, Path(td) / "v53", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _receiving_fixture["materialize"](checkout, Path(td) / "v52", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(RECEIVING_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), RECEIVING_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(RECEIVING_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def test_lifecycle_source_closure(self):
        with tempfile.TemporaryDirectory() as td:
            checkout = ROOT
            retained = _dg21_fixture["materialize"](checkout, Path(td) / "v54", "composite")
            self.enterContext(mock.patch.dict(globals(), ROOT=retained, CORE=retained / "skills/implementaudit/scripts"))
            prior = _lifecycle_fixture["materialize"](checkout, Path(td) / "v53", "composite")
            def receive(path, key):
                return (load(key + str(i), root / path) for i, root in enumerate((ROOT, prior)))
            transport, old = receive("scripts/work-graph-continuity-transport.py", "admission_transport")
            profiles = dict(transport.SOURCE_PROFILES_V1)
            profile = profiles.pop(LIFECYCLE_PROFILE)
            self.assertEqual(profiles, old.SOURCE_PROFILES_V1)
            self.assertEqual(self.selected_core_continuity_profile(transport), LIFECYCLE_PROFILE)
            self.assertTrue(transport._windows_core_profile_v1(profile))
            self.assert_windows_pair_selects_held_contract(LIFECYCLE_PROFILE)
            self.assertEqual(profile, tuple((n, (CORE/n).stat().st_size, hashlib.sha256((CORE/n).read_bytes()).hexdigest(),
                                             (CORE/n).stat().st_mode & 0o777) for n, *_ in profile))
            receiver, before = receive("scripts/operational-evidence.py", "admission_receiver")
            self.assertEqual(receiver._NATIVE_CONTINUITY_SOURCE_PROFILES_V1, before._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 + (profile,))
            route_path = "source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py"
            route, original = receive(route_path, "admission_route")
            pair = {"claim-run.sh": profile[0][1:3], "claim-run-rotation.py": profile[2][1:3]}
            self.assertEqual(route._R0039_RETAINED_PREDECESSOR_OWNERS_V1, original._R0039_RETAINED_PREDECESSOR_OWNERS_V1 + (pair,))
            def pin(path):
                raw = (ROOT/path).read_bytes()
                return {hashlib.sha256(raw).hexdigest(): len(raw)}
            tr = pin("scripts/work-graph-continuity-transport.py")
            self.assertEqual(receiver._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1, dict(before._NATIVE_CONTINUITY_TRANSPORT_PROFILES_V1) | tr)
            for prefix in ("", "source-peers/route-graph/"):
                compiler, history = receive(prefix + "skills/implementaudit/scripts/compile-work-graph.py", "admission_compiler")
                oe = pin("scripts/operational-evidence.py")
                self.assertEqual({compiler._NATIVE_STATIC_OWNER_SHA256: compiler._NATIVE_STATIC_OWNER_BYTES}, oe)
                self.assertEqual({compiler._NATIVE_CONTINUITY_TRANSPORT_SHA256: compiler._NATIVE_CONTINUITY_TRANSPORT_BYTES}, tr)
                self.assertEqual(compiler._NATIVE_STATIC_OWNER_PROFILES_V1, dict(history._NATIVE_STATIC_OWNER_PROFILES_V1) | oe)
                self.assertEqual(compiler._NATIVE_ROUTE_PRODUCER_PROFILES_V1, dict(history._NATIVE_ROUTE_PRODUCER_PROFILES_V1) | pin(route_path))

    def selected_core_continuity_profile(self, transport):
        names = (
            STRICT_READER_PROFILE,
            RECORD_STRUCTURE_PROFILE, RECORD_RECEIVING_PROFILE, RECORD_GRAMMAR_PROFILE, RECORD_NARROW_PROFILE, RECORD_INPUT_PROFILE, RECORD_DOMAIN_PROFILE, CHAIN_SCOPE_PROFILE, LESSON_PROOF_PROFILE, RECORD_OWNER_PROFILE, RECORD_BINDING_PROFILE, LIVE_LINE_PROFILE, ANDON_LAYOUT_PROFILE, PHASE_RECORD_PROFILE, SELECTOR_SCOPE_PROFILE, LIVE_PHASE_PROFILE, PHYSICAL_MEMBER_PROFILE, RETAINED_IDENTITY_PROFILE, BANK_DISCOVERY_PROFILE, PHASE_CUSTODY_PROFILE, BATTERY_CORRECTIVE_PROFILE, SCALAR_PRODUCER_PROFILE, APOSTROPHE_ALIAS_PROFILE, ALIAS_BOUNDARY_PROFILE, QUOTE_WRAPPER_PROFILE, STAGE_READING_PROFILE, POSITIVE_DOMAIN_PROFILE, FIELD_OWNERSHIP_PROFILE, WRITER_EFFECTS_PROFILE, INVOCATION_ROLES_PROFILE, EXPANSION_EXTENT_PROFILE, COMMENT_BOUNDARY_PROFILE, DECLARATION_SYNTAX_PROFILE, STREAM_IDENTITY_PROFILE, CAPTURE_BANK_PROFILE, FENCE_BOUNDARY_PROFILE, HANDOFF_EXCLUSIVE_PROFILE, PHASE_OBSERVATION_PROFILE, DISCOVERY_PROFILE, EPOCH_SCOPE_PROFILE, RECORD_SELECTION_PROFILE, PHASE_MEMBERSHIP_PROFILE, PHASE_SELECTION_PROFILE, PHASE_SCOPE_PROFILE, PHASE_RECEIVING_PROFILE, PHASE_BOUNDARY_PROFILE, PHASE_DECLARATION_PROFILE, PHASE_PHYSICAL_PROFILE, PHASE_LIVE_PROFILE, PHASE_INTERVAL_PROFILE, PHASE_OUTCOME_PROFILE, PHASE_ADMISSION_PROFILE, PHASE_STATUS_PROFILE, PHASE_FIELDS_PROFILE, PHASE_EVIDENCE_PROFILE, JOIN_REUSE_PROFILE, RECOVERY_FENCE_PROFILE, HEAP_PROFILE, CLOSING_PROFILE, REVIEW_PROFILE, COUNTER_PROFILE, BRACKET_PROFILE, DISCHARGE_PROFILE, WINDOW_V2_PROFILE, LIFECYCLE_PROFILE, RECEIVING_PROFILE, SERIAL_ARCHIVE_PROFILE, SELECTED_ACTION_PROFILE, TYPED_CONTINUITY_PROFILE, ORDINARY_PROGRESS_PROFILE, FINAL_ADMISSION_PROFILE, REALHOST_0175_PROFILE,
            MANAGED_NAMED_PROFILE,
            NATIVE_COMPATIBILITY_PROFILE,
            COMPLEMENTARY_PROFILE,
            "composite-20261120-native-owner-profile-v1-core",
            "composite-20261123-dg18-a5-v1-core",
            "composite-20261123-dg17-n07-v1-core",
            "composite-20261123-dg17-current-phase-v1-core",
            "composite-20261123-dg17-shared-successor-v1-core",
            "composite-20261123-dg18-or-v1-core",
            "composite-20261124-dg17-t14-v1-core",
            "composite-20261124-dg17-5s-v1-core",
            "composite-20261125-dg18-or-rotation-v1-core",
            "composite-20261130-closure-f-w-full-v1-core",
            "composite-20261203-dg18-window-clock-v1-core",
            "composite-20261204-dg18-principal-v1-core",
            "composite-20261204-dg18-named-v1-core",
            "composite-20261205-dg18-open-verified-v1-core",
            'composite-20261206-dg18-claim-scope-v1-core',
            "composite-20261206-r0007-recurrence-input-v1-core",
            "composite-20261208-commission03-closure-binding-v1-core",
            "composite-20261207-dg18-r0007-combined-v1-core",
            "dg18-typed-admission-20261207",
        )
        pair = tuple(hashlib.sha256((CORE / name).read_bytes()).hexdigest()
                     for name in ("claim-run.sh", "validate-run-root.sh"))
        selected = [name for name in names
                    if name in transport.SOURCE_PROFILES_V1
                    and tuple(row[2] for row in transport.SOURCE_PROFILES_V1[name][:2]) == pair]
        self.assertEqual(len(selected), 1)
        return selected[0]

    def test_retained_native_dependency_and_new_core_profiles_are_distinct(self):
        manifest = json.loads((ROOT / "source-peers/native-runtime/SOURCE_MANIFEST.json").read_bytes())
        retained = next(row for row in manifest["files"]
                        if row["path"].endswith("/claim-run-rotation.py"))
        live = (ROOT / retained["path"]).read_bytes()
        self.assertEqual((len(live), hashlib.sha256(live).hexdigest()),
                         (retained["bytes"], retained["sha256"]))
        # This exact held DG18 body is distinct from e412 and the newly current peer.
        raw = (ROOT / "test-support/dg18-complementary-test-history/received-dg18/native-peer-claim-run-rotation.py.fixture").read_bytes()
        self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                         (247069, '726726e0e3de1ab8afcd7e4e4a6c1b7fd2215202b460d7db40b28e9eeefd91c9'))
        self.assertEqual(retained["materialized_path"], "skills/implementaudit/scripts/claim-run-rotation.py")
        self.assertNotIn(retained["materialized_path"], [row["path"] for row in manifest["frozen_core_dependencies"]])
        transport = load("retained_core_transport", ROOT / "scripts/work-graph-continuity-transport.py")
        historical = transport.SOURCE_PROFILES_V1['composite-20261028-dg10-native-stop-v1-core']
        self.assertEqual(historical[2][1:3],
                         (259408, '1c70c0612bad4b2311bb89ddad60484937b5d195bf98380c3ef3e0d30d6cd94b'))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261028-dg10-native-stop-v1-original14'][2][1:3],
                         (246657, 'bc862f87428e86c608ddc5fe31ad8a3e2c8324b52c09ba379163db160ad70e93'))
        previous = transport.SOURCE_PROFILES_V1['composite-20261029-dg18-native-resume-v1-core']
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261029-dg18-native-resume-v1-original14'][2][1:3],
                         (246657, '82ddcbb3cf476098fbcac57c0550d4240457688df2c4504c8ab8caea2c3367b1'))
        prior_core = transport.SOURCE_PROFILES_V1['composite-20261120-native-owner-profile-v1-core']
        profile = transport.SOURCE_PROFILES_V1['composite-20261123-dg18-a5-v1-core']
        self.assertTrue(transport._windows_core_profile_v1(historical))
        self.assertTrue(transport._windows_core_profile_v1(previous))
        self.assertTrue(transport._windows_core_profile_v1(prior_core))
        self.assertTrue(transport._windows_core_profile_v1(profile))
        self.assertNotEqual(prior_core, profile)
        self.assertNotEqual(previous, profile)
        self.assertFalse(transport._windows_core_profile_v1(((*profile[0][:2], '0' * 64, profile[0][3]), *profile[1:])))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261028-terminal-inventory-v1-core'][1][1:3],
                         (114294, 'e7a20d7d5eab497338327814367fe8c7221a35cfe61bdfaadd91d84101f0d250'))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261028-original14-dg17-ledger-v1'][2][1:3],
                         (246657, '908cce5054dc23a9e74b6af695204fc6d9889681611311c7136f087fe0be1663'))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261028-core-dg17-ledger-v1'][2][1:3],
                         (259408, 'c91e7c3aa243919c4cdb398f999f28734f1a630511a99f6b1aa9dc477b2fae3c'))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261027-core-dg08-acquisition-v1'][1][1:3],
                         (113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283'))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261027-original14-dg08-acquisition-v1'][1][1:3],
                         (113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283'))
        self.assertEqual(transport.SOURCE_PROFILES_V1["composite-20261025-original14"][2],
                         ("claim-run-rotation.py", 246657, "4dbbd07b5a792289c13c1225a8099900682b3657396f60f4b74867502cbadf97", None))
        self.assertEqual(transport.SOURCE_PROFILES_V1['composite-20261026-original14-preparation-template-v1'][2][1:3], (246657, '31e30b564e83db80c11c18b3bf83eab9d901bf089af7dd7ebd2e7d823f5105f8'))
        self.assertNotEqual(profile, transport.SOURCE_PROFILES_V1["composite-20261026-core-cas-phases-v1"])
        current = transport.SOURCE_PROFILES_V1[self.selected_core_continuity_profile(transport)]
        observed = tuple((name, len((CORE / name).read_bytes()),
                          hashlib.sha256((CORE / name).read_bytes()).hexdigest(), mode)
                         for name, _, _, mode in current)
        self.assertEqual(observed, current)
        self.assertNotEqual(profile, transport.SOURCE_PROFILES_V1["composite-20261025-core-posix-reads"])
        self.assertNotEqual(profile, transport.SOURCE_PROFILES_V1["composite-20261025-core-retained-history-v1"])
        self.assertNotEqual(profile, transport.SOURCE_PROFILES_V1["composite-20261026-core-binder-v1"])

    def test_engineered_profiles_select_current_bytes_and_preserve_every_historical_domain(self):
        """Break caught: repaired helper bytes cannot reach a fixed accepting consumer."""
        transport = load("engineered_continuity_transport", ROOT / "scripts/work-graph-continuity-transport.py")
        owner = load("engineered_continuity_receiver", ROOT / "scripts/operational-evidence.py")
        prefix = "composite-20261120-native-owner-profile-v1-"
        prospective = "composite-20261123-dg18-a5-v1-core"
        n07 = "composite-20261123-dg17-n07-v1-core"
        current_phase = "composite-20261123-dg17-current-phase-v1-core"
        shared_successor = "composite-20261123-dg17-shared-successor-v1-core"
        a5_original14 = "composite-20261123-dg18-a5-v1-original14"
        or_core = "composite-20261123-dg18-or-v1-core"
        t14_core = "composite-20261124-dg17-t14-v1-core"
        s5_core = "composite-20261124-dg17-5s-v1-core"
        or_rotation_core = "composite-20261125-dg18-or-rotation-v1-core"
        closure_f = "composite-20261130-closure-f-w-full-v1-core"
        clock_core = 'composite-20261203-dg18-window-clock-v1-core'
        combined = 'composite-20261207-dg18-r0007-combined-v1-core'
        recurrence = "composite-20261206-r0007-recurrence-input-v1-core"
        commission03 = "composite-20261208-commission03-closure-binding-v1-core"
        typed_admission = "dg18-typed-admission-20261207"
        retained_profiles = dict(transport.SOURCE_PROFILES_V1)
        for name in ('composite-20261209-commission03-posix-population-v1-core',
                     'composite-20261209-commission03-event-wait-v1-core'):
            imported = retained_profiles.pop(name)
            self.assertIn(imported, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
            self.assertTrue(transport._windows_core_profile_v1(imported))
        strict_reader = retained_profiles.pop(STRICT_READER_PROFILE)
        self.assertIn(strict_reader, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(strict_reader))
        record_structure = retained_profiles.pop(RECORD_STRUCTURE_PROFILE)
        self.assertIn(record_structure, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_structure))
        record_receiving = retained_profiles.pop(RECORD_RECEIVING_PROFILE)
        self.assertIn(record_receiving, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_receiving))
        record_grammar = retained_profiles.pop(RECORD_GRAMMAR_PROFILE)
        self.assertIn(record_grammar, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_grammar))
        record_narrow = retained_profiles.pop(RECORD_NARROW_PROFILE)
        self.assertIn(record_narrow, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_narrow))
        record_input = retained_profiles.pop(RECORD_INPUT_PROFILE)
        self.assertIn(record_input, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_input))
        record_domain = retained_profiles.pop(RECORD_DOMAIN_PROFILE)
        self.assertIn(record_domain, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_domain))
        chain_scope = retained_profiles.pop(CHAIN_SCOPE_PROFILE)
        self.assertIn(chain_scope, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(chain_scope))
        lesson_proof = retained_profiles.pop(LESSON_PROOF_PROFILE)
        self.assertIn(lesson_proof, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(lesson_proof))
        record_owner = retained_profiles.pop(RECORD_OWNER_PROFILE)
        self.assertIn(record_owner, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_owner))
        record_binding = retained_profiles.pop(RECORD_BINDING_PROFILE)
        self.assertIn(record_binding, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_binding))
        live_line = retained_profiles.pop(LIVE_LINE_PROFILE)
        self.assertIn(live_line, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(live_line))
        andon_layout = retained_profiles.pop(ANDON_LAYOUT_PROFILE)
        self.assertIn(andon_layout, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(andon_layout))
        phase_record = retained_profiles.pop(PHASE_RECORD_PROFILE)
        self.assertIn(phase_record, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_record))
        selector_scope = retained_profiles.pop(SELECTOR_SCOPE_PROFILE)
        self.assertIn(selector_scope, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(selector_scope))
        live_phase = retained_profiles.pop(LIVE_PHASE_PROFILE)
        self.assertIn(live_phase, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(live_phase))
        physical_member = retained_profiles.pop(PHYSICAL_MEMBER_PROFILE)
        self.assertIn(physical_member, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(physical_member))
        retained_identity = retained_profiles.pop(RETAINED_IDENTITY_PROFILE)
        self.assertIn(retained_identity, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(retained_identity))
        bank_discovery = retained_profiles.pop(BANK_DISCOVERY_PROFILE)
        self.assertIn(bank_discovery, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(bank_discovery))
        phase_custody = retained_profiles.pop(PHASE_CUSTODY_PROFILE)
        self.assertIn(phase_custody, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_custody))
        battery_corrective = retained_profiles.pop(BATTERY_CORRECTIVE_PROFILE)
        self.assertIn(battery_corrective, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(battery_corrective))
        scalar_producer = retained_profiles.pop(SCALAR_PRODUCER_PROFILE)
        self.assertIn(scalar_producer, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(scalar_producer))
        apostrophe_alias = retained_profiles.pop(APOSTROPHE_ALIAS_PROFILE)
        self.assertIn(apostrophe_alias, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(apostrophe_alias))
        alias_boundary = retained_profiles.pop(ALIAS_BOUNDARY_PROFILE)
        self.assertIn(alias_boundary, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(alias_boundary))
        quote_wrapper = retained_profiles.pop(QUOTE_WRAPPER_PROFILE)
        self.assertIn(quote_wrapper, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(quote_wrapper))
        stage_reading = retained_profiles.pop(STAGE_READING_PROFILE)
        self.assertIn(stage_reading, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(stage_reading))
        positive_domain = retained_profiles.pop(POSITIVE_DOMAIN_PROFILE)
        self.assertIn(positive_domain, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(positive_domain))
        field_ownership = retained_profiles.pop(FIELD_OWNERSHIP_PROFILE)
        self.assertIn(field_ownership, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(field_ownership))
        writer_effects = retained_profiles.pop(WRITER_EFFECTS_PROFILE)
        self.assertIn(writer_effects, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(writer_effects))
        invocation_roles = retained_profiles.pop(INVOCATION_ROLES_PROFILE)
        self.assertIn(invocation_roles, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(invocation_roles))
        expansion_extent = retained_profiles.pop(EXPANSION_EXTENT_PROFILE)
        self.assertIn(expansion_extent, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(expansion_extent))
        comment_boundary = retained_profiles.pop(COMMENT_BOUNDARY_PROFILE)
        self.assertIn(comment_boundary, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(comment_boundary))
        declaration_syntax = retained_profiles.pop(DECLARATION_SYNTAX_PROFILE)
        self.assertIn(declaration_syntax, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(declaration_syntax))
        stream_identity = retained_profiles.pop(STREAM_IDENTITY_PROFILE)
        self.assertIn(stream_identity, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(stream_identity))
        capture_bank = retained_profiles.pop(CAPTURE_BANK_PROFILE)
        self.assertIn(capture_bank, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(capture_bank))
        fence_boundary = retained_profiles.pop(FENCE_BOUNDARY_PROFILE)
        self.assertIn(fence_boundary, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(fence_boundary))
        handoff_exclusive = retained_profiles.pop(HANDOFF_EXCLUSIVE_PROFILE)
        self.assertIn(handoff_exclusive, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(handoff_exclusive))
        phase_observation = retained_profiles.pop(PHASE_OBSERVATION_PROFILE)
        self.assertIn(phase_observation, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_observation))
        discovery = retained_profiles.pop(DISCOVERY_PROFILE)
        self.assertIn(discovery, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(discovery))
        epoch_scope = retained_profiles.pop(EPOCH_SCOPE_PROFILE)
        self.assertIn(epoch_scope, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(epoch_scope))
        record_selection = retained_profiles.pop(RECORD_SELECTION_PROFILE)
        self.assertIn(record_selection, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(record_selection))
        phase_membership = retained_profiles.pop(PHASE_MEMBERSHIP_PROFILE)
        self.assertIn(phase_membership, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_membership))
        phase_selection = retained_profiles.pop(PHASE_SELECTION_PROFILE)
        self.assertIn(phase_selection, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_selection))
        phase_scope = retained_profiles.pop(PHASE_SCOPE_PROFILE)
        self.assertIn(phase_scope, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_scope))
        phase_receiving = retained_profiles.pop(PHASE_RECEIVING_PROFILE)
        self.assertIn(phase_receiving, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_receiving))
        phase_boundary = retained_profiles.pop(PHASE_BOUNDARY_PROFILE)
        self.assertIn(phase_boundary, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_boundary))
        phase_declaration = retained_profiles.pop(PHASE_DECLARATION_PROFILE)
        self.assertIn(phase_declaration, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_declaration))
        phase_physical = retained_profiles.pop(PHASE_PHYSICAL_PROFILE)
        self.assertIn(phase_physical, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_physical))
        phase_live = retained_profiles.pop(PHASE_LIVE_PROFILE)
        self.assertIn(phase_live, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_live))
        phase_interval = retained_profiles.pop(PHASE_INTERVAL_PROFILE)
        self.assertIn(phase_interval, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_interval))
        phase_outcome = retained_profiles.pop(PHASE_OUTCOME_PROFILE)
        self.assertIn(phase_outcome, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_outcome))
        phase_admission = retained_profiles.pop(PHASE_ADMISSION_PROFILE)
        self.assertIn(phase_admission, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_admission))
        phase_status = retained_profiles.pop(PHASE_STATUS_PROFILE)
        self.assertIn(phase_status, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_status))
        phase_fields = retained_profiles.pop(PHASE_FIELDS_PROFILE)
        self.assertIn(phase_fields, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_fields))
        phase_evidence = retained_profiles.pop(PHASE_EVIDENCE_PROFILE)
        self.assertIn(phase_evidence, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(phase_evidence))
        reuse = retained_profiles.pop(JOIN_REUSE_PROFILE)
        self.assertIn(reuse, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(reuse))
        recovery = retained_profiles.pop(RECOVERY_FENCE_PROFILE)
        self.assertIn(recovery, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(recovery))
        heap = retained_profiles.pop(HEAP_PROFILE)
        self.assertIn(heap, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(heap))
        closing = retained_profiles.pop(CLOSING_PROFILE)
        self.assertIn(closing, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(closing))
        review = retained_profiles.pop(REVIEW_PROFILE)
        self.assertIn(review, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(review))
        counter = retained_profiles.pop(COUNTER_PROFILE)
        self.assertIn(counter, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(counter))
        bracket = retained_profiles.pop(BRACKET_PROFILE)
        self.assertIn(bracket, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(bracket))
        discharge = retained_profiles.pop(DISCHARGE_PROFILE)
        self.assertIn(discharge, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(discharge))
        current_window = retained_profiles.pop(WINDOW_V2_PROFILE)
        self.assertIn(current_window, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(current_window))
        retained_profiles.pop(LIFECYCLE_PROFILE)
        retained_profiles.pop(RECEIVING_PROFILE)
        retained_profiles.pop(SERIAL_ARCHIVE_PROFILE)
        retained_profiles.pop(SELECTED_ACTION_PROFILE)
        retained_profiles.pop(TYPED_CONTINUITY_PROFILE)
        retained_profiles.pop(ORDINARY_PROGRESS_PROFILE)
        retained_profiles.pop(FINAL_ADMISSION_PROFILE)
        self.assertIn(REALHOST_0175_PROFILE, retained_profiles)
        retained_profiles.pop(REALHOST_0175_PROFILE)
        self.assertIn(MANAGED_NAMED_PROFILE, retained_profiles)
        retained_profiles.pop(MANAGED_NAMED_PROFILE)
        self.assertIn(NATIVE_COMPATIBILITY_PROFILE, retained_profiles)
        retained_profiles.pop(NATIVE_COMPATIBILITY_PROFILE)
        self.assertIn(COMPLEMENTARY_PROFILE, retained_profiles)
        retained_profiles.pop(COMPLEMENTARY_PROFILE)
        self.assertEqual(len(retained_profiles), 69)
        profile = transport.SOURCE_PROFILES_V1[commission03]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        dg18_additions = {
            clock_core, 'composite-20261204-dg18-principal-v1-core',
            'composite-20261204-dg18-named-v1-core',
            'composite-20261205-dg18-open-verified-v1-core',
            'composite-20261206-dg18-claim-scope-v1-core', combined, typed_admission,
        }
        commission03_line = {name: rows for name, rows in retained_profiles.items()
                             if name not in dg18_additions}
        self.assertEqual(len(commission03_line), 62)
        self.assertEqual(hashlib.sha256(json.dumps(commission03_line, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "e7dbcdfdf57557511751bd37e97fb680e1d4d62eb7b352c65f5e8d14764180bd")
        previous = {name: rows for name, rows in commission03_line.items() if name != commission03}
        self.assertEqual(len(previous), 61)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "15f41549abb942ecc22a408023637053d7317cea0e9673bc3e02d62b40630514")
        v10_line = {name: rows for name, rows in retained_profiles.items()
                    if name != commission03}
        self.assertEqual(len(v10_line), 68)
        self.assertEqual(hashlib.sha256(json.dumps(v10_line, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "86c91d72191ef61a3d061bb97a18efcfdfdb0966fcf69235d10dd29fe6b6e929")
        typed = transport.SOURCE_PROFILES_V1[typed_admission]
        self.assertIn(typed, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(typed))
        before_typed = {name: rows for name, rows in v10_line.items() if name != typed_admission}
        self.assertEqual(len(before_typed), 67)
        merge_parents = {k: v for k, v in before_typed.items() if k != combined}
        self.assertEqual(len(merge_parents), 66)
        # Main's R0007 profile is additive to the same 60 retained domains below.
        main_current = merge_parents[recurrence]
        self.assertIn(main_current, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(main_current))
        dg18_line = {k: v for k, v in merge_parents.items() if k != recurrence}
        self.assertEqual(len(dg18_line), 65)
        claim_scope = 'composite-20261206-dg18-claim-scope-v1-core'
        before_claim_scope = {k:v for k,v in dg18_line.items() if k != claim_scope}
        self.assertEqual(len(before_claim_scope), 64)
        open_verified = 'composite-20261205-dg18-open-verified-v1-core'
        c10_profiles = {k:v for k,v in before_claim_scope.items() if k != open_verified}
        self.assertEqual(len(c10_profiles), 63)
        self.assertEqual(hashlib.sha256(json.dumps(c10_profiles, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                         'dd45ccd29c20491904740ef4965b17319464851450b436f6dbfe7754dd81fec8')
        named = 'composite-20261204-dg18-named-v1-core'
        historical = {k:v for k,v in c10_profiles.items() if k != named}
        self.assertEqual(len(historical), 62)
        self.assertEqual(hashlib.sha256(json.dumps(historical, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), 'aa4d3432f7457b8bc2db2eaf51f9c9e6490e8c12d2526d67fb4ed85f0fbfaaff')
        principal = 'composite-20261204-dg18-principal-v1-core'
        prior = {k: v for k, v in historical.items() if k != principal}
        self.assertEqual(len(prior), 61)
        self.assertEqual(hashlib.sha256(json.dumps(prior, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), 'a094644175bedbb627d1f9a4a85fdd4823086b1ee0726d63cb5360b9dba1119d')
        self.assertIn(prior[clock_core], owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(prior[clock_core]))
        retained = {name: rows for name, rows in prior.items() if name != clock_core}
        self.assertEqual(len(retained), 60)
        self.assertEqual(hashlib.sha256(json.dumps(retained, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '865e09f43002838c675ae7c6cb787bb3de1593996b98d401b9f1cba2a2c13a2f')
        self.assertIn(historical[principal], owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(historical[principal]))
        profile = transport.SOURCE_PROFILES_V1[named]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        current = transport.SOURCE_PROFILES_V1[open_verified]
        self.assertEqual([i for i in range(len(profile)) if profile[i] != current[i]], [0, 2])
        self.assertIn(current, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(current))
        previous_current = current
        current = transport.SOURCE_PROFILES_V1[claim_scope]
        self.assertEqual([i for i in range(len(current)) if previous_current[i] != current[i]], [0, 2])
        self.assertIn(current, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(current))
        # The merged current differs from each parent only where that parent lacked the other's change.
        dg18_current = current
        current = transport.SOURCE_PROFILES_V1[combined]
        self.assertEqual([i for i in range(len(current)) if dg18_current[i] != current[i]], [0, 1, 2])
        self.assertEqual([i for i in range(len(current)) if main_current[i] != current[i]], [0, 2, 3, 6, 7])
        self.assertEqual(current[1], main_current[1])
        self.assertIn(current, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(current))
        current_profile = transport.SOURCE_PROFILES_V1[STRICT_READER_PROFILE]
        observed = tuple((name, len((CORE / name).read_bytes()),
                          hashlib.sha256((CORE / name).read_bytes()).hexdigest(), mode)
                         for name, _, _, mode in current_profile)
        self.assertEqual(observed, current_profile)
        previous = {name: rows for name, rows in retained.items() if name != closure_f}
        self.assertEqual(len(previous), 59)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "67a291695902ab2230583c0a6dd23f39a53e79f9738d45a25ad4ec91cb92edd8")
        profile = transport.SOURCE_PROFILES_V1[closure_f]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != or_rotation_core}
        self.assertEqual(len(previous), 58)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "ec010e0c6348fe83bde3cd29431233015727341348e823e1a068b9b840c1c517")
        profile = transport.SOURCE_PROFILES_V1[or_rotation_core]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != s5_core}
        self.assertEqual(len(previous), 57)
        self.assertEqual(len(previous), 57)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "c013126dbf4eeab44072c67df93869039fd1dcfbc3bbf89ff52fdf1c006c6f17")
        profile = transport.SOURCE_PROFILES_V1[s5_core]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != t14_core}
        self.assertEqual(len(previous), 56)
        self.assertEqual(len(previous), 56)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "9b435f01ca4125a67c1b55061e48ebbdd0a9423dbc7b413f13fc4716746d32bb")
        profile = transport.SOURCE_PROFILES_V1[t14_core]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != or_core}
        self.assertEqual(len(previous), 55)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "85f6f7f5fb67043f575ec74e956c74b4b02ae2c011aa25b093c7e4ea0fb2c34f")
        profile = transport.SOURCE_PROFILES_V1[or_core]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != a5_original14}
        self.assertEqual(len(previous), 54)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "ebe0eb122a242ccd0a541fb918dd20af2f8120bab9e9882d3c80825bd5d66a9e")
        self.assertIn(transport.SOURCE_PROFILES_V1[a5_original14], transport.ORIGINAL14_SOURCE_PROFILES_V1)
        previous = {name: rows for name, rows in previous.items() if name != shared_successor}
        self.assertEqual(len(previous), 53)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "17c558bee3ab3170bc38d107ead6286a982cd271ad3f7a99454c56d842a6b98f")
        profile = transport.SOURCE_PROFILES_V1[shared_successor]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != current_phase}
        self.assertEqual(len(previous), 52)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "8b3a40dca831007be3254e9803e629dbdda4ccd1c204f2b157ed96c151a468ed")
        profile = transport.SOURCE_PROFILES_V1[current_phase]
        self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(profile))
        previous = {name: rows for name, rows in previous.items() if name != n07}
        self.assertEqual(len(previous), 51)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "9919760315f60cb3c892329958c8a7d9da308511064a19c7234e2231971fd326")
        self.assertIn(transport.SOURCE_PROFILES_V1[n07], owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertTrue(transport._windows_core_profile_v1(transport.SOURCE_PROFILES_V1[n07]))
        previous = {name: rows for name, rows in previous.items() if name != prospective}
        self.assertEqual(len(previous), 50)
        self.assertIn(transport.SOURCE_PROFILES_V1[prospective], owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "389cb640a34483b2faf0e9f1fab1ddb37c3463d19b837f29cad0600318c0bd24")
        previous = {name: rows for name, rows in previous.items() if not name.startswith(prefix)}
        self.assertEqual(len(previous), 48)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '0424405510c30897799bafb8921d64c7277fab1f6726596c86e49d5d7d68cdee')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261114-dg17-owner-temporary-v1-")}
        self.assertEqual(len(previous), 47)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '84e28126d77b86486cbe30dd6e7fc4b1762a321cc3e9e13dfdb5de37cd0b1c19')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261112-dg17-unowned-containment-v1-")}
        self.assertEqual(len(previous), 46)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '2deeb7a3c915f2bf8e68c48f6320a3dcbf152593ef708aa4d4fe41adbf64f8b5')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261112-dg17-windows-job-completion-v1-")}
        self.assertEqual(len(previous), 45)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '5b8171a819cd3b4bfd297d1d8f5a6fe53a4a9a1581c334e61170b537a05d584c')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261112-dg17-yield-schedule-owner-tree-v1-")}
        self.assertEqual(len(previous), 44)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '1899dd0a22eef54a19f16d4fd1e7e25b545c6c48a92c893af954629a3e92d98a')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261111-dg17-owner-timeout-reason-v1-")}
        self.assertEqual(len(previous), 43)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         'afbb513e6bad640b77568a6bc53472a4abf62bf48a59322f12e702bd05e7d596')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261105-r5-h0-mechanical-template-v1-")}
        self.assertEqual(len(previous), 42)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         '130fe36bc1780d48a422d331e592fd4051e1994ce9849368fffdc74458d7cd94')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261105-r5-windows-load-binding-v1-")}
        self.assertEqual(len(previous), 41)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         'e2b85eb225fcaf5845711833b48ae39afa850ded317dff86f6ae756294662c4d')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261105-r5-windows-companion-capture-v1-")}
        self.assertEqual(len(previous), 40)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         'df36e93324b15e6aecd3701e059cfd426714a25ddf8c8d6997018a959b2996a1')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261105-r5-windows-initialization-v1-")}
        self.assertEqual(len(previous), 39)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         'c70eff98c71f83219fc1776b77081942672dc12d463df2469db29b678a640348')
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261104-r4-controller-initialization-v1-")}
        self.assertEqual(len(previous), 38)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "b7e885d4bc1bddad04b5d43e2ca2ef3dca96bc46c79a916961373e154b68ffcd")
        previous = {name: rows for name, rows in previous.items()
                    if not name.startswith("composite-20261104-r4-native-canary-v4-")}
        self.assertEqual(len(previous), 37)
        self.assertEqual(hashlib.sha256(json.dumps(previous, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(), '8ce4b8d78c7ce1257231650f9c49b4df4a3d23a709df102ac24beb457ef0759c')
        historical = {name: rows for name, rows in previous.items()
                      if not name.startswith("composite-20261104-dg17-dg18-custody-v1-")}
        self.assertEqual(len(historical), 35)
        self.assertEqual(hashlib.sha256(json.dumps(historical, sort_keys=True,
                         separators=(",", ":")).encode()).hexdigest(),
                         "50c356cb09ebd3bf3b5be64bab44ba966f758e0abe7f24b8d87c17ef2978dda6")
        historical_original14 = self.commission03_original14_directory(transport)
        for kind, directory in (("core", CORE), ("original14", historical_original14)):
            with self.subTest(kind=kind):
                selected_name = self.selected_core_continuity_profile(transport) if kind == "core" else prefix + kind
                profile = transport.SOURCE_PROFILES_V1[selected_name]
                self.assertIn(profile, owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1)
                sources = tuple((str(directory / name), (directory / name).read_bytes())
                                for name, _, _, _ in profile)
                selected = transport.source_profiles_for_helpers_v1(sources[0][1], sources[1][1])
                self.assertIn(transport._platform_source_profile_v1(profile), selected)
                self.assertEqual(transport._source_profile(sources), transport._platform_source_profile_v1(profile))
                changed = ((sources[0][0], b"!" + sources[0][1][1:]), *sources[1:])
                self.assertEqual(transport.source_profiles_for_helpers_v1(changed[0][1], changed[1][1]), ())
                with self.assertRaisesRegex(transport.ContinuityTransportError, "SOURCE_REFUSED"):
                    transport._source_profile(changed)
                changed_helper = (*sources[:2], (sources[2][0], b"!" + sources[2][1][1:]), *sources[3:])
                with self.assertRaisesRegex(transport.ContinuityTransportError, "SOURCE_REFUSED"):
                    transport._source_profile(changed_helper)
                if kind == "original14" and os.name != "nt":
                    with mock.patch.object(subprocess, "run", side_effect=AssertionError("unsupported host dispatched")), \
                            self.assertRaisesRegex(transport.ContinuityTransportError, "UNSUPPORTED_HOST"):
                        transport._original14_call(None, None, ROOT, sources, ("--current-controller",))

    def test_windows_capture_receiver_platform_shapes_and_refusals(self):
        """Constructed platform rows exercise the real receiver; no native Windows credit."""
        import copy
        import stat
        import types
        owner = load("capture_receiver_shapes", ROOT / "scripts/operational-evidence.py")
        transport = load("capture_transport_shapes", ROOT / "scripts/work-graph-continuity-transport.py")
        profile = transport.SOURCE_PROFILES_V1[self.selected_core_continuity_profile(transport)]
        pair = dict(claim_sha256=profile[0][2], validate_sha256=profile[1][2])
        source = ROOT / "scripts/work-graph-continuity-transport.py"
        raw = source.read_bytes()
        transport_row = dict(path=str(source), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                             mode=stat.S_IMODE(source.stat().st_mode))
        def value(platform):
            rows = []
            for name, size, digest, _mode in profile:
                path = CORE / name
                row = dict(name=name, path=str(path), bytes=size, sha256=digest,
                           mode=stat.S_IMODE(path.stat().st_mode), links=1)
                row.update(dict(held=True) if platform == 'nt' else dict(readonly=True, seals=15))
                rows.append(row)
            if platform == 'nt':
                execution = dict(schema='implementaudit.continuity-windows-source-closure.v1',
                                 repository=str(ROOT), members=rows, custody='WINDOWS_HELD_FILES_V1',
                                 interpreter=owner._native_windows_interpreter_identity_v1())
            else:
                execution = dict(schema='implementaudit.continuity-source-closure.v2',
                                 repository=str(ROOT), members=rows,
                                 startup=dict(profile='ISOLATED_CPYTHON_V1', isolated=True,
                                              no_site=True, dont_write_bytecode=True))
            return dict(schema='implementaudit.native-continuity-closure.v1', execution=execution,
                        transport=transport_row)
        def read(path, _label, maximum):
            data = path.read_bytes()
            self.assertLessEqual(len(data), maximum)
            return data
        for platform in ('posix', 'nt'):
            with self.subTest(platform=platform), mock.patch.object(owner, 'os', types.SimpleNamespace(name=platform)), \
                    mock.patch.object(owner, '_native_file', side_effect=read):
                owner._native_check_continuity_closure_v1(value(platform), ROOT, CORE / 'compile-work-graph.py', pair)
                with self.assertRaisesRegex(ValueError, 'executed closure differs'):
                    owner._native_check_continuity_closure_v1(value('nt' if platform == 'posix' else 'posix'),
                                                             ROOT, CORE / 'compile-work-graph.py', pair)
                for mutation in ('digest', 'mode', 'member', 'path', 'custody'):
                    damaged = copy.deepcopy(value(platform))
                    rows = damaged['execution']['members']
                    if mutation == 'digest': rows[0]['sha256'] = '0' * 64
                    elif mutation == 'mode': rows[0]['mode'] ^= 0o100
                    elif mutation == 'member': rows.append(copy.deepcopy(rows[0]))
                    elif mutation == 'path': rows[0]['path'] += '-foreign'
                    else: rows[0]['held' if platform == 'nt' else 'seals'] = False
                    with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, 'executed closure differs'):
                        owner._native_check_continuity_closure_v1(damaged, ROOT, CORE / 'compile-work-graph.py', pair)
                foreign = dict(pair, claim_sha256='0' * 64)
                with self.assertRaisesRegex(ValueError, 'unknown or incomplete source closure'):
                    owner._native_check_continuity_closure_v1(value(platform), ROOT, CORE / 'compile-work-graph.py', foreign)
        # A POSIX registry mode mismatch remains a strict source refusal.
        damaged_profile = ((*profile[0][:3], profile[0][3] ^ 0o100), *profile[1:])
        with mock.patch.object(owner, '_NATIVE_CONTINUITY_SOURCE_PROFILES_V1', (damaged_profile,)), \
                mock.patch.object(owner, 'os', types.SimpleNamespace(name='posix')), \
                mock.patch.object(owner, '_native_file', side_effect=read), \
                self.assertRaisesRegex(ValueError, 'source differs from the qualified closure'):
            owner._native_check_continuity_closure_v1(value('posix'), ROOT, CORE / 'compile-work-graph.py', pair)

    def test_retained_native_profile_refuses_new_history_api_before_dispatch(self):
        peer = ROOT / "source-peers/route-graph/skills/implementaudit/scripts"
        with tempfile.TemporaryDirectory(prefix="history-source-profile-") as temp:
            repo = Path(temp).resolve()
            owner = repo / "owner"
            run = repo / "run"
            owner.mkdir()
            run.mkdir()
            for name in ("route-transaction.py", "route_request_policy.py"):
                shutil.copyfile(peer / name, owner / name)
            for name in ("claim-run.sh", "claim-run-rotation.py"):
                shutil.copyfile(PEER / name, owner / name)
            route = load("retained_history_receiver", owner / "route-transaction.py")
            prefix = "refs/implementaudit/continuity-receipts/fixture/"
            token, current = prefix + "G0002@" + "1" * 40, prefix + "G0003@" + "2" * 40
            fields = ["implementaudit.continuity-receipt.v3", "fixture", "fixture-claim", "run",
                      "G0002", "1" * 40, "refs/implementaudit/current-generations/fixture", "2" * 40,
                      *(["0" * 64] * 4), "retained-marker", prefix + "G0001@" + "3" * 40]
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured), mock.patch.object(
                    subprocess, "run", side_effect=AssertionError("unsupported profile dispatched")) as called:
                with self.assertRaises(SystemExit) as refused:
                    route.original14_retained_predecessor_v1(
                        repo, token, fields, controller="fixture", claim="fixture-claim",
                        run_identity="run", generation="G0002", current_receipt=current,
                        explicit_run_root=str(run))
                self.assertEqual(refused.exception.code, 2)
                called.assert_not_called()
            self.assertIn("exceeds its exact source bound", captured.getvalue())

    @unittest.skipUnless(os.name == "posix", "actual POSIX FIFO replacement")
    def test_route_source_replaced_by_fifo_refuses_before_read(self):
        worker = r'''
import importlib.util, os, pathlib, sys
root = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("fifo_route_loader", root / "compile-work-graph.py")
graph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(graph)
target = root / "route-transaction.py"
original_open = os.open
def replaced_open(path, flags, *args, **kwargs):
    if pathlib.Path(path) == target:
        target.unlink()
        os.mkfifo(target)
        print("FIFO_REPLACEMENT_REACHED", flush=True)
    return original_open(path, flags, *args, **kwargs)
os.open = replaced_open
try:
    graph._native_route_scope_module_v1()
except graph.WorkGraphError as error:
    print(str(error), flush=True)
else:
    raise AssertionError("nonregular route source was accepted")
'''
        peer = ROOT / "source-peers/route-graph/skills/implementaudit/scripts"
        for source in (CORE, peer):
            with self.subTest(source=source), tempfile.TemporaryDirectory(prefix="route-loader-fifo-") as temp:
                target = Path(temp)
                shutil.copyfile(source / "compile-work-graph.py", target / "compile-work-graph.py")
                for name in ("route-transaction.py", "route_request_policy.py"):
                    shutil.copyfile(peer / name, target / name)
                try:
                    result = subprocess.run([sys.executable, "-B", "-c", worker, str(target)],
                                            capture_output=True, timeout=5)
                except subprocess.TimeoutExpired as error:
                    self.fail("route source read blocked; actual stdout=" + repr(error.stdout)
                              + "; actual stderr=" + repr(error.stderr))
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                self.assertIn(b"FIFO_REPLACEMENT_REACHED", result.stdout)
                self.assertIn(b"native route producer source identity changed", result.stdout)

    @unittest.skipUnless(os.name == "posix", "actual POSIX static-owner source replacement")
    def test_static_owner_source_replaced_by_fifo_refuses_before_read(self):
        worker = r'''
import importlib.util, os, pathlib, sys
path = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("static_owner_loader", path)
graph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(graph)
target = path.parents[3] / "scripts/operational-evidence.py"
original_open = os.open
def substituted_open(name, flags, *args, **kwargs):
    if pathlib.Path(name) == target:
        target.rename(target.with_suffix(".retained"))
        os.mkfifo(target)
        print("STATIC_OWNER_FIFO_REPLACEMENT", flush=True)
    return original_open(name, flags, *args, **kwargs)
os.open = substituted_open
try:
    graph._native_static_owner_module_v1()
except graph.WorkGraphError as error:
    print(str(error), flush=True)
else:
    raise AssertionError("nonregular static owner was accepted")
'''
        with tempfile.TemporaryDirectory(prefix="static-owner-fifo-") as temporary:
            target = Path(temporary)
            compiler = target / "skills/implementaudit/scripts/compile-work-graph.py"
            compiler.parent.mkdir(parents=True)
            shutil.copyfile(CORE / compiler.name, compiler)
            owner = target / "scripts/operational-evidence.py"
            owner.parent.mkdir()
            shutil.copyfile(ROOT / "scripts/operational-evidence.py", owner)
            try:
                result = subprocess.run([sys.executable, "-B", "-c", worker, str(compiler)],
                                        capture_output=True, timeout=5)
            except subprocess.TimeoutExpired as error:
                self.fail("static owner source read blocked; owned worker killed/reaped; stdout="
                          + repr(error.stdout))
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertIn(b"STATIC_OWNER_FIFO_REPLACEMENT", result.stdout)
            self.assertIn(b"native static source owner is unavailable or changed", result.stdout)

    def test_lossless_research_observation_retains_complete_original(self):
        """Fixed research snapshot coherence, not native or transitive read credit."""
        stem = "docs/research/implementaudit/r003f-r0041-pending-source-"
        original_name = stem + "qualification.json"
        carrier_name = original_name + ".gz"
        manifest_name = stem + "transport.json"
        manifest = json.loads((ROOT / manifest_name).read_bytes())
        self.assertEqual(manifest["schema"], "implementaudit.research-evidence-transport.v1")
        expected = {
            "original": (original_name, 30022077,
                         "0a35a0e973d5627493928801a3ea82df8e5a82d37fa72d6e3cf795059cb63c57",
                         "707953224788ffe951b50a265fb7c456fda76e36"),
            "carrier": (carrier_name, 5037688,
                        "ed46a9a90918a794beeaa42ceeba0b85bb14f46e72d66101443b857a30cb7941",
                        "f0663d5fbe1e9f429b062001ab6fa025742d1a31"),
        }
        captured = {}
        for role, (name, size, sha256, blob) in expected.items():
            with self.subTest(role=role):
                self.assertEqual({key: manifest[role][key] for key in
                                  ("path", "bytes", "sha256", "git_blob")},
                                 dict(path=name, bytes=size, sha256=sha256, git_blob=blob))
                path = ROOT / name
                self.assertFalse(path.is_symlink())
                self.assertTrue(path.is_file())
                self.assertEqual(path.stat().st_size, size)
                raw = path.read_bytes()
                self.assertEqual(len(raw), size)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), sha256)
                self.assertEqual(hashlib.sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest(), blob)
                captured[role] = raw
        self.assertEqual(manifest["carrier"]["format"], "gzip")
        self.assertEqual(manifest["original"]["immutable_commit"],
                         "0049ea15d4e406aa6970ef6c30ea57f58154d757")
        self.assertEqual(manifest["original"]["immutable_tree"],
                         "20d88dc9fe0d27ab364d33e58fd2b80878b38b06")
        with gzip.GzipFile(fileobj=io.BytesIO(captured["carrier"])) as stream:
            decoded = stream.read(expected["original"][1] + 1)
        self.assertEqual(decoded, captured["original"])
        site = json.loads((ROOT / "docs/portal/site.json").read_bytes())
        for names in (site["semantic_sources"], site["pages"]["research-lineage-overview"]["sources"]):
            self.assertEqual(names.count(carrier_name), 1)
            self.assertEqual(names.count(manifest_name), 1)
            self.assertNotIn(original_name, names)

    @unittest.skipUnless(os.name == "posix", "POSIX descriptor admission controls")
    def test_status_read_guard_admits_only_the_recorded_readonly_descriptor(self):
        fixture = load("status_descriptor_fixture", ROOT / "tests/cognition-pending-durability.py")
        with tempfile.TemporaryDirectory(prefix="status-descriptor-") as temporary:
            path, foreign = Path(temporary) / "allowed", Path(temporary) / "foreign"
            path.write_bytes(b"original")
            foreign.write_bytes(b"unrelated")
            guard = fixture.StatusReadAudit({path})
            descriptor = os.open(path, os.O_RDONLY)
            other = os.open(foreign, os.O_RDONLY)
            try:
                with self.assertRaisesRegex(AssertionError, "no admitted pathname"):
                    guard.record_open(descriptor, path, os.O_RDONLY)
                guard("open", (str(path), "r", os.O_RDONLY))
                guard.record_open(descriptor, path, os.O_RDONLY)
                for candidate in (other, True, str(descriptor), str(foreign)):
                    with self.subTest(candidate=candidate), self.assertRaises(AssertionError):
                        guard("open", (candidate, "r", os.O_RDONLY))
                for candidate in (str(path), descriptor):
                    with self.subTest(writable=candidate), self.assertRaisesRegex(AssertionError, "writable"):
                        guard("open", (candidate, "r+", os.O_RDWR))
                guard("open", (descriptor, "r", os.O_RDONLY))
                self.assertEqual(guard.opened, [str(path)])
                self.assertEqual(guard.wrapped, {descriptor})
                with self.assertRaisesRegex(AssertionError, "repeated"):
                    guard("open", (descriptor, "r", os.O_RDONLY))
                for event in ("os.listdir", "os.scandir", "os.rename", "os.remove", "os.rmdir",
                              "os.mkdir", "subprocess.Popen", "os.system", "socket.connect"):
                    with self.subTest(event=event), self.assertRaisesRegex(AssertionError, "forbidden"):
                        guard(event, ())
                changed = fixture.StatusReadAudit({path})
                changed("open", (str(path), "r", os.O_RDONLY))
                changed.record_open(descriptor, path, os.O_RDONLY)
                path.write_bytes(b"changed size")
                with self.assertRaisesRegex(AssertionError, "identity changed"):
                    changed("open", (descriptor, "r", os.O_RDONLY))
            finally:
                os.close(descriptor)
                os.close(other)

    def test_shell_scanner_retains_logical_statement_boundaries(self):
        checker = (ROOT / "scripts/check-helper-reachability.sh").read_text(encoding="utf-8")
        python = checker.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        function = next(node for node in ast.parse(python).body
                        if isinstance(node, ast.FunctionDef) and node.name == "captured_shell_companion")
        namespace = dict(ast=ast, io=io, json=json, hashlib=hashlib, re=re, tokenize=tokenize,
                         projection_payloads={"standalone_compatibility": {
                             "scripts/claim-run-rotation.py": (CORE / "claim-run-rotation.py").read_bytes()}})
        exec(compile(ast.Module(body=[function], type_ignores=[]), "source_scanner", "exec"), namespace)
        source = (CORE / "claim-run.sh").read_text(encoding="utf-8")
        check = namespace["captured_shell_companion"]
        self.assertTrue(check("claim-run-rotation.py", source))
        changed = source.replace('exec(compile(raw, str(path), "exec",', 'exec\n(compile(raw, str(path), "exec",')
        self.assertNotEqual(changed, source)
        self.assertFalse(check("claim-run-rotation.py", changed))
        for old, new in (("select_claim_python() {", "unbound_selector() {"),
                         ('rotation_py="$(select_claim_python)" || {', 'rotation_py="$(foreign_selector)" || {')):
            changed = source.replace(old, new)
            self.assertNotEqual(changed, source)
            self.assertFalse(check("claim-run-rotation.py", changed))

    def test_current_pending_fixture_profile_is_exact_and_still_refuses_native_reservation(self):
        fixture = load("composite_pending_fixture", ROOT / "tests/cognition-pending-durability.py")
        pins = fixture.source_pins(ROOT)
        selected = fixture.reservation_refusal_profile(pins)
        self.assertEqual(selected["qualified_checkpoint"], 'source-sha256:5bb21eed89945a8da97857f980b1f85a06dc07df47b25475b9173f23e82ce8f8')
        self.assertEqual(selected["stored_json_refusal"], "PENDING_STATE_JSON")
        self.assertEqual(selected["nonfinite_counter_refusal"], "PENDING_STATE_JSON_CONSTANT")
        r3 = dict(pins)
        r3[str(fixture.PEER / "host-session-binding.py")] = "f024cd50b4e5cdd3b93f16fe1d0489952a534a0a5f880c842c14afc897ac2bc7"
        r3[str(fixture.PEER / "compaction-result-observation.py")] = "15de2cb86378960163be08876876ff2473dc034704f6dad014d90a9bb7dc7156"
        r3[str(fixture.PEER / "compaction-audit-pending.py")] = "44f37242fed8e136b548172fdd8d95de270552d8c176e8563b5b4075ac059198"
        r3[str(fixture.PEER / "compaction-source-owner-codex-app.py")] = "8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf"
        self.assertEqual(fixture.reservation_refusal_profile(r3), {**selected,
            "qualified_checkpoint": "source-sha256:8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf"})
        before_issuer_repair = dict(r3)
        before_issuer_repair[str(fixture.PEER / "compaction-source-owner-codex-app.py")] = "681b22da6ee2fc5a84cfab7547a9f0551a76c97659e6b5c5b7158ff910117c23"
        self.assertEqual(fixture.reservation_refusal_profile(before_issuer_repair), {
            **selected,
            "qualified_checkpoint": "source-sha256:44f37242fed8e136b548172fdd8d95de270552d8c176e8563b5b4075ac059198"})
        before_pending_repair = dict(before_issuer_repair)
        before_pending_repair[str(fixture.PEER / "compaction-audit-pending.py")] = "e9e8b5f9246f288ceade888c44ad4f1445033f4d944eabf3d8e4da391891a682"
        self.assertEqual(fixture.reservation_refusal_profile(before_pending_repair), {
            **selected,
            "qualified_checkpoint": "source-sha256:681b22da6ee2fc5a84cfab7547a9f0551a76c97659e6b5c5b7158ff910117c23"})
        # Historical tuples must not inherit the changed current source owners.
        prior_generic = {
            str(fixture.PEER / 'compaction-audit-pending.py'): '8c16f7f142b67eb4504ae275bf53e8ea104bb75378748402e8a4c0a31efdbc43',
            str(fixture.PEER / 'compaction-result-observation.py'): '9ea603b9d923df5c155c7a5406ee2dac21cbc8fc87ec205f978e3130fbe43345',
            str(fixture.PEER / 'compaction-source-owner-codex-app.py'): '799d468f8a98a6990c798488517ba27f273f4862d6066a9b228ab0d1c7c6a517',
            str(fixture.PEER / 'host-session-binding.py'): '62558bb209129c66b55d2a97325d16db4aecfd2ecbeb71323dd44070a50f0890',
        }
        self.assertEqual(fixture.reservation_refusal_profile(prior_generic), {
            **selected,
            "qualified_checkpoint": "source-sha256:799d468f8a98a6990c798488517ba27f273f4862d6066a9b228ab0d1c7c6a517"})
        prior_current = dict(prior_generic)
        prior_current[str(fixture.PEER / "compaction-source-owner-codex-app.py")] = "2fcb390a3e4105adc1178000e736b1a09b3b5a59db03fdd744cda895a1352d04"
        self.assertEqual(fixture.reservation_refusal_profile(prior_current), {
            **selected,
            "qualified_checkpoint": "source-sha256:8c16f7f142b67eb4504ae275bf53e8ea104bb75378748402e8a4c0a31efdbc43"})
        prior_combined = dict(prior_current)
        prior_combined[str(fixture.PEER / "compaction-audit-pending.py")] = "b12a6e385bb911e54c641c8a3c56ba0d0a40819083f4444f2659c6eecd55af8c"
        self.assertEqual(fixture.reservation_refusal_profile(prior_combined), {
            "qualified_checkpoint": "f74a7c6675073af8c78f8a83ef5f3eb1476d2bfb",
            "expected_reason": "NONPROTECTED_PROJECTION_PROFILE_REQUIRED",
            "stored_json_refusal": "PENDING_STATE_JSON",
            "nonfinite_counter_refusal": "PENDING_STATE_JSON_CONSTANT"})
        historical = dict(prior_current)
        historical[str(fixture.PEER / "compaction-audit-pending.py")] = "9b5faf290e08d3df77b15d5e5301a3760c4e599d16719cf8f72e1768522ea691"
        self.assertEqual(fixture.reservation_refusal_profile(historical), {
            "qualified_checkpoint": "5d90c706518cd08f13dfbb2024e806702cae85e9",
            "expected_reason": "NONPROTECTED_PROJECTION_PROFILE_REQUIRED"})
        self.assertEqual(selected["expected_reason"], "NONPROTECTED_PROJECTION_PROFILE_REQUIRED")
        for old_pending in ("b12a6e385bb911e54c641c8a3c56ba0d0a40819083f4444f2659c6eecd55af8c",
                            "9b5faf290e08d3df77b15d5e5301a3760c4e599d16719cf8f72e1768522ea691"):
            mixed = dict(pins)
            mixed[str(fixture.PEER / "compaction-audit-pending.py")] = old_pending
            with self.subTest(mixed_pending=old_pending), self.assertRaises(AssertionError):
                fixture.reservation_refusal_profile(mixed)
        for name in pins:
            for missing in (False, True):
                changed = dict(pins)
                if missing:
                    del changed[name]
                else:
                    changed[name] = "0" * 64
                with self.subTest(name=name, missing=missing), self.assertRaises(AssertionError):
                    fixture.reservation_refusal_profile(changed)

    def test_explicit_current_prefix_preserves_historical_gate(self):
        prefix = load("composite_prefix", ROOT / "scripts/qualify-work-graph-prefix.py")
        compiler = load("composite_prefix_compiler", CORE / "compile-work-graph.py")
        # The scan-repaired prefix keeps the predecessor registry; runtime 0.4.1 is not admitted by it.
        current = (ROOT / "scripts/verify-package.sh").read_bytes()
        registry = (ROOT / "test-support/v041-predecessor/scripts/verify-package.sh").read_bytes()
        self.assertNotEqual(current, registry)
        with self.assertRaisesRegex(ValueError, "registry"):
            prefix.select_prefix(compiler, current, prefix.ENVIRONMENT, profile=prefix.SCAN_REPAIRED_COMPOSITE_PROFILE)
        historical = (ROOT / "test-support/work-graph-registry/original117/verify-package.sh").read_bytes()
        self.assertEqual(hashlib.sha256(historical).hexdigest(), prefix.REGISTRY_SHA256)
        old_graph, old_scope, old_data = prefix.select_prefix(compiler, historical, prefix.ENVIRONMENT)
        self.assertEqual(len(old_graph["nodes"]), 117)
        with self.assertRaisesRegex(ValueError, "registry"):
            prefix.select_prefix(compiler, registry, prefix.ENVIRONMENT)
        predecessor = historical_fixture_bytes(
            ROOT / "test-support/r5-verifier-scan-history/v12-source/scripts/verify-package.sh")
        prior_graph, _, _ = prefix.select_prefix(compiler, predecessor, prefix.ENVIRONMENT, profile=prefix.COMPOSITE_PROFILE)
        for source, profile in ((registry, prefix.COMPOSITE_PROFILE), (predecessor, prefix.SCAN_REPAIRED_COMPOSITE_PROFILE)):
            with self.assertRaisesRegex(ValueError, "registry"):
                prefix.select_prefix(compiler, source, prefix.ENVIRONMENT, profile=profile)
        graph, scope, data = prefix.select_prefix(
            compiler, registry, prefix.ENVIRONMENT, profile=prefix.SCAN_REPAIRED_COMPOSITE_PROFILE)
        self.assertEqual(scope["nodes"], [node["id"] for node in graph["nodes"][:23]])
        self.assertEqual(data, b"".join(node["source"].encode() for node in graph["nodes"][:23]))
        self.assertEqual(scope["stop_before"], "COMMAND:scripts/check-added-lines-clean.sh:0")
        self.assertEqual(scope["registry_sha256"], hashlib.sha256(registry).hexdigest())
        self.assertEqual(scope["canonical_node_count"], len(graph["nodes"]))
        self.assertEqual(scope["composition"], "ONE_COMPOSITE_SHELL_GROUP_NO_HISTORICAL_RECEIPT_REUSE")
        self.assertNotEqual(scope["graph_digest"], old_scope["graph_digest"])
        self.assertNotEqual(scope["graph_digest"], prior_graph["digest"])
        self.assertNotEqual(data, old_data)
        self.assertEqual(scope["historical_receipt_reuse"], "FORBIDDEN")
        # Every prefix profile here is historical: runtime 0.4.1 programs resolve to their retained predecessors.
        predecessor = ROOT / "test-support/v041-predecessor"
        programs = {name: {"sha256": hashlib.sha256(((predecessor / name) if (predecessor / name).is_file()
                                                     else (ROOT / name)).read_bytes()).hexdigest()}
                    for name in prefix.PROGRAM_PINS}
        live_programs = {name: {"sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest()}
                         for name in prefix.PROGRAM_PINS}
        if live_programs != programs:
            with self.assertRaisesRegex(ValueError, "executable"):
                prefix.validate_programs({"files": live_programs}, profile=prefix.SCAN_REPAIRED_COMPOSITE_PROFILE)
        # The prefix predates the retrospective witness checks. Use the
        # same physical original73 specimen as the finite-leaf receiver.
        routing = "scripts/check-audit-object-routing-contract.sh"
        retained_inputs = load("prefix_historical_inputs", ROOT / "tests/work-graph-historical-fixture.py")
        marker = "scripts/check-marker-order.sh"
        programs[marker] = {"sha256": hashlib.sha256(retained_inputs.original(marker)).hexdigest()}
        self.assertEqual(programs[marker]["sha256"], prefix.PROGRAM_PINS[marker])
        self.assertNotEqual(programs[marker], live_programs[marker])
        previous_routing = {"sha256": hashlib.sha256(retained_inputs.original(routing)).hexdigest()}
        self.assertEqual(previous_routing["sha256"], prefix.PROGRAM_PINS[routing])
        self.assertNotEqual(previous_routing, live_programs[routing])
        programs[routing] = previous_routing
        # Historical prefix profiles retain the physical pre-inventory scanner.
        scanner = "scripts/check-installed-payload-self-contained.sh"
        retained_scanner = (ROOT / "test-support/work-graph-registry"
                            / "standalone-inventory-scanner-v1" / scanner)
        previous_scanner = {"sha256": hashlib.sha256(retained_scanner.read_bytes()).hexdigest()}
        self.assertEqual(previous_scanner["sha256"], prefix.PROGRAM_PINS[scanner])
        self.assertNotEqual(previous_scanner, programs[scanner])
        claim_checker = "scripts/check-public-claim-boundaries.sh"
        retained_checker = (ROOT / "test-support/work-graph-registry/composite-prefix23-before-evolved-docs"
                            / "check-public-claim-boundaries.sh.gz")
        previous_checker = {"sha256": hashlib.sha256(gzip.decompress(retained_checker.read_bytes())).hexdigest()}
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": programs | {claim_checker: previous_checker}},
                                     profile=prefix.STAGE_B_COMPOSITE_PROFILE)
        # Stage B accepted its original physical builder. V30 is source receiving only.
        fixture = load("retained_stage_b_programs", ROOT / "tests/c5-selected-source-fixture.py")
        builder = "scripts/package-contract.py"
        previous_builder, _ = fixture.pre_f_members(ROOT)[builder]
        stage_b = programs | {claim_checker: previous_checker, scanner: previous_scanner,
                              builder: {"sha256": hashlib.sha256(previous_builder).hexdigest()}}
        prefix.validate_programs({"files": stage_b}, profile=prefix.STAGE_B_COMPOSITE_PROFILE)
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": stage_b | {marker: live_programs[marker]}},
                                     profile=prefix.STAGE_B_COMPOSITE_PROFILE)
        # The closed shared-successor profile binds the previous repo-only builder.
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": programs}, profile=prefix.SHARED_SUCCESSOR_COMPOSITE_PROFILE)
        shared = dict(stage_b, **{"scripts/package-contract.py": {"sha256": prefix.SHARED_SUCCESSOR_PROGRAM_PINS["scripts/package-contract.py"]}})
        prefix.validate_programs({"files": shared}, profile=prefix.SHARED_SUCCESSOR_COMPOSITE_PROFILE)
        for selected_profile, selected_programs in (
                (prefix.STAGE_B_COMPOSITE_PROFILE, stage_b),
                (prefix.SHARED_SUCCESSOR_COMPOSITE_PROFILE, shared)):
            with self.subTest(current_routing=selected_profile), self.assertRaisesRegex(ValueError, "executable"):
                prefix.validate_programs({"files": selected_programs | {routing: live_programs[routing]}},
                                         profile=selected_profile)
            with self.subTest(current_scanner=selected_profile), self.assertRaisesRegex(ValueError, "executable"):
                prefix.validate_programs({"files": selected_programs | {scanner: programs[scanner]}},
                                         profile=selected_profile)
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": shared}, profile=prefix.STAGE_B_COMPOSITE_PROFILE)
        # The closed scan-repaired profile binds an earlier repo-only builder.
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": programs}, profile=prefix.SCAN_REPAIRED_COMPOSITE_PROFILE)
        profile = "COMPOSED_COMPOSITE_PREFIX_23_V1"
        # This closed historical C4 profile binds both original owners.
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": programs}, profile=profile)
        retained_package = ROOT / "fixtures/work-graph-c5-inputs/r4-package-contract-before-build-cache.py"
        retained = {
            scanner: retained_scanner.read_bytes(),
            "scripts/package-contract.py": retained_package.read_bytes(),
            "scripts/check-public-claim-boundaries.sh": gzip.decompress(retained_checker.read_bytes()),
        }
        historical_programs = programs | {
            name: {"sha256": hashlib.sha256(raw).hexdigest()} for name, raw in retained.items()
        }
        prefix.validate_programs({"files": historical_programs}, profile=profile)
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": historical_programs | {routing: live_programs[routing]}},
                                     profile=profile)
        for name in retained:
            with self.subTest(live_program=name), self.assertRaisesRegex(ValueError, "executable"):
                prefix.validate_programs({"files": historical_programs | {name: programs[name]}}, profile=profile)
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": historical_programs})
        historical_programs["scripts/package-contract.py"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "executable"):
            prefix.validate_programs({"files": historical_programs}, profile=profile)
        with self.assertRaisesRegex(ValueError, "registry"):
            prefix.select_prefix(compiler, historical, prefix.ENVIRONMENT,
                                 profile="COMPOSED_COMPOSITE_PREFIX_23_V1")
        for changed in (registry + b"\n", registry.replace(b"tests/composite-source.test.sh", b"tests/omitted-source.test.sh")):
            with self.assertRaisesRegex(ValueError, "registry"):
                prefix.select_prefix(compiler, changed, prefix.ENVIRONMENT,
                                     profile="COMPOSED_COMPOSITE_PREFIX_23_V1")

    def test_pending_corruption_cannot_erase_obligations(self):
        owner = load("composite_pending", PEER / "compaction-audit-pending.py")
        with tempfile.TemporaryDirectory(prefix="composite-pending-") as temp:
            store = Path(temp)
            state = owner.blank("composite-fixture")
            owner.add_observation(state, "observed-boundary", "COMPLETED_RESUMED_BOUNDARY", {})
            path = owner.state_path(store, state["session_id"])
            path.parent.mkdir(parents=True)
            original = json.dumps(state).encode()
            path.write_bytes(original)
            self.assertEqual(owner.decision(owner.load(store, state["session_id"]))["decision"], "AUDIT_STATE_REQUIRED")
            bad = original[:-1] + b', "observations": {}}'
            path.write_bytes(bad)
            with self.assertRaisesRegex(owner.Refusal, "DUPLICATE_JSON_KEY"):
                owner.load(store, state["session_id"])
            self.assertEqual(path.read_bytes(), bad)
            state["observations"]["observed-boundary"]["consumed_version"] = True
            path.write_bytes(json.dumps(state).encode())
            with self.assertRaisesRegex(owner.Refusal, "PENDING_OBSERVATION_COUNTERS"):
                owner.load(store, state["session_id"])
            path.write_bytes(original)
            self.assertTrue(owner.decision(owner.load(store, state["session_id"]))["state_dependent_decisions_held"])

    def test_dangling_pending_is_refused(self):
        owner = load("composite_pending_alias", PEER / "compaction-audit-pending.py")
        with tempfile.TemporaryDirectory(prefix="composite-pending-alias-") as temp:
            store = Path(temp)
            path = owner.state_path(store, "composite-fixture")
            path.parent.mkdir(parents=True)
            try:
                path.symlink_to(path.parent / "missing")
            except OSError as exc:
                if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Windows symlink privilege unavailable")
                raise
            with self.assertRaises(owner.Refusal):
                owner.load(store, "composite-fixture")
            self.assertTrue(path.is_symlink())

    def test_declared_overlay_rotator_imports_selected_dependency(self):
        transport = load("historical_overlay_transport", ROOT / "scripts/work-graph-continuity-transport.py")
        historical = self.commission03_original14_directory(transport)
        with tempfile.TemporaryDirectory(prefix="composite-overlay-") as temp:
            target = Path(temp)
            for name in ("rotate-canonical-state.py", "canonical_hot_projection.py", "canonical_custody.py", "canonical_rotation_inputs.py"):
                source = historical / name
                shutil.copyfile(source, target / name)
            result = subprocess.run([sys.executable, "-B", str(target / "rotate-canonical-state.py"), "--help"], capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertIn(b"usage:", result.stdout)
            owner = load("retained_overlay_lazy_native_input", target / "rotate-canonical-state.py")
            native = owner.native_inputs_module_v1()
            raw = Path(native.__file__).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                             (27154, "96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489"))
            # The new core dependency remains invalid for the retained peer.
            shutil.copyfile(CORE / "canonical_rotation_inputs.py", target / "canonical_rotation_inputs.py")
            with self.assertRaisesRegex(owner.RotationError, "native input source identity mismatch"):
                owner.native_inputs_module_v1()

    def test_combined_read_closure_is_selected_and_changed_member_refuses(self):
        transport = load("composite_transport", ROOT / "scripts/work-graph-continuity-transport.py")
        names = ("claim-run.sh", "validate-run-root.sh", "claim-run-rotation.py", "rotate-canonical-state.py", "canonical_hot_projection.py", "canonical_custody.py", "canonical_rotation_inputs.py", "read-canonical-pair.py")
        historical = self.commission03_original14_directory(transport)
        rows = tuple((str(historical / name), (historical / name).read_bytes()) for name in names)
        profile = transport._source_profile(rows)
        self.assertEqual(len(profile), 8)
        self.assertIn(profile, transport.ORIGINAL14_SOURCE_PROFILES_V1)
        changed = (*rows[:-1], (rows[-1][0], rows[-1][1] + b"\n"))
        with self.assertRaises(transport.ContinuityTransportError):
            transport._source_profile(changed)

    def test_windows_full_snapshot_budget_is_separate_from_thin_reads(self):
        from types import SimpleNamespace
        transport = load("snapshot_budget_transport", ROOT / "scripts/work-graph-continuity-transport.py")
        self.assertEqual(transport._TIMEOUT, 30)
        owner = SimpleNamespace(_native_module_from_bytes=lambda *a: None,
                                _native_child_environment=lambda route: {})
        class ObservedCall(Exception):
            pass
        with tempfile.TemporaryDirectory(prefix="snapshot-budget-dispatch-") as temporary:
            root = Path(temporary).resolve()
            session = dict(root=root, view=root / "view", scratch=root / "scratch",
                           expected=[], reads=0)
            fake_os = SimpleNamespace(name="nt", pathsep=os.pathsep, devnull=os.devnull)
            for closing in (False, True):
                session["reads"] = int(closing)
                with self.subTest(closing=closing), mock.patch.object(transport, "os", fake_os), \
                        mock.patch.object(transport, "_windows_parent_python_v1", return_value="pinned-python"), \
                        mock.patch.object(transport.subprocess, "run", side_effect=ObservedCall) as dispatch:
                    with self.assertRaises(ObservedCall):
                        transport._call_windows_canonical_snapshot_v1(owner, object(), root, root / "run",
                            ((str(root / "canonical_custody.py"), b"constructed source selector"),), session=session)
                    self.assertEqual(dispatch.call_args.kwargs["timeout"], 60)
                    self.assertEqual(transport._TIMEOUT, 30)
                    request = json.loads(dispatch.call_args.args[0][-1])
                    self.assertEqual(request["verify_only"], closing)


    def test_claim_scope_windows_pair_selects_held_contract_and_refuses_foreign_helpers(self):
        """Exact platform selector only; no Windows API or host observation."""
        self.assert_windows_pair_selects_held_contract('composite-20261206-dg18-claim-scope-v1-core')

    def test_merge_parent_and_combined_windows_pairs_select_held_contract(self):
        """Main's R0007 pair and the merged pair use the same exact selector."""
        for name in ('composite-20261206-r0007-recurrence-input-v1-core',
                     'composite-20261207-dg18-r0007-combined-v1-core'):
            with self.subTest(profile=name):
                self.assert_windows_pair_selects_held_contract(name)

    def assert_windows_pair_selects_held_contract(self, profile_name):
        from types import SimpleNamespace
        transport = load("claim_scope_windows_selector", ROOT / "scripts/work-graph-continuity-transport.py")
        owner = load("claim_scope_windows_receiver", ROOT / "scripts/operational-evidence.py")
        current = transport.SOURCE_PROFILES_V1[profile_name]
        with mock.patch.object(transport, 'os', SimpleNamespace(name='nt')):
            self.assertEqual(transport._platform_source_profile_v1(current),
                             tuple((*row[:3], None) for row in current))
            for index in (0, 1):
                foreign = list(current)
                row = foreign[index]
                foreign[index] = (*row[:2], '0' * 64, row[3])
                foreign = tuple(foreign)
                self.assertFalse(transport._windows_core_profile_v1(foreign))
                self.assertEqual(transport._platform_source_profile_v1(foreign), foreign)
        class HeldBranchSelected(Exception):
            pass
        pair = dict(claim_sha256=current[0][2], validate_sha256=current[1][2])
        with mock.patch.object(owner, 'os', SimpleNamespace(name='nt')), \
                mock.patch.object(owner, '_native_windows_interpreter_identity_v1', side_effect=HeldBranchSelected) as held:
            with self.assertRaises(HeldBranchSelected):
                owner._native_check_continuity_closure_v1(None, Path('/CONSTRUCTED'), Path('/CONSTRUCTED'), pair)
            self.assertEqual(held.call_count, 1)
            for key in pair:
                foreign = dict(pair, **{key: '0' * 64})
                with self.assertRaises(owner.OperationalEvidenceError):
                    owner._native_check_continuity_closure_v1(None, Path('/CONSTRUCTED'), Path('/CONSTRUCTED'), foreign)
            self.assertEqual(held.call_count, 1)

    def test_combined_route_producer_is_source_selected(self):
        peer = ROOT / "source-peers/route-graph/skills/implementaudit/scripts"
        raw = (peer / "route-transaction.py").read_bytes()
        for source in (CORE, peer):
            with self.subTest(source=source), tempfile.TemporaryDirectory(prefix="composite-route-") as temp:
                target = Path(temp)
                shutil.copyfile(source / "compile-work-graph.py", target / "compile-work-graph.py")
                for name in ("route-transaction.py", "route_request_policy.py"):
                    shutil.copyfile(peer / name, target / name)
                graph = load("composite_graph", target / "compile-work-graph.py")
                self.assertEqual(graph._NATIVE_ROUTE_PRODUCER_PROFILES_V1.get(hashlib.sha256(raw).hexdigest()), len(raw))
                module, path, captured = graph._native_route_scope_module_v1()
                self.assertEqual(path, target / "route-transaction.py")
                self.assertEqual(captured, raw)
                self.assertTrue(callable(module.read_current_route_scope_v1))
                current_pair = {name: (len((CORE / name).read_bytes()),
                    hashlib.sha256((CORE / name).read_bytes()).hexdigest())
                    for name in ("claim-run.sh", "claim-run-rotation.py")}
                self.assertIn(current_pair, module._R0039_RETAINED_PREDECESSOR_OWNERS_V1)
                changed_pair = dict(current_pair)
                changed_pair["claim-run.sh"] = (current_pair["claim-run.sh"][0], "0" * 64)
                self.assertNotIn(changed_pair, module._R0039_RETAINED_PREDECESSOR_OWNERS_V1)
                (target / "route-transaction.py").write_bytes(raw + b"\n")
                with self.assertRaisesRegex(graph.WorkGraphError, "source identity changed"):
                    graph._native_route_scope_module_v1()
                (target / "route-transaction.py").write_bytes(raw)
                policy = target / "route_request_policy.py"
                policy.write_bytes(policy.read_bytes() + b"\n")
                with self.assertRaisesRegex(graph.WorkGraphError, "dependency is unavailable or mismatched"):
                    graph._native_route_scope_module_v1()

    def test_both_current_compilers_load_exact_transport_and_refuse_substitution(self):
        peer = ROOT / "source-peers/route-graph/skills/implementaudit/scripts"
        transport = (ROOT / "scripts/work-graph-continuity-transport.py").read_bytes()
        for source in (CORE, peer):
            with self.subTest(source=source), tempfile.TemporaryDirectory(prefix="current-transport-loader-") as temporary:
                target = Path(temporary)
                scripts = target / "skills/implementaudit/scripts"
                shutil.copytree(CORE, scripts, ignore=shutil.ignore_patterns("__pycache__"))
                shutil.copy2(source / "compile-work-graph.py", scripts / "compile-work-graph.py")
                (target / "scripts").mkdir()
                for name in ("operational-evidence.py", "operational_query_policy.py", "work-graph-continuity-transport.py"):
                    shutil.copy2(ROOT / "scripts" / name, target / "scripts" / name)
                graph = load("current_transport_graph", scripts / "compile-work-graph.py")
                owner, _, _ = graph._native_static_owner_module_v1()
                claim, validate = [(scripts / name).read_bytes() for name in ("claim-run.sh", "validate-run-root.sh")]
                adapter, sources, _ = graph._native_six_source_transport_v1(owner, claim, validate)
                self.assertEqual(Path(adapter.__file__), target / "scripts/work-graph-continuity-transport.py")
                self.assertEqual(sources[0][1], claim)
                self.assertEqual(len(sources), 9)
                self.assertEqual(graph._NATIVE_CONTINUITY_TRANSPORT_SHA256, hashlib.sha256(transport).hexdigest())
                self.assertEqual(graph._NATIVE_CONTINUITY_TRANSPORT_BYTES, len(transport))
                # Constructed comparison metadata only: exercise the independent
                # receiver's actual source reads without dispatch/currentness.
                closure = dict(schema="implementaudit.native-continuity-closure.v1",
                    execution=dict(schema="implementaudit.continuity-source-closure.v2",
                        repository=str(target), members=[dict(name=Path(path).name,
                            path=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                            mode=Path(path).stat().st_mode & 0o777, links=1, readonly=True, seals=15)
                            for path, raw in sources],
                        startup=dict(profile="ISOLATED_CPYTHON_V1", isolated=True,
                            no_site=True, dont_write_bytecode=True)),
                    transport=dict(path=str(target / "scripts/work-graph-continuity-transport.py"),
                        bytes=len(transport), sha256=hashlib.sha256(transport).hexdigest(),
                        mode=(target / "scripts/work-graph-continuity-transport.py").stat().st_mode & 0o777))
                if os.name == "nt":
                    execution = closure["execution"]
                    execution["schema"] = "implementaudit.continuity-windows-source-closure.v1"
                    execution["custody"] = "WINDOWS_HELD_FILES_V1"
                    del execution["startup"]
                    execution["interpreter"] = owner._native_windows_interpreter_identity_v1()
                    for member in execution["members"]:
                        del member["readonly"], member["seals"]
                        member["held"] = True
                pair = dict(claim_sha256=hashlib.sha256(claim).hexdigest(),
                            validate_sha256=hashlib.sha256(validate).hexdigest())
                owner._native_check_continuity_closure_v1(closure, target,
                    scripts / "compile-work-graph.py", pair)
                changed_closure = json.loads(json.dumps(closure))
                changed_closure["execution"]["members"][0]["sha256"] = "0" * 64
                with self.assertRaisesRegex(owner.OperationalEvidenceError, "executed closure differs"):
                    owner._native_check_continuity_closure_v1(changed_closure, target,
                        scripts / "compile-work-graph.py", pair)
                marker = target / "UNSELECTED_TRANSPORT_EXECUTED"
                # Keep the selected byte length so this exercises the digest
                # refusal rather than the earlier exact acquisition bound.
                changed = ("from pathlib import Path\nPath(" + repr(str(marker))
                           + ").write_text('unselected')\n").encode()
                changed += b"#" + b" " * (len(transport) - len(changed) - 2) + b"\n"
                self.assertEqual(len(changed), len(transport))
                (target / "scripts/work-graph-continuity-transport.py").write_bytes(changed)
                with self.assertRaisesRegex(graph.WorkGraphError, "native continuity transport source identity changed"):
                    graph._native_six_source_transport_v1(owner, claim, validate)
                self.assertFalse(marker.exists())

    def test_selected_record_owner_pin_refuses_stale_source_before_dispatch(self):
        """Actual digest guard with inert custody/dispatch seams; no native Stop."""
        from types import SimpleNamespace
        stop = load("selected_record_pin_guard", CORE / "host-stop-interlock.py")
        helper = CORE / "validate-run-root.sh"
        raw = helper.read_bytes()
        expected = "cc4fadfd438ce589c32e236b9e640862ab37270017cb5f50588cc557ce311399"
        self.assertEqual(hashlib.sha256(raw).hexdigest(), expected)
        policy = {"bash": "INERT_NO_EXECUTION", "validator_sha256": expected,
                  "binding": {"repository_identity": str(ROOT)},
                  "timeout_seconds": 10, "path": ""}
        # Captured source data only: Windows handle custody is not exercised.
        held = SimpleNamespace(read=mock.Mock(return_value=raw), verify=mock.Mock())
        custody = SimpleNamespace(
            Directory=lambda path: contextlib.nullcontext(path),
            File=lambda *args, **kwargs: contextlib.nullcontext(held))
        timeout = subprocess.CompletedProcess([], 1, "",
            "validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n")
        # One dispatch seam per platform: the contained Windows owner, else run().
        seam = (stop, "windows_owner") if os.name == "nt" else (stop.subprocess, "run")
        with mock.patch.object(*seam, return_value=timeout) as dispatch:
            result = stop.selected_record_verdict(policy, ROOT, helper, custody,
                ROOT / "INERT_RESPONSE.md", "NONTERMINAL_YIELD", None)
        self.assertIs(result, timeout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(dispatch.call_args.kwargs["timeout"], 10)
        held.verify.assert_called_once_with()
        reason = stop.block_reason("INERT_RECEIPT.json", None, result.stderr)
        self.assertIn("OWNER_TIMEOUT", reason)
        self.assertIn("no disposition exists and the record itself was not refused", reason)
        for digest, captured in (("d51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a", raw),
                                 ("9b23638dcc3b9d13c7297068132c68fee8c553b8ab27aab214685f1be29e8ece", raw),
                                 ("06ba1dd6e516348b1248bae502361b1e610c06a19950b9cd03ecdcc25575b562", raw),
                                 ("ee2bb6e5b49d56be8541816d3e906998b0083d8446d56c89667a7213a79acc13", raw),
                                 ("7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad", raw),
                                 ("94f37bf2b237f75b09d92ae7570ad895500c8f1c82723b076629937e82395a7f", raw),
                                 ("360dd2014a4d7050ea21b122bb45401a00b657d7db3a2d33117c5f7a9048846d", raw),
                                 ("baaa6786193cbfe5ad54f932f4893678e8b506bf930c1dd08697ecda1608289a", raw),
                                 ("d6b3c0b268c4b2c0f40f2b718e23a1abf483d79ae8667eb8723b2e3c4b9b781f", raw),
                                 ("abfb621b9683d1e361a662ed43a21cf8841fc9e6496029ea10eb5fa1ad8c9489", raw),
                                 ("e5338b948554aef515f2373950594702cd527c5d9360b0d2589409e7bc9e77e3", raw),
                                 ("14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961", raw),
                                 ("11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f", raw),
                                 (expected, raw[:-1] + (b"X" if raw[-1:] != b"X" else b"Y"))):
            with self.subTest(digest=digest):
                held.read.return_value = captured
                with mock.patch.object(*seam) as dispatch:
                    with self.assertRaisesRegex(stop.InterlockUnavailable, "selected lifecycle owner differs"):
                        stop.selected_record_verdict(policy | {"validator_sha256": digest}, ROOT,
                            helper, custody, ROOT / "INERT_RESPONSE.md", "NONTERMINAL_YIELD", None)
                    dispatch.assert_not_called()

    def test_overlay_retains_lifecycle_record_interface(self):
        result = subprocess.run([shutil.which("bash"), (PEER / "validate-run-root.sh").as_posix(),
                                 "--turn-disposition", "--help"], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"usage:", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
