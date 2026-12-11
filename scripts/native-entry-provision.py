#!/usr/bin/env python3
"""Provision the bounded native health/input entry in one explicit TARGET checkout.

Repository-only operator tool. It never starts Codex, sends a model request,
writes a Git ref or chooses an authority value. Every command is a dry run
unless --execute is given. It only:

* ``base``      runs the EXISTING materializer (scripts/package-contract.py
                --materialize-or-source) that places the reviewed prospective
                owner/loop and their declared peers at their manifest
                ``materialized_path`` in a fresh clean checkout;
* ``producer``  copies the reviewed UNSELECTED producer-role closure (template
                owner, loop, helper and Stage-A launcher) into an explicit
                producer directory outside skills/implementaudit/scripts, because
                owned_stdio_or_start.py:216-218 and bounded_source_owner.py:798
                require helper/loop beside the executing producer template;
* ``stage-a-template``  drafts the Stage-A grant DECISION TEMPLATE: every
                environment-derived fact is read from the existing owners/files;
                the owner-decided fields (owner_decision_locator, operator,
                operation, expires_at_ms, maximum_seconds, model, modelProvider)
                and the initialize params are required inputs with no defaults;
                runner_process is left as an explicit run-time binding. It refuses
                without an owner_decision_locator and never invents one. Before a
                pointer exists it also requires --initial-schema initial-v2 |
                named-initial-v2 (no default; see its --help for the extra wire
                assumptions and durable thread name of named-initial-v2).
                With a managed pointer, --managed-schema v3 | named-v3 selects
                unnamed or explicitly named startup; omission preserves v3.
                A managed choice before a pointer exists is refused.
                --installation-receipt receives the actual vendor installation
                and generates a minimal runtime selection, never a qualification;
                --compatibility-record alternatively supplies that exact v2
                selection and its pinned receipt is independently read;
                --codex-home optionally selects an existing explicit profile;
* ``stage-a-bind``  binds runner_process from the waiting driver's published
                driver-identity.json into that template (the only changed field);
* ``select-stage-a``  fills OR_STAGE_A_GRANT_PIN in that producer launcher from
                an operator-authored grant file;
* ``select-owner``    fills OWNED_STDIO_SELECTION_PIN in the materialized source
                owner from an operator-authored provider selection.
* ``select-typed-compiler`` verifies an explicitly selected source commit and
                compiler variant, then fills this tool's dedicated selection
                slot in the separate target checkout. This pre-start selection
                grants no session, model-turn, publication or native authority.

Native producer templates are compared with SOURCE_MANIFEST.json before and
after writing. Typed compiler selection verifies the exact committed issuer
template and selected compiler blob instead.
A pin slot is filled only from a real file that passes the existing validators
reachable without a live process; full authority validation remains with the
existing owners at run time (owned_stdio_or_start._validate_scope, the claim's
_private_native_input_selection_v1/_verify_selected_release_v2/
_window_entitlement_v2). A correctly shaped JSON file is not its own
authorization: the operator who supplies it owns that decision.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

PRODUCT = Path(__file__).resolve().parents[1]
MANIFEST = PRODUCT / 'source-peers/native-runtime/SOURCE_MANIFEST.json'
OWNER_NAME = 'compaction-source-owner-codex-app.py'
LOOP_NAME = 'owned_stdio_loop.py'
HELPER_NAME = 'bounded_source_owner.py'
RUNNER_NAME = 'owned_stdio_or_start.py'
SCRIPTS = 'skills/implementaudit/scripts'
# Prospective D8 admission-v3 allocation; historical v2 remains frozen.
TYPED_COMPILER_ALLOCATION_BYTES_V3 = 524288
WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'
STAGE_A_SCHEMAS = {
    'implementaudit.or-owned-stdio-stage-a.v2': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.initial-v1': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.named-initial-v1': 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.v3': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.named-v3': 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.initial-v2': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
    'implementaudit.or-owned-stdio-stage-a.named-initial-v2': 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION',
}
MAX_STAGE_A_SECONDS = 600  # The launcher's own bound; never enlarged here.
INITIAL_STAGE_A = 'implementaudit.or-owned-stdio-stage-a.initial-v2'
NAMED_INITIAL_STAGE_A = 'implementaudit.or-owned-stdio-stage-a.named-initial-v2'
POINTER_STAGE_A = 'implementaudit.or-owned-stdio-stage-a.v3'
NAMED_POINTER_STAGE_A = 'implementaudit.or-owned-stdio-stage-a.named-v3'
CURRENT_STAGE_A_SCHEMAS = frozenset((INITIAL_STAGE_A, NAMED_INITIAL_STAGE_A, POINTER_STAGE_A,
                                   NAMED_POINTER_STAGE_A))
POINTER_STAGE_A_SCHEMAS = frozenset(('implementaudit.or-owned-stdio-stage-a.v2', POINTER_STAGE_A,
                                   NAMED_POINTER_STAGE_A))
# Historical records retain their field sets. New templates use the successor forms and an explicit
# runtime selection. Before a pointer exists there is still NO default: the named form adds wire
# assumptions and a durable host-side name (review 5 n-D).
INITIAL_SCHEMA_CHOICES = {'named-initial-v2': NAMED_INITIAL_STAGE_A, 'initial-v2': INITIAL_STAGE_A}
MANAGED_SCHEMA_CHOICES = {'v3': POINTER_STAGE_A, 'named-v3': NAMED_POINTER_STAGE_A}
MAX_COMPATIBILITY_BYTES = 32768  # Canonical ASCII record, excluding any trailing LF.
MAX_INSTALLATION_RECEIPT_BYTES = 64 * 1024
# Owner-decided grant fields: required inputs, never defaulted or derived (spec A.1).
OWNER_DECISION_FIELDS = ('owner_decision_locator', 'operator', 'operation', 'expires_at_ms', 'maximum_seconds',
                         'model', 'modelProvider')
RUN_TIME_BINDING = {'bind_at_run_time': 'driver-identity.json#driver_process'}  # Not a process identity.
MAX_BINARY_BYTES = 512 * 1024 * 1024  # The launcher's image bound (owned_stdio_or_start.py:203).
TOKENIZER_BYTES = 1681126  # rotate-canonical-state.py encoding bound; digest checked by its owner.
TYPED_COMPILER_SELECTION_PIN = None


class ProvisionRefusal(RuntimeError):
    pass


def require(condition, reason):
    if not condition:
        raise ProvisionRefusal(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def descriptor(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'DUPLICATE_JSON_FIELD')
        result[key] = value
    return result


def reject_nonfinite_json(value):
    raise ProvisionRefusal('NONFINITE_JSON_NUMBER')


def finite_json_float(value):
    result = float(value)
    require(math.isfinite(result), 'NONFINITE_JSON_NUMBER')
    return result


def read_json(path, maximum):
    raw = read_regular(path, maximum)
    return decode_json(raw, path), raw


def decode_json(raw, path):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                          parse_constant=reject_nonfinite_json, parse_float=finite_json_float)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ProvisionRefusal('OPERATOR_OBJECT_NOT_JSON:' + Path(path).name) from exc


def read_regular(path, maximum):
    path = Path(path)
    require(path.is_absolute(), 'PATH_NOT_ABSOLUTE:' + str(path))
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise ProvisionRefusal('REQUIRED_FILE_ABSENT:' + str(path)) from None
    require(stat.S_ISREG(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400
            and Path(os.path.realpath(path)) == path, 'FILE_ALIASED_OR_NOT_REGULAR:' + str(path))
    require(0 < info.st_size <= maximum, 'FILE_SIZE_OUTSIDE_BOUND:' + str(path))
    raw = path.read_bytes()
    require(len(raw) == info.st_size, 'FILE_CHANGED_DURING_READ:' + str(path))
    return raw


def manifest_rows():
    """Exact reviewed bytes for the four producer-role members and the materialized owner."""
    manifest = json.loads(MANIFEST.read_bytes(), object_pairs_hook=unique)
    require(manifest.get('schema') == 'implementaudit.repository-source-peer-manifest.v1', 'MANIFEST_SCHEMA')
    rows = {}
    for row in manifest['prospective_or_files']:
        rows[Path(row['path']).name] = row
    caller = manifest['prospective_or_unselected_caller']
    require(caller.get('state') == 'UNSELECTED_SOURCE_ONLY', 'LAUNCHER_STATE_CHANGED')
    rows[RUNNER_NAME] = caller
    helper = [row for row in manifest['files'] if row['path'].endswith('/' + HELPER_NAME)]
    require(len(helper) == 1 and helper[0]['materialized_path'] == SCRIPTS + '/' + HELPER_NAME, 'HELPER_ROW')
    rows[HELPER_NAME] = helper[0]
    require(set(rows) == {OWNER_NAME, LOOP_NAME, HELPER_NAME, RUNNER_NAME}, 'MANIFEST_PRODUCER_POPULATION')
    result = {}
    for name, row in rows.items():
        raw = (PRODUCT / row['path']).read_bytes()
        require(descriptor(raw) == {'bytes': row['bytes'], 'sha256': row['sha256']},
                'PRODUCT_SOURCE_DIFFERS_FROM_MANIFEST:' + name)
        result[name] = dict(row, raw=raw)
    return result


def slot_span(raw, name):
    """Locate the one module-level literal assignment exactly as the existing owners do."""
    slots = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    require(len(slots) == 1, 'PIN_SLOT_NOT_SINGULAR:' + name)
    value = slots[0]
    lines = raw.splitlines(keepends=True)
    start = sum(map(len, lines[:value.lineno - 1])) + value.col_offset
    end = sum(map(len, lines[:value.end_lineno - 1])) + value.end_col_offset
    return ast.literal_eval(value), start, end


def normalized(raw, name):
    pin, start, end = slot_span(raw, name)
    return pin, raw[:start] + b'None' + raw[end:]


def with_pin(raw, name, pin):
    current, start, end = slot_span(raw, name)
    require(current is None, 'PIN_ALREADY_SELECTED_REPROVISION_REFUSED:' + name)
    return raw[:start] + repr(pin).encode('ascii') + raw[end:]


def pin_of(path, raw):
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}


def exclusive_write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(read_regular(path, len(raw)) == raw, 'READBACK_DIFFERS:' + path.name)


def replace_slot(path, raw_before, raw_after):
    """Replace a template whose bytes were just verified; refuse concurrent change."""
    temporary = path.with_name('.' + path.name + '.provision')
    exclusive_write(temporary, raw_after)
    try:
        require(read_regular(path, 512 * 1024) == raw_before, 'TEMPLATE_CHANGED_BEFORE_SELECTION:' + path.name)
        os.replace(temporary, path)
    except BaseException:
        if temporary.exists():
            temporary.unlink()
        raise
    require(read_regular(path, 512 * 1024) == raw_after, 'SELECTION_READBACK_DIFFERS:' + path.name)


def load_from_bytes(name, path, raw):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
    return module


def target_root(value):
    target = Path(value)
    require(target.is_absolute() and target.exists(), 'TARGET_ABSENT_OR_RELATIVE')  # Not a traceback.
    require(target.resolve(strict=True) == target and target.is_dir(), 'TARGET_ALIAS')
    require(target != PRODUCT and PRODUCT not in target.parents, 'TARGET_MUST_BE_SEPARATE_CHECKOUT')
    return target


# --------------------------------------------------------------------------- base

def command_base(options):
    target = target_root(options.target)
    command = [sys.executable, '-B', str(PRODUCT / 'scripts/package-contract.py'), '--repo-root', str(PRODUCT),
               '--materialize-or-source', str(target)]
    plan = {'action': 'BASE_MATERIALIZATION', 'existing_owner_command': command, 'target': str(target)}
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    require(result.returncode == 0, 'EXISTING_MATERIALIZER_REFUSED:' + result.stderr.strip()[-400:])
    rows = manifest_rows()
    for name in (OWNER_NAME, LOOP_NAME):
        raw = read_regular(target / SCRIPTS / name, 512 * 1024)
        require(raw == rows[name]['raw'], 'MATERIALIZED_TEMPLATE_DIFFERS:' + name)
    claim = read_regular(target / SCRIPTS / 'claim-run-rotation.py', 512 * 1024)
    require(("_NATIVE_WINDOW_TEMPLATE_SHA256 = '" + rows[OWNER_NAME]['sha256'] + "'").encode() in claim,
            'TARGET_CLAIM_DOES_NOT_ADMIT_THIS_WINDOW_TEMPLATE')
    return dict(plan, status='MATERIALIZED_UNSELECTED', stdout=result.stdout.strip())


# ----------------------------------------------------------------------- producer

def producer_root(target, value):
    root = Path(value)
    require(root.is_absolute() and Path(os.path.realpath(root)) == root, 'PRODUCER_ROOT_ALIAS')
    require(root != target / SCRIPTS and (target / SCRIPTS) not in root.parents
            and root not in (target / SCRIPTS).parents, 'PRODUCER_ROOT_MUST_NOT_OVERLAP_SELECTED_OWNER')
    require(root != PRODUCT and PRODUCT not in root.parents and root not in PRODUCT.parents,
            'PRODUCER_ROOT_MUST_BE_OUTSIDE_PRODUCT_CHECKOUT')
    return root


def target_claim(target):
    """Target claim bytes, executed only when identical to the reviewed product claim."""
    path = target / SCRIPTS / 'claim-run-rotation.py'
    raw = read_regular(path, 512 * 1024)
    require(raw == (PRODUCT / SCRIPTS / 'claim-run-rotation.py').read_bytes(), 'TARGET_CLAIM_DIFFERS_FROM_PRODUCT')
    return path, raw


def tokenizer_beside(selection_path):
    """Regular, unaliased tokenizer file of the exact encoding size; its digest is checked by its owner."""
    path = selection_path.with_name('cl100k_base.tiktoken')
    try:
        raw = read_regular(path, TOKENIZER_BYTES)
    except ProvisionRefusal as exc:
        raise ProvisionRefusal('TOKENIZER_BESIDE_SELECTION_ABSENT_OR_ALIASED') from exc
    require(len(raw) == TOKENIZER_BYTES, 'TOKENIZER_BESIDE_SELECTION_SIZE')
    return path


def committed_source_git(root, *args):
    """Bootstrap the existing Git boundary before any selected CLAIM code runs."""
    choices = ((r'C:\Program Files\Git\ucrt64\bin\git.exe',
                r'C:\Program Files\Git\mingw64\bin\git.exe',
                r'C:\Program Files\Git\cmd\git.exe', r'C:\Program Files\Git\bin\git.exe')
               if os.name == 'nt' else ('/usr/bin/git', '/usr/local/bin/git'))
    executable = next((p for p in choices if Path(p).is_file() and not Path(p).is_symlink()), None)
    require(executable is not None, 'FIXED_GIT_UNAVAILABLE')
    environment = {'PATH': os.pathsep.join((str(Path(executable).parent), '/usr/bin', '/bin')),
                   'LC_ALL': 'C', 'LANG': 'C', 'GIT_CONFIG_NOSYSTEM': '1',
                   'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_TERMINAL_PROMPT': '0'}
    if os.name == 'nt':
        environment.update(SystemRoot=r'C:\Windows', WINDIR=r'C:\Windows',
                           PATH=str(Path(executable).parent) + os.pathsep + r'C:\Windows\System32',
                           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='core.longpaths', GIT_CONFIG_VALUE_0='true')
    result = subprocess.run([executable, '--no-replace-objects', '-C', str(root), '-c',
                             'core.hooksPath=' + os.devnull, *args], env=environment,
                            capture_output=True, timeout=30, check=False)
    require(result.returncode == 0, 'COMMITTED_SOURCE_GIT_REFUSED:' + args[0])
    return result.stdout


def command_select_typed_compiler(options):
    try:
        return _select_typed_compiler(options)
    except ProvisionRefusal:
        raise
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, SyntaxError,
            subprocess.SubprocessError) as exc:
        raise ProvisionRefusal('TYPED_COMPILER_SELECTION_REFUSED:' + str(exc)) from exc


def _select_typed_compiler(options):
    """Existing pre-start owner; committed source checks mirror the materializer.

    The provisioned literal, not a caller environment or the candidate compiler,
    selects this record. Source/target are independently prepared owner domains.
    Never run this writer with the untrusted compiler caller's authority.
    """
    target = target_root(options.target)
    commit = options.source_commit
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'SOURCE_COMMIT_REQUIRED')
    require(options.variant in ('canonical', 'route-materialized'), 'COMPILER_VARIANT_REQUIRED')
    locator = options.owner_decision_locator
    require(type(locator) is str and 0 < len(locator) <= 2048 and
            all(ord(c) >= 32 and ord(c) != 127 for c in locator), 'OWNER_DECISION_LOCATOR_REQUIRED')
    # Prove the selected committed core before executing it. Matching dirty
    # source and target worktrees must not run private code first and refuse later.
    git = lambda root, *args: committed_source_git(root, *args).decode().strip()
    require(git(PRODUCT, 'rev-parse', commit + '^{commit}') == commit, 'SOURCE_COMMIT_DIFFERS')
    require(git(PRODUCT, 'rev-parse', 'HEAD') == commit, 'SOURCE_HEAD_DIFFERS')
    tree = git(PRODUCT, 'rev-parse', commit + '^{tree}')
    require(git(target, 'rev-parse', 'HEAD') == commit and
            git(target, 'rev-parse', commit + '^{tree}') == tree, 'TARGET_SOURCE_IDENTITY_DIFFERS')

    def committed(relative, maximum):
        rows = git(PRODUCT, 'ls-tree', commit, '--', relative).splitlines()
        require(len(rows) == 1 and '\t' in rows[0], 'COMMITTED_MEMBER_ABSENT:' + relative)
        meta, member = rows[0].split('\t', 1)
        mode, kind, oid = meta.split()
        require(member == relative and mode in ('100644', '100755') and kind == 'blob',
                'COMMITTED_MEMBER_MODE:' + relative)
        require(0 < int(git(PRODUCT, 'cat-file', '-s', oid)) <= maximum, 'COMMITTED_MEMBER_BOUND:' + relative)
        raw = committed_source_git(PRODUCT, 'cat-file', 'blob', oid)
        require(0 < len(raw) <= maximum, 'COMMITTED_MEMBER_BOUND:' + relative)
        require(hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == oid,
                'COMMITTED_MEMBER_READBACK:' + relative)
        return raw, oid, mode

    issuer_path = 'scripts/native-entry-provision.py'
    template, _, _ = committed(issuer_path, 512 * 1024)
    require(read_regular(PRODUCT / issuer_path, 512 * 1024) == template and
            normalized(template, 'TYPED_COMPILER_SELECTION_PIN')[0] is None,
            'ISSUER_DIFFERS_FROM_UNSELECTED_COMMIT')
    # Core admission is never derived from dirty source/target implementation.
    for name in ('claim-run-rotation.py', 'canonical_typed_pair.py'):
        body, _, _ = committed(SCRIPTS + '/' + name, 512 * 1024)
        require(read_regular(PRODUCT / SCRIPTS / name, 512 * 1024) == body and
                read_regular(target / SCRIPTS / name, 512 * 1024) == body,
                'TARGET_CORE_DIFFERS_FROM_COMMIT:' + name)
        if name == 'claim-run-rotation.py':
            claim_raw = body
    claim = load_from_bytes('_provision_compiler_claim', target / SCRIPTS / 'claim-run-rotation.py', claim_raw)
    require(digest(template) == claim._TYPED_PROVISIONER_TEMPLATE_SHA256 and
            len(template) == claim._TYPED_PROVISIONER_TEMPLATE_BYTES, 'CLAIM_ISSUER_TEMPLATE_DIFFERS')
    source_path = SCRIPTS + '/compile-work-graph.py'
    manifest = None
    if options.variant == 'route-materialized':
        manifest_path = 'source-peers/route-graph/SOURCE_MANIFEST.json'
        manifest_raw, manifest_oid, _ = committed(manifest_path, 256 * 1024)
        value = json.loads(manifest_raw, object_pairs_hook=unique)
        require(type(value) is dict and value.get('schema') == 'implementaudit.repository-source-peer-manifest.v1'
                and type(value.get('files')) is list and all(type(row) is dict for row in value['files']),
                'MANIFEST_SCHEMA')
        rows = [row for row in value['files'] if row.get('materialized_path') == source_path]
        require(len(rows) == 1 and rows[0].get('path') == 'source-peers/route-graph/' + source_path,
                'COMPILER_MANIFEST_ROW_NOT_UNIQUE')
        source_path = rows[0]['path']
        manifest = dict(path=manifest_path, blob_oid=manifest_oid, **descriptor(manifest_raw))
    body, oid, mode = committed(source_path, TYPED_COMPILER_ALLOCATION_BYTES_V3)
    if manifest is not None:
        require((len(body), digest(body), mode) == (rows[0]['bytes'], rows[0]['sha256'], rows[0]['mode']),
                'COMMITTED_COMPILER_DIFFERS_FROM_MANIFEST')
    require(read_regular(target / SCRIPTS / 'compile-work-graph.py', TYPED_COMPILER_ALLOCATION_BYTES_V3) == body,
            'TARGET_COMPILER_DIFFERS_FROM_SELECTED_VARIANT')
    owner = target / issuer_path
    before = read_regular(owner, 512 * 1024)
    require(before == template, 'TARGET_ISSUER_NOT_UNSELECTED_TEMPLATE')
    output = Path(options.out or '')
    require(output.is_absolute() and len(str(output)) <= 2048 and
            all(ord(c) >= 32 and ord(c) != 127 for c in str(output)) and
            output.name == 'typed-compiler-admission.json' and
            output.parent.resolve(strict=True) == output.parent and
            not output.is_relative_to(target / '.IMPLEMENTAUDIT/runs'), 'ADMISSION_OUTPUT_PATH')
    record = dict(schema='implementaudit.typed-compiler-admission.v3', target_repo=str(target),
                  source_commit=commit, source_tree=tree, variant=options.variant,
                  source_path=source_path, source_blob=oid, source_mode=mode,
                  materialized_path=SCRIPTS + '/compile-work-graph.py', manifest=manifest,
                  owner_decision_locator=locator,
                  issuer=dict(path=issuer_path, **descriptor(template)), **descriptor(body))
    # Same canonical encoding and shape validation as the consuming CLAIM.
    claim._check_typed_compiler_admission(record)
    raw = claim.canonical(record)
    require(len(raw) <= 8192, 'ADMISSION_RECORD_BOUND')
    pin = pin_of(output, raw)
    after = with_pin(before, 'TYPED_COMPILER_SELECTION_PIN', pin)
    plan = dict(action='SELECT_TYPED_COMPILER', selection=record, admission_pin=pin,
                owner_after=descriptor(after), authority_ceiling='SOURCE_SELECTION_ONLY')
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    exclusive_write(output, raw)
    replace_slot(owner, before, after)
    require(normalized(read_regular(owner, 512 * 1024), 'TYPED_COMPILER_SELECTION_PIN') == (pin, template),
            'COMPILER_SELECTION_READBACK_DIFFERS')
    return dict(plan, status='TYPED_COMPILER_SELECTED')


def command_producer(options):
    target = target_root(options.target)
    root = producer_root(target, options.producer_root)
    rows = manifest_rows()
    plan = {'action': 'PRODUCER_ROLE_MATERIALIZATION', 'producer_root': str(root),
            'members': {name: {'from': row['path'], 'bytes': row['bytes'], 'sha256': row['sha256']}
                        for name, row in sorted(rows.items())}}
    for name in (OWNER_NAME,):
        require(normalized(rows[name]['raw'], 'OWNED_STDIO_SELECTION_PIN')[0] is None, 'TEMPLATE_HAS_SELECTION')
    require(normalized(rows[RUNNER_NAME]['raw'], 'OR_STAGE_A_GRANT_PIN')[0] is None, 'TEMPLATE_HAS_GRANT')
    if root.exists():
        require(root.is_dir() and not any(root.iterdir()), 'PRODUCER_ROOT_NOT_EMPTY')
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    if not root.exists():
        root.mkdir(parents=True, exist_ok=False)  # A concurrent creator makes this refuse.
    for name, row in sorted(rows.items()):
        exclusive_write(root / name, row['raw'])
    require(sorted(p.name for p in root.iterdir()) == sorted(rows), 'PRODUCER_ROOT_POPULATION_CHANGED')
    return dict(plan, status='PRODUCER_ROLE_UNSELECTED',
                pins={name: pin_of(root / name, row['raw']) for name, row in sorted(rows.items())})


# ------------------------------------------------------------------ select-stage-a

def _live_identity(claim, value):
    require(type(value) is dict and set(value) == {'pid', 'creation_filetime', 'image'}
            and type(value['pid']) is int and value['pid'] > 0
            and type(value['creation_filetime']) is int and value['creation_filetime'] > 0
            and type(value['image']) is str and Path(value['image']).is_absolute(), 'RUNNER_PROCESS_SHAPE')
    if os.name == 'nt' and claim is not None:
        try:
            actual = claim.native_process_identity_v1(value['pid'])
        except Exception as exc:  # The existing owner reports absence as an error.
            raise ProvisionRefusal('RUNNER_PROCESS_NOT_LIVE') from exc
        require(actual == value, 'RUNNER_PROCESS_IDENTITY_DIFFERS')


def command_select_stage_a(options):
    target = target_root(options.target)
    root = producer_root(target, options.producer_root)
    rows = manifest_rows()
    runner = root / RUNNER_NAME
    before = read_regular(runner, 128 * 1024)
    current, template = normalized(before, 'OR_STAGE_A_GRANT_PIN')
    require(current is None, 'STAGE_A_ALREADY_SELECTED_REPROVISION_REFUSED')
    require(template == rows[RUNNER_NAME]['raw'], 'RUNNER_DIFFERS_FROM_REVIEWED_TEMPLATE')
    require(options.grant is not None, 'STAGE_A_GRANT_ABSENT')
    grant_path = Path(options.grant)
    grant, grant_raw = read_json(grant_path, 64 * 1024)
    fields = {'schema', 'operation', 'effect', 'owner_decision_locator', 'operator', 'runner_process',
              'runner_template', 'subject', 'candidate', 'tree', 'expected_old', 'receipt_token', 'binary',
              'profile', 'profile_config', 'producer_pins', 'initialize', 'thread_start', 'expires_at_ms',
              'maximum_seconds'}
    schema = grant.get('schema') if type(grant) is dict else None
    require(schema in STAGE_A_SCHEMAS, 'STAGE_A_SCHEMA')
    if schema not in POINTER_STAGE_A_SCHEMAS:
        fields.add('initial_guard_sha256')
    if schema in CURRENT_STAGE_A_SCHEMAS:
        fields.add('native_compatibility')
    require(set(grant) == fields and grant['effect'] == STAGE_A_SCHEMAS[schema]
            and type(grant['maximum_seconds']) is int and 0 < grant['maximum_seconds'] <= MAX_STAGE_A_SECONDS
            and type(grant['expires_at_ms']) is int
            and type(grant['operation']) is str and re.fullmatch('[A-Za-z0-9-]{1,80}', grant['operation'])
            and all(type(grant[k]) is str and grant[k] for k in ('owner_decision_locator', 'operator')),
            'STAGE_A_GRANT_SCOPE')
    require(grant['runner_template'] == descriptor(template), 'STAGE_A_RUNNER_TEMPLATE_DIFFERS')
    expected = {'source_owner': root / OWNER_NAME, 'helper': root / HELPER_NAME, 'loop': root / LOOP_NAME,
                'claim': target / SCRIPTS / 'claim-run-rotation.py'}
    pins = grant['producer_pins']
    require(type(pins) is dict and set(pins) == set(expected), 'STAGE_A_PRODUCER_POPULATION')
    for name, path in expected.items():
        raw = read_regular(path, 512 * 1024)
        require(pins[name] == pin_of(path, raw), 'STAGE_A_PRODUCER_PIN_DIFFERS:' + name)
    for name in (OWNER_NAME, LOOP_NAME, HELPER_NAME):
        require(read_regular(root / name, 512 * 1024) == rows[name]['raw'], 'PRODUCER_MEMBER_CHANGED:' + name)
    claim = None
    if schema in CURRENT_STAGE_A_SCHEMAS or os.name == 'nt':
        claim_path, claim_raw = target_claim(target)
        claim = load_from_bytes('_provision_claim_identity', claim_path, claim_raw)
    if schema in CURRENT_STAGE_A_SCHEMAS:
        validate_stage_a_compatibility_v1(root, grant['binary'], grant['native_compatibility'],
                                        rows=rows, claim=claim)
    thread = grant['thread_start']
    require(type(thread) is dict and thread.get('sandbox') == 'read-only' and thread.get('approvalPolicy') == 'never'
            and thread.get('experimentalRawEvents') is True and thread.get('cwd') == str(target), 'STAGE_A_RPC_SCOPE')
    _live_identity(claim, grant['runner_process'])
    pin = pin_of(grant_path, grant_raw)
    after = with_pin(before, 'OR_STAGE_A_GRANT_PIN', pin)
    selected, renormalized = normalized(after, 'OR_STAGE_A_GRANT_PIN')
    require(selected == pin and renormalized == template, 'STAGE_A_SELECTION_NOT_REVERSIBLE')
    plan = {'action': 'SELECT_STAGE_A_GRANT', 'runner': str(runner), 'grant_pin': pin,
            'runner_after': descriptor(after), 'runner_template': descriptor(template),
            'authority_note': 'grant is operator-authored; launcher _validate_scope re-validates at run time'}
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    replace_slot(runner, before, after)
    return dict(plan, status='STAGE_A_GRANT_SELECTED', capture_producer_pin=pin_of(runner, after))


# ------------------------------------------------------- stage-a-template / bind

def canonical(value):
    """The claim's canonical JSON (claim-run-rotation.py:168); the launcher decodes only these bytes."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def canonical_compatibility_v1(value):
    """Bound the selected record's wire identity; semantic validation stays with the pinned CSO."""
    try:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                         allow_nan=False).encode('ascii')
    except (TypeError, ValueError, RecursionError) as exc:
        raise ProvisionRefusal('NATIVE_COMPATIBILITY_JSON') from exc
    require(0 < len(raw) <= MAX_COMPATIBILITY_BYTES, 'NATIVE_COMPATIBILITY_BOUND')
    return raw


def read_compatibility_record_v1(value):
    require(type(value) is str and value, 'NATIVE_COMPATIBILITY_RECORD_ABSENT')
    # Allow bounded presentation whitespace; the selected object's canonical bytes remain <= 32768.
    record, _ = read_json(Path(value), 64 * 1024)
    canonical_compatibility_v1(record)
    return record


def stage_a_compatibility_owner_v1(root, *, rows=None):
    """Load the existing pure owner from the exact manifest-checked materialized source."""
    rows = manifest_rows() if rows is None else rows
    path = root / OWNER_NAME
    raw = read_regular(path, 512 * 1024)
    require(raw == rows[OWNER_NAME]['raw'], 'PRODUCER_MEMBER_CHANGED:' + OWNER_NAME)
    source = load_from_bytes('_provision_compatibility_owner', path, raw)
    require(callable(getattr(source, 'require_owned_stdio_release_v1', None)),
            'NATIVE_COMPATIBILITY_VALIDATOR_ABSENT')
    require(callable(getattr(source, 'require_owned_stdio_installation_receipt_v1', None)),
            'NATIVE_INSTALLATION_RECEIPT_VALIDATOR_ABSENT')
    return source


def read_installation_receipt_v1(value, binary, claim, source, *, expected_pin=None, artifact=None):
    """Receive exact existing installation bytes under the existing CLAIM file-custody owner.

    This binds a selected operator receipt, not the truth or entitlement of its provenance.
    The live launcher must independently retain the selected pin for its own operation.
    """
    require(type(value) is str and value, 'INSTALLATION_RECEIPT_PATH_ABSENT')
    path = Path(value)
    require(path.is_absolute() and str(path) == value and Path(os.path.realpath(path)) == path,
            'INSTALLATION_RECEIPT_PATH_ALIASED_OR_RELATIVE')
    require(callable(getattr(claim, 'PinnedFile', None))
            and callable(getattr(claim, 'native_held_image_sha256_v1', None)),
            'INSTALLATION_RECEIPT_CUSTODY_OWNER_ABSENT')
    require(type(binary) is dict and set(binary) == {'path', 'bytes', 'sha256'}
            and type(binary['path']) is str, 'INSTALLATION_IMAGE_PIN_SHAPE')
    image = Path(binary['path'])
    require(image.is_absolute() and str(image) == binary['path'] and Path(os.path.realpath(image)) == image,
            'INSTALLATION_IMAGE_PATH_ALIASED_OR_RELATIVE')
    try:
        with contextlib.ExitStack() as stack:
            image_held = stack.enter_context(claim.PinnedFile(image, max_bytes=MAX_BINARY_BYTES))
            fd = image_held.native.fd if image_held.native is not None else image_held.fd
            measured = {'path': str(image), 'bytes': os.fstat(fd).st_size,
                        'sha256': claim.native_held_image_sha256_v1(image_held)}
            require(measured == binary, 'INSTALLATION_IMAGE_PIN_DIFFERS')
            held = stack.enter_context(claim.PinnedFile(path, max_bytes=MAX_INSTALLATION_RECEIPT_BYTES))
            raw = held.read()
            require(0 < len(raw) <= MAX_INSTALLATION_RECEIPT_BYTES, 'INSTALLATION_RECEIPT_BOUND')
            receipt = decode_json(raw, path)
            pin = pin_of(path, raw)
            require(expected_pin is None or pin == expected_pin, 'INSTALLATION_RECEIPT_PIN_DIFFERS')
            require(type(receipt) is dict, 'INSTALLATION_RECEIPT_NOT_OBJECT')
            canonical_raw = json.dumps(receipt, sort_keys=True, separators=(',', ':'),
                                       ensure_ascii=True, allow_nan=False).encode('ascii')
            require(len(canonical_raw) <= MAX_INSTALLATION_RECEIPT_BYTES, 'INSTALLATION_RECEIPT_BOUND')
            try:
                source.require_owned_stdio_installation_receipt_v1(
                    receipt.get('artifact') if artifact is None else artifact, receipt)
                actual_artifact = receipt['artifact']
                require(all(actual_artifact[key] == measured[key] for key in ('bytes', 'sha256')),
                        'INSTALLATION_RECEIPT_IMAGE_DIFFERS')
            except ValueError as exc:
                raise ProvisionRefusal('INSTALLATION_RECEIPT_REFUSED_BY_EXISTING_OWNER:' + str(exc)) from exc
            return receipt, pin
    except ProvisionRefusal:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise ProvisionRefusal('INSTALLATION_RECEIPT_CUSTODY_REFUSED:' + type(exc).__name__) from exc


def validate_stage_a_compatibility_v1(root, binary, record, *, rows=None, claim=None, source=None):
    """Check the pure v2 selection, then receive its actual pinned installation receipt."""
    canonical_compatibility_v1(record)
    require(type(record) is dict and record.get('schema') == 'implementaudit.codex-owned-stdio-compatibility.v2',
            'NATIVE_COMPATIBILITY_CURRENT_V2_REQUIRED')
    source = stage_a_compatibility_owner_v1(root, rows=rows) if source is None else source
    try:
        release = source.require_owned_stdio_release_v1(binary, record, purpose='startup')
    except ValueError as exc:
        raise ProvisionRefusal('NATIVE_COMPATIBILITY_REFUSED_BY_EXISTING_OWNER:' + str(exc)) from exc
    pin = record['origin']['receipt']
    read_installation_receipt_v1(pin['path'], binary, claim, source,
                                 expected_pin=pin, artifact=record['artifact'])
    return release


def stage_a_compatibility_input_v2(options):
    """Select one receiving input only after the caller has validated all owner decisions."""
    installation = getattr(options, 'installation_receipt', None)
    compatibility = getattr(options, 'compatibility_record', None)
    require(installation is not None or compatibility is not None, 'NATIVE_COMPATIBILITY_INPUT_ABSENT')
    require(installation is None or compatibility is None, 'NATIVE_COMPATIBILITY_INPUT_AMBIGUOUS')
    if installation is not None:
        require(type(installation) is str and installation, 'INSTALLATION_RECEIPT_PATH_ABSENT')
        return installation, None
    return None, read_compatibility_record_v1(compatibility)


def generate_stage_a_compatibility_v2(root, binary, receipt_path, claim):
    """Generate only the declared runtime-check selection from an actual image-bound receipt."""
    source = stage_a_compatibility_owner_v1(root)
    require(callable(getattr(source, 'owned_stdio_runtime_selection_v2', None)),
            'NATIVE_COMPATIBILITY_BUILDER_ABSENT')
    receipt, pin = read_installation_receipt_v1(receipt_path, binary, claim, source)
    try:
        record = source.owned_stdio_runtime_selection_v2(receipt['artifact'], pin)
        source.require_owned_stdio_release_v1(binary, record, purpose='startup')
    except ValueError as exc:
        raise ProvisionRefusal('NATIVE_COMPATIBILITY_REFUSED_BY_EXISTING_OWNER:' + str(exc)) from exc
    canonical_compatibility_v1(record)
    return record


def stage_a_owner_decisions_v1(options, *, now_ms):
    """Owner-decided fields, validated BEFORE any environment read. Nothing is defaulted or derived."""
    locator = getattr(options, 'owner_decision_locator', None)
    require(type(locator) is str and locator and locator.strip() == locator, 'OWNER_DECISION_LOCATOR_ABSENT')
    sources = {'owner_decision_locator': locator, 'operator': getattr(options, 'operator', None),
               'operation': getattr(options, 'operation', None),
               'expires_at_ms': getattr(options, 'expires_at_ms', None),
               'maximum_seconds': getattr(options, 'maximum_seconds', None),
               'model': getattr(options, 'model', None), 'modelProvider': getattr(options, 'model_provider', None)}
    require(tuple(sources) == OWNER_DECISION_FIELDS, 'OWNER_DECISION_FIELD_SET')
    for name, value in sources.items():
        require(value is not None and value != '', 'OWNER_DECISION_FIELD_ABSENT:' + name)
    for name in ('operator', 'model', 'modelProvider'):
        require(type(sources[name]) is str and sources[name].strip() == sources[name], 'OWNER_DECISION_FIELD:' + name)
    require(type(sources['operation']) is str and re.fullmatch('[A-Za-z0-9-]{1,80}', sources['operation']),
            'OWNER_DECISION_FIELD:operation')
    require(type(sources['maximum_seconds']) is int and 0 < sources['maximum_seconds'] <= MAX_STAGE_A_SECONDS,
            'OWNER_DECISION_FIELD:maximum_seconds')
    require(type(sources['expires_at_ms']) is int and sources['expires_at_ms'] > now_ms,
            'OWNER_DECISION_FIELD:expires_at_ms')
    raw = getattr(options, 'initialize_json', None)
    require(type(raw) is str and raw, 'INITIALIZE_PARAMS_ABSENT')
    try:
        initialize = json.loads(raw, object_pairs_hook=unique, parse_constant=reject_nonfinite_json,
                                parse_float=finite_json_float)
    except (ValueError, RecursionError) as exc:
        raise ProvisionRefusal('INITIALIZE_PARAMS_NOT_JSON') from exc
    require(type(initialize) is dict, 'INITIALIZE_PARAMS_NOT_OBJECT')
    return sources, initialize


def binary_pin(value):
    """{path, bytes, sha256} of the image file, streamed; the binary is never executed."""
    require(type(value) is str and value, 'BINARY_PATH_ABSENT')
    path = Path(value)
    require(path.is_absolute() and path.exists() and path.resolve(strict=True) == path, 'BINARY_ALIAS_OR_ABSENT')
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400
            and 0 < info.st_size <= MAX_BINARY_BYTES, 'BINARY_NOT_REGULAR_OR_BOUND')
    hasher, count = hashlib.sha256(), 0
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            hasher.update(chunk)
            count += len(chunk)
    require(count == info.st_size == path.stat().st_size, 'BINARY_CHANGED_DURING_HASH')
    return {'path': str(path), 'bytes': count, 'sha256': hasher.hexdigest()}


def stage_a_initial_schema_v1(choice):
    """The operator's pre-pointer schema choice, or None when none was given; never a platform default."""
    if choice is None:
        return None
    require(choice in INITIAL_SCHEMA_CHOICES, 'STAGE_A_INITIAL_SCHEMA')
    return INITIAL_SCHEMA_CHOICES[choice]


def stage_a_managed_schema_v1(choice):
    """The explicit managed startup effect; omission retains the unnamed v3 default."""
    if choice is None:
        return None
    require(choice in MANAGED_SCHEMA_CHOICES, 'STAGE_A_MANAGED_SCHEMA')
    return MANAGED_SCHEMA_CHOICES[choice]


def stage_a_schema_for_state_v1(observed, initial_schema, managed_schema=None):
    """Select initial versus managed currentness separately from explicit naming permission."""
    require(initial_schema in (None, INITIAL_STAGE_A, NAMED_INITIAL_STAGE_A), 'STAGE_A_INITIAL_SCHEMA')
    require(managed_schema in (None, POINTER_STAGE_A, NAMED_POINTER_STAGE_A), 'STAGE_A_MANAGED_SCHEMA')
    if observed['pointer'] is None and observed['marker'] is None:
        require(managed_schema is None, 'STAGE_A_MANAGED_SCHEMA_NOT_APPLICABLE_NO_POINTER')
        require(initial_schema is not None, 'STAGE_A_INITIAL_SCHEMA_REQUIRED')
        return initial_schema
    require(initial_schema is None, 'STAGE_A_INITIAL_SCHEMA_NOT_APPLICABLE_POINTER_EXISTS')
    return POINTER_STAGE_A if managed_schema is None else managed_schema


def stage_a_environment_facts_v1(target, root, controller, binary, claim, *, initial_schema=None,
                               managed_schema=None, codex_home=None):
    """Every grant fact from its existing owner or file; the schema follows the subject's state."""
    require(initial_schema in (None, INITIAL_STAGE_A, NAMED_INITIAL_STAGE_A), 'STAGE_A_INITIAL_SCHEMA')
    require(managed_schema in (None, POINTER_STAGE_A, NAMED_POINTER_STAGE_A), 'STAGE_A_MANAGED_SCHEMA')
    rows = manifest_rows()
    runner_raw = read_regular(root / RUNNER_NAME, 128 * 1024)
    template = normalized(runner_raw, 'OR_STAGE_A_GRANT_PIN')[1]
    require(template == rows[RUNNER_NAME]['raw'], 'RUNNER_DIFFERS_FROM_REVIEWED_TEMPLATE')
    pins = {}
    for key, name in (('source_owner', OWNER_NAME), ('helper', HELPER_NAME), ('loop', LOOP_NAME)):
        raw = read_regular(root / name, 512 * 1024)
        require(raw == rows[name]['raw'], 'PRODUCER_MEMBER_CHANGED:' + name)
        pins[key] = pin_of(root / name, raw)
    claim_path, claim_raw = target_claim(target)
    pins['claim'] = pin_of(claim_path, claim_raw)
    require(codex_home is None or type(codex_home) is str and codex_home, 'PROFILE_PATH_ABSENT')
    profile = target.parent / 'profile' if codex_home is None else Path(codex_home)
    require(profile.is_absolute() and profile.is_dir() and Path(os.path.realpath(profile)) == profile,
            'PROFILE_ABSENT_OR_ALIASED')
    try:
        claim.safe_chain(profile)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ProvisionRefusal('PROFILE_UNSAFE_CHAIN') from exc
    config = profile / 'config.toml'
    config_raw = read_regular(config, 128 * 1024)
    previous = Path.cwd()
    os.chdir(target)  # claim.discover resolves the worktree from the current directory.
    try:
        context = claim.discover(controller)
    finally:
        os.chdir(previous)
    require(Path(context['repo']) == target, 'CONTROLLER_WORKTREE_IS_NOT_TARGET')
    facts = {'subject': {'controller': context['controller'], 'claim_id': context['claim_id'],
                         'run_root_identity': context['run_root_identity'], 'repository': str(target)},
             'candidate': claim.git(target, 'rev-parse', 'HEAD').decode().strip(),
             'tree': claim.git(target, 'rev-parse', 'HEAD^{tree}').decode().strip(),
             'binary': binary_pin(binary), 'profile': str(profile), 'profile_config': pin_of(config, config_raw),
             'producer_pins': pins, 'runner_template': descriptor(template), 'cwd': str(target)}
    observed = claim.authorities(context)
    require(observed['controller'] == context['controller_oid'], 'CONTROLLER_CUSTODY_CHANGED')
    schema = stage_a_schema_for_state_v1(observed, initial_schema, managed_schema)
    if schema not in POINTER_STAGE_A_SCHEMAS:
        snapshot = claim.resolve_pre_pointer_guards(context)  # Validation-only read (claim:5124).
        before = snapshot['predecessor']
        facts.update(schema=schema, expected_old=observed,
                     receipt_token=before['receipt_ref'] + '@' + before['receipt_oid'],
                     initial_guard_sha256=digest(claim.canonical(snapshot)))
    else:
        joined = claim.require_current_generation_join_v1(context)
        facts.update(schema=schema, expected_old=claim.managed(context),
                     receipt_token=joined['receipt_token'])
    return facts


def stage_a_template_v1(decisions, initialize, facts):
    grant = {'schema': facts['schema'], 'operation': decisions['operation'], 'effect': STAGE_A_SCHEMAS[facts['schema']],
             'owner_decision_locator': decisions['owner_decision_locator'], 'operator': decisions['operator'],
             'runner_process': dict(RUN_TIME_BINDING), 'runner_template': facts['runner_template'],
             'subject': facts['subject'], 'candidate': facts['candidate'], 'tree': facts['tree'],
             'expected_old': facts['expected_old'], 'receipt_token': facts['receipt_token'], 'binary': facts['binary'],
             'profile': facts['profile'], 'profile_config': facts['profile_config'],
             'producer_pins': facts['producer_pins'], 'initialize': initialize,
             'thread_start': {'cwd': facts['cwd'], 'model': decisions['model'],
                              'modelProvider': decisions['modelProvider'], 'sandbox': 'read-only',
                              'approvalPolicy': 'never', 'experimentalRawEvents': True},
             'expires_at_ms': decisions['expires_at_ms'], 'maximum_seconds': decisions['maximum_seconds']}
    if 'initial_guard_sha256' in facts:
        grant['initial_guard_sha256'] = facts['initial_guard_sha256']
    if facts['schema'] in CURRENT_STAGE_A_SCHEMAS:
        require('native_compatibility' in facts, 'NATIVE_COMPATIBILITY_RECORD_ABSENT')
        # Embed the minimal selection, including its actual receipt pin; no generated qualification.
        grant['native_compatibility'] = json.loads(canonical_compatibility_v1(facts['native_compatibility']))
    else:
        require('native_compatibility' not in facts, 'HISTORICAL_STAGE_A_COMPATIBILITY_FIELD')
    return grant


def _output_path(value, reason):
    require(value is not None, reason)
    path = Path(value)
    require(path.is_absolute() and not path.exists() and path.parent.is_dir()
            and Path(os.path.realpath(path.parent)) == path.parent, 'OUTPUT_PATH_EXISTS_ALIASED_OR_RELATIVE')
    return path


def command_stage_a_template(options):
    import time
    decisions, initialize = stage_a_owner_decisions_v1(options, now_ms=time.time_ns() // 1_000_000)  # FIRST.
    initial_schema = stage_a_initial_schema_v1(getattr(options, 'initial_schema', None))
    managed_schema = stage_a_managed_schema_v1(getattr(options, 'managed_schema', None))
    installation, compatibility = stage_a_compatibility_input_v2(options)
    out = _output_path(options.out, 'TEMPLATE_OUTPUT_ABSENT')
    target = target_root(options.target)
    root = producer_root(target, options.producer_root)
    require(type(options.controller) is str and options.controller, 'CONTROLLER_ABSENT')
    claim_path, claim_raw = target_claim(target)
    claim = load_from_bytes('_provision_template_claim', claim_path, claim_raw)
    facts = stage_a_environment_facts_v1(target, root, options.controller, options.binary, claim,
                                         initial_schema=initial_schema, managed_schema=managed_schema,
                                         codex_home=getattr(options, 'codex_home', None))
    if installation is not None:
        compatibility = generate_stage_a_compatibility_v2(root, facts['binary'], installation, claim)
    else:
        validate_stage_a_compatibility_v1(root, facts['binary'], compatibility, claim=claim)
    facts['native_compatibility'] = compatibility
    template = stage_a_template_v1(decisions, initialize, facts)
    raw = canonical(template)
    require(len(raw) <= 64 * 1024, 'STAGE_A_GRANT_BYTE_BOUND')
    plan = {'action': 'DRAFT_STAGE_A_GRANT_TEMPLATE', 'template': template, 'template_sha256': digest(raw),
            'owner_decision_fields': list(OWNER_DECISION_FIELDS) + ['initialize'],
            'run_time_fields': ['runner_process'],
            'fact_fields': sorted(set(template) - set(OWNER_DECISION_FIELDS)
                                  - {'runner_process', 'initialize', 'thread_start'})
                           + ['thread_start.cwd'],
            'authority_note': 'owner fields are copied verbatim; the locator is neither resolved nor verified here'}
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    exclusive_write(out, raw)
    return dict(plan, status='STAGE_A_TEMPLATE_WRITTEN_UNBOUND', template_path=str(out))


def command_stage_a_bind(options):
    import time
    target = target_root(options.target)
    require(options.template is not None, 'TEMPLATE_ABSENT')
    require(options.driver_identity is not None, 'DRIVER_IDENTITY_ABSENT')
    out = _output_path(options.out, 'GRANT_OUTPUT_ABSENT')
    template, template_raw = read_json(Path(options.template), 64 * 1024)
    require(type(template) is dict and template.get('runner_process') == RUN_TIME_BINDING, 'TEMPLATE_NOT_UNBOUND')
    require(type(template.get('owner_decision_locator')) is str and template['owner_decision_locator'],
            'OWNER_DECISION_LOCATOR_ABSENT')
    require(type(template.get('expires_at_ms')) is int and template['expires_at_ms'] > time.time_ns() // 1_000_000,
            'TEMPLATE_EXPIRED')
    published, _ = read_json(Path(options.driver_identity), 4096)
    require(type(published) is dict and set(published) == {'driver_process', 'operation'}
            and published['operation'] == template.get('operation'), 'DRIVER_IDENTITY_OPERATION_DIFFERS')
    claim = None
    if os.name == 'nt':
        claim_path, claim_raw = target_claim(target)
        claim = load_from_bytes('_provision_bind_claim', claim_path, claim_raw)
    _live_identity(claim, published['driver_process'])
    grant = dict(template, runner_process=published['driver_process'])
    raw = canonical(grant)
    require(len(raw) <= 64 * 1024, 'STAGE_A_GRANT_BYTE_BOUND')
    changed = sorted(key for key in grant if grant[key] != template[key])
    require(changed == ['runner_process'] and set(grant) == set(template), 'BIND_CHANGED_MORE_THAN_RUNNER_PROCESS')
    plan = {'action': 'BIND_STAGE_A_RUNNER_PROCESS', 'template_sha256': digest(template_raw),
            'grant_sha256': digest(raw), 'changed_fields': changed, 'runner_process': published['driver_process']}
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    exclusive_write(out, raw)
    return dict(plan, status='STAGE_A_GRANT_BOUND_UNSELECTED', grant_path=str(out))


# -------------------------------------------------------------------- select-owner

def command_select_owner(options):
    target = target_root(options.target)
    rows = manifest_rows()
    owner = target / SCRIPTS / OWNER_NAME
    before = read_regular(owner, 512 * 1024)
    current, template = normalized(before, 'OWNED_STDIO_SELECTION_PIN')
    require(current is None, 'OWNER_ALREADY_SELECTED_REPROVISION_REFUSED')
    require(template == rows[OWNER_NAME]['raw'], 'OWNER_DIFFERS_FROM_REVIEWED_TEMPLATE')
    require(options.selection is not None, 'PROVIDER_SELECTION_ABSENT')
    selection_path = Path(options.selection)
    selected, selection_raw = read_json(selection_path, 256 * 1024)
    template_module = load_from_bytes('_provision_owner_template', owner, before)
    # The pinned CSO owns complete v2/v3 shape and compatibility semantics; no parallel validator here.
    try:
        template_module.validate_owned_stdio_selection_shape_v1(selected)
    except ValueError as exc:
        raise ProvisionRefusal('PROVIDER_SELECTION_REFUSED_BY_EXISTING_VALIDATOR:' + str(exc)) from exc
    require(selected['profile_id'] == WINDOW_PROFILE_V2, 'ONLY_WINDOW_V2_SELECTION_IS_PROVISIONED')
    rotation = selected.get('rotation_input_owner')
    require(type(rotation) is dict and set(rotation) == {'repo', 'controller', 'claim_id', 'run_root_identity',
            'issuer', 'source_contract_sha256', 'owner_decision_locator'}
            and all(type(v) is str and v for v in rotation.values()) and rotation['repo'] == str(target),
            'ROTATION_INPUT_OWNER_SHAPE')
    claim_path, claim_raw = target_claim(target)
    claim = load_from_bytes('_provision_claim', claim_path, claim_raw)
    release = read_regular(selection_path.with_name('selected-stable-release.json'), 16384)
    try:
        claim._verify_selected_release_v2(selected, release)
    except claim.RotationError as exc:
        raise ProvisionRefusal('RELEASE_READBACK_REFUSED_BY_EXISTING_OWNER') from exc
    if rotation['owner_decision_locator'].startswith('sha256:'):
        decision = read_regular(selection_path.with_name('window-issuer-decision.json'), 16384)
        try:
            claim._window_entitlement_v2(rotation, selected['window_activation'], decision)
        except claim.RotationError as exc:
            raise ProvisionRefusal('ISSUER_DECISION_REFUSED_BY_EXISTING_OWNER') from exc
    tokenizer_beside(selection_path)
    pin = pin_of(selection_path, selection_raw)
    after = with_pin(before, 'OWNED_STDIO_SELECTION_PIN', pin)
    chosen, renormalized = normalized(after, 'OWNED_STDIO_SELECTION_PIN')
    require(chosen == pin and renormalized == template and digest(renormalized) == rows[OWNER_NAME]['sha256'],
            'OWNER_SELECTION_NOT_REVERSIBLE')
    plan = {'action': 'SELECT_SOURCE_OWNER', 'owner': str(owner), 'selection_pin': pin,
            'owner_after': descriptor(after), 'template': descriptor(template),
            'authority_note': 'selection/release/decision are operator-authored; the claim re-reads them at use'}
    if not options.execute:
        return dict(plan, status='DRY_RUN_NO_WRITES')
    replace_slot(owner, before, after)
    return dict(plan, status='SOURCE_OWNER_SELECTED')


def command_status(options):
    target = target_root(options.target)
    result = {}
    owner = target / SCRIPTS / OWNER_NAME
    if owner.exists():
        result['owner_selection_pin'] = normalized(read_regular(owner, 512 * 1024), 'OWNED_STDIO_SELECTION_PIN')[0]
    if options.producer_root:
        runner = producer_root(target, options.producer_root) / RUNNER_NAME
        if runner.exists():
            result['stage_a_grant_pin'] = normalized(read_regular(runner, 128 * 1024), 'OR_STAGE_A_GRANT_PIN')[0]
    return dict(result, status='READ_ONLY')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('base', 'producer', 'stage-a-template', 'stage-a-bind', 'select-stage-a', 'select-owner',
                 'select-typed-compiler', 'status'):
        command = sub.add_parser(name)
        command.add_argument('--target', required=True)
        if name != 'base':
            command.add_argument('--producer-root', required=name in ('producer', 'select-stage-a', 'stage-a-template'))
        if name != 'status':
            command.add_argument('--execute', action='store_true')
        if name == 'stage-a-template':
            # No defaults: every owner field is an explicit input; absence is a structured refusal.
            command.add_argument('--controller')
            command.add_argument('--binary')
            receiving = command.add_mutually_exclusive_group()
            receiving.add_argument('--installation-receipt', help=(
                'preferred: existing vendor installation receipt bound to the actual image; '
                'generates only a minimal v2 runtime-check selection, never qualification or authority'))
            receiving.add_argument('--compatibility-record', help=(
                'alternative exact v2 runtime selection; its pinned installation receipt is read '
                'and bound to the actual image before the object is embedded in the grant'))
            command.add_argument('--codex-home', help=(
                'existing absolute nonaliased Codex profile directory; when omitted, use the adjacent profile '
                'directory. The exact config is pinned; this command creates no profile or authentication.'))
            command.add_argument('--owner-decision-locator')
            command.add_argument('--operator')
            command.add_argument('--operation')
            command.add_argument('--expires-at-ms', type=int)
            command.add_argument('--maximum-seconds', type=int)
            command.add_argument('--model')
            command.add_argument('--model-provider')
            command.add_argument('--initialize-json')
            # The launcher's pre-pointer schema. Required before a pointer exists, refused once one does;
            # no platform default (review 5 n-D). Unknown values are a structured refusal.
            command.add_argument('--initial-schema', help=(
                'required when no pointer exists: initial-v2 | named-initial-v2. initial-v2 needs only the '
                'thread/start and thread/read wire shapes. named-initial-v2 additionally sends thread/name/set and '
                'requires an empty {} reply, a thread/name/updated notification with exactly {threadId, threadName}, '
                'and a thread/read readback of the name. Rollout materialization after thread/name/set was '
    'observed on a real host; materialization from a first turn alone remains a stub control '
    'and is not yet observed on a real host. The operation checks these wire requirements; '
                'a mismatch fails the run after the one-shot receipt is spent. It also writes the '
                "durable thread name 'DG18 owned startup' into the operator profile's Codex state."))
            command.add_argument('--managed-schema', help=(
                'with a managed pointer: v3 | named-v3; omission preserves unnamed v3. Refused before a pointer '
                'exists. Both forms require the current managed generation JOIN and unchanged managed preimage. '
                'named-v3 explicitly adds thread/name/set, its empty reply, matching notification and name '
                "readback, and the durable thread name 'DG18 owned startup'. This naming permission is separate "
                'from compatibility and grants no model turn or rotation.'))
            command.add_argument('--out')
        if name == 'stage-a-bind':
            command.add_argument('--template')
            command.add_argument('--driver-identity')
            command.add_argument('--out')
        if name == 'select-stage-a':
            command.add_argument('--grant')
        if name == 'select-owner':
            command.add_argument('--selection')
        if name == 'select-typed-compiler':
            command.add_argument('--source-commit', required=True)
            command.add_argument('--variant', choices=('canonical', 'route-materialized'), required=True)
            command.add_argument('--owner-decision-locator', required=True)
            command.add_argument('--out', required=True)
    options = parser.parse_args(argv)
    handler = {'base': command_base, 'producer': command_producer, 'stage-a-template': command_stage_a_template,
               'stage-a-bind': command_stage_a_bind, 'select-stage-a': command_select_stage_a,
               'select-owner': command_select_owner, 'select-typed-compiler': command_select_typed_compiler,
               'status': command_status}[options.command]
    try:
        result = handler(options)
    except ProvisionRefusal as exc:
        print(json.dumps({'status': 'REFUSED', 'reason': str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
