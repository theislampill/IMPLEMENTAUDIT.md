#!/usr/bin/env python3
"""Cooperative receiving and dispatch for the repository's native operation kit.

The commissioning owner supplies the appointment digest independently. This
module never discovers an entitlement from a successful operation or a lease.
"""
import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path
import re
import sys
import time


class Hold(RuntimeError):
    pass


def require(value, reason):
    if not value:
        raise Hold(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/implementaudit/scripts'
claim = load(SCRIPTS / 'claim-run-rotation.py', '_receiving_claim')
join = load(ROOT / 'scripts/native-owner-join.py', '_receiving_join')
INPUTS = ('owner.json', 'journal.jsonl', 'stdout', 'stderr', 'observation.json')
PUBLICATIONS = ('publish', 'retry')


def exact(left, right):
    return claim.canonical(left) == claim.canonical(right)


def identity(context):
    repo = context['repo']
    head, tree = claim.git(repo, 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()
    return dict(repo=str(repo), head=head, tree=tree, **{name: context[name] for name in
                ('controller', 'claim_id', 'controller_oid', 'run_root_identity')})


def load_pinned(path, expected):
    raw = claim.read_regular(path)
    require(digest(raw) == expected, 'changed authority or operand')
    return join.parse_object(raw)


def corroborate(plan, files, observation_directory=None):
    """Require the two-record classifier AND the separate delivery observations."""
    owner = join.parse_object(files['owner.json'])
    journal = files['journal.jsonl']
    result = join.classify_journal(journal, files['owner.json'], plan['run_id'], plan['operation_id'])
    require(result['proceed_without_reconciliation'] is True, result['classification'])
    final = join.parse_object(join.journal_final(journal))
    ack = join.parse_object(files['stdout'])
    observed = join.parse_object(files['observation.json'])
    retired = owner['RETIRED']['evidence']
    require(retired['spawn_closed_by'] == 'DRIVER_EXIT_ACCOUNTING_ZERO'
            and retired['accounting']['active'] == 0 and retired['pid_list'] == []
            and retired['pid_list_error'] is None and retired['unsignaled_handles'] == []
            and retired['handles_waited'] + retired['unheld_members'] == retired['accounting']['total']
            and owner['driver']['in_job_at_create'] is True and owner['owner']['in_job'] is False
            and owner['operation']['owner_pid'] == owner['owner']['pid']
            and owner['job']['limit_flags'] == 8192 and not owner['spawn_error'], 'retirement conflict')
    require(plan['operation_sha256'] == digest(claim.canonical(owner['operation'])),
            'wrong instance')
    require(files['stderr'] == b'' and exact(owner['driver']['exit_code'], 0), 'driver conflict')
    require(exact(owner['operation'], final['operation']), 'operation binding')
    require(exact(observed, dict(receiver=plan['receiver'], subject=plan['subject'],
            candidate=plan['candidate'], operation=owner['operation'], wrapper_exit=0,
            interruption_reported=False, conflict_reported=False,
            files={k: digest(files[k]) for k in INPUTS[:-1]})), 'missing or conflicting channel')
    if plan['role'] == 'rotation':
        expected = dict(status='CANONICAL_ROTATION_ROTATED', stage=None,
                        journal=str(Path(observation_directory or plan['directory']) / 'journal.jsonl'))
        require(result['measured_within_bounds'] is True and owner['operation']['cutoff_ms'] == 60000 and final['stage'] is None
                and final['status'] == expected['status'] and exact(ack, expected),
                'rotation acknowledgement or bounds')
        value = final['claim_result']
        require(value['status'] == 'ROTATED' and value['receipt_token'] == plan['receipt']
                and value['pointer_token'] == plan['pointer']
                and value['marker_oid'] == plan['marker'] and value['continuity_epoch'] == plan['epoch'], 'rotation readback')
    else:
        require(plan['role'] == 'health' and final['scope'] == 'health-only'
                and final['status'] == 'HEALTH_ONLY_COMPLETED'
                and final['observation_complete'] is True and final['full_route_exercised'] is False
                and all(final[k] == 'NOT_EXERCISED' for k in
                        ('native_lease', 'reservation', 'ready_publication', 'rotation'))
                and exact(ack, {k: v for k, v in final.items() if k != 'wall_ns'}),
                'health acknowledgement or scope')
        retired, custody = final['retirement'], final['custody']
        pipes = retired['pipes']
        require(retired['disposition'] == 'WORKER_EXIT_OBSERVED'
                and retired['launch_sealed'] is True and retired['pins_outstanding'] == []
                and retired['reasons'] == [] and custody['first_interrupt'] is None
                and custody['cleanup_errors'] == [] and type(pipes['host_pid']) is int
                and pipes['host_pid'] == custody['host_pid']
                and type(pipes['host_exit_code']) is int
                and exact(pipes['host_exit_code'], plan['worker_exit'])
                and exact(final['loop_failure'], plan['close_observation'])
                and final['loop_failure'] in (None, {'reason': 'owned stdio interval closed',
                                                      'type': 'ValueError'}),
                'worker retirement conflict')
        require(digest(claim.canonical(final['health_turn_witness'])) == plan['witness_sha256'],
                'health witness changed')
    return result['classification']


def check_time(limit):
    require(type(limit) is int and time.time_ns() < limit, 'expired or missing authority')


def delivery_identity():
    paths = [Path(__file__).resolve(), ROOT / 'scripts/native-owner-join.py',
             ROOT / 'scripts/native-job-owner.py', ROOT / 'scripts/native-health-entry.py',
             ROOT / 'scripts/native-rotation-entry.py', ROOT / 'scripts/native-owner-binding.py',
             ROOT / 'docs/maintenance/native-receiving.md',
             SCRIPTS / 'claim-run-rotation.py', SCRIPTS / 'canonical_custody.py',
             SCRIPTS / 'claim-run.sh', SCRIPTS / 'rotate-canonical-state.py']
    return {p.relative_to(ROOT).as_posix(): digest(claim.read_regular(p)) for p in paths}


class Receiver:
    """The named operator owns one controller decision ref; artifacts are immutable blobs."""

    def __init__(self, directory, appointment, receiver):
        self.directory = Path(directory).absolute()
        self.appointment = appointment
        self.plan = plan = load_pinned(self.directory / 'appointment.json', appointment)
        require(plan['directory'] == str(self.directory) and receiver == plan['receiver']
                and isinstance(receiver, str) and receiver.strip() and receiver != plan['issuer']
                and plan['schema'] == 'implementaudit.receiving.v1', 'appointment mismatch')
        self.context = claim.discover(plan['subject']['controller'])
        self.repo = self.context['repo']
        self.ref = claim.receiving_ref(self.context)
        self.key = digest(claim.canonical([plan['run_id'], plan['operation_id']]))
        self.prefix = 'refs/implementaudit/receiving-events/' + self.key + '/'
        self.observation_directory = str(self.directory)
        if plan.get('interrupted') is not None:
            require(isinstance(plan.get('previous'), str) and claim.OID.fullmatch(plan['previous']),
                    'missing interrupted operation')
            old = claim.decode_json(claim.read_blob(self.repo, plan['previous']))
            require(old.get('operation') == self.key and old['appointment'] == plan['interrupted']['appointment'],
                    'foreign observation directory')
            self.observation_directory = old['observation_directory']
            self.prefix += 'reappointments/' + appointment + '/'
        self.cancel = self.prefix + 'conflict'
        require(re.fullmatch('[0-9a-f]{64}', appointment) and
                all(isinstance(plan[k], str) and plan[k].strip() for k in
                    ('run_id', 'operation_id', 'issuer', 'receiver')), 'invalid appointment')
        require(plan['role'] in ('rotation', 'health'), 'unsupported role')
        self.check_subject()

    def check_subject(self):
        require(exact(identity(self.context), self.plan['subject']), 'changed subject')
        require(claim.read_ref(self.repo, self.context['controller_ref']) ==
                self.context['controller_oid'], 'changed controller')
        require(claim.git(ROOT, 'rev-parse', 'HEAD').decode().strip() == self.plan['candidate'],
                'changed product')
        require(self.plan['kit'] == delivery_identity(), 'kit changed')
        claim.git(ROOT, 'ls-files', '--error-unmatch', '--', *self.plan['kit'])
        require(not claim.git(ROOT, 'diff', '--no-ext-diff', '--name-only', 'HEAD', '--',
                              *self.plan['kit']), 'uncommitted kit')
        require(load_pinned(self.directory / 'appointment.json', self.appointment) == self.plan,
                'appointment changed')

    def current(self, oid):
        require(claim.read_ref(self.repo, self.ref) == oid, 'superseded decision')
        value = claim.decode_json(claim.read_blob(self.repo, oid))
        require(value['appointment'] == self.appointment, 'foreign decision')
        return value

    def record(self, phase, prior, fields, guards, *, recheck=None):
        context = self.context
        body = dict(phase=phase, prior=prior, appointment=self.appointment,
                    issuer=self.plan['issuer'], receiver=self.plan['receiver'], directory=str(self.directory), operation=self.key,
                    observation=self.plan['observation_sha256'], observation_directory=self.observation_directory, fields=fields,
                    cut={name: self.plan[name] for name in ('subject', 'role', 'epoch', 'receipt', 'marker', 'pointer', 'invalidation', 'operation_sha256')})
        oid = claim.write_blob(context, claim.canonical(body))
        updates = {self.ref: (oid, prior), self.prefix + phase: (oid, None)}
        # The decision head is already checked as the expected old value.
        guards = dict(guards)
        require(guards.pop(self.ref, prior) == prior, 'conflicting receiving head')
        claim.update_refs(context, updates, guards, claim_recheck=recheck)
        self.current(oid)
        return oid

    def check_partial(self, old):
        recovery = self.plan.get('recovery')
        require(old['fields']['action'] in PUBLICATIONS and recovery is not None,
                'no established recoverable partial publication')
        binding = old['fields']['publication']
        require(binding['target'] == claim.next_epoch(self.plan['epoch'])
                and binding['predecessor'] == self.plan['receipt']
                and digest(claim.read_regular(self.directory / 'facts.json')) == binding['facts_sha256'],
                'changed interrupted publication')
        refs = self.guards()
        require(claim.read_refs(self.repo, refs) == refs, 'changed partial publication')
        if self.plan['pointer'] is None:
            _, intent, _ = claim._typed_read_intent(self.context, claim._load_typed_pair_module(), binding['target'])
            review = intent['candidate']
        else:
            epoch, _ = claim.read_epoch(self.context, binding['target'])
            review = epoch['progress_review']
        require(review['manifest_sha256'] == binding['manifest_sha256'], 'different partial publication')
        return refs

    def enroll(self):
        """Before relying on an operation, reserve its dependency even if receiving fails."""
        check_time(self.plan['receive_until_ns'])
        prior = self.plan['previous']
        terminal = None
        partial = None
        entry_cut = {}
        if prior is not None:
            require(claim.read_ref(self.repo, self.ref) == prior, 'stale previous cut')
            old = claim.decode_json(claim.read_blob(self.repo, prior))
            require(self.plan['reconciliation'] == prior, 'previous disposition required')
            interrupted = self.plan.get('interrupted')
            if interrupted is None:
                if old['phase'] == 'attempt' and self.plan.get('completed_readback') == prior:
                    binding = old['fields']['publication']
                    target = claim.receipt_ref(self.context, binding['target'])
                    terminal = claim.read_refs(self.repo, (target, self.context['pointer_ref'],
                                               self.context['marker_ref'], self.context['invalidation_ref']))
                    require(old.get('operation') != self.key and self.completed(binding, terminal)
                            and self.plan['receipt'] == target + '@' + terminal[target],
                            'completed effect not established at the new cut')
                elif (old['phase'] == 'attempt' and self.plan.get('recovery') is not None
                      and self.plan.get('prior_disposition_sha256')):
                    require(old['fields'].get('entry_ref') and old['cut']['role'] == self.plan['role'] == 'health',
                            'disputed source or entry outside partial reconciliation')
                    partial = self.check_partial(old)
                else:
                    idle = old['phase'] in ('pending', 'affirmed') or (
                        old['phase'] == 'attempt' and old['fields']['action'] in ('use-health', 'promote'))
                    if old['phase'] == 'attempt' and old['fields'].get('entry_ref'):
                        entry = old['fields']['entry_ref']
                        if claim.read_ref(self.repo, entry) is None:
                            idle = True
                            entry_cut[entry] = None
                    require(old['phase'] == 'received' or idle and self.plan.get('prior_disposition_sha256'),
                            'previous disposition required')
            else:
                require(old.get('operation') == self.key
                        and old.get('issuer') == self.plan['issuer']
                        and old.get('observation') == self.plan['observation_sha256']
                        and old.get('cut') == {name: self.plan[name] for name in
                                               ('subject', 'role', 'epoch', 'receipt', 'marker', 'pointer', 'invalidation', 'operation_sha256')}
                        and interrupted == dict(appointment=old['appointment'], phase=old['phase'])
                        and old['phase'] in ('pending', 'affirmed', 'attempt'),
                        'unrelated or resolved interruption')
                if old['phase'] == 'attempt' and old['fields']['action'] in ('use-health', 'promote'):
                    # These actions return a release only after the received CAS.
                    # Winning enrollment against this exact attempt supersedes that CAS.
                    require(self.plan.get('recovery') is None, 'observation confers no publication retry')
                elif old['phase'] == 'attempt' and self.plan.get('recovery') is None:
                    entry = old['fields'].get('entry_ref')
                    require(entry and claim.read_ref(self.repo, entry) is None, 'publication entry uncertain')
                    entry_cut[entry] = None
                elif old['phase'] == 'attempt':
                    self.check_partial(old)
        require(prior is not None or self.plan.get('interrupted') is None, 'missing interrupted head')
        prior_vetoes = [] if prior is None else old['fields']['vetoes']
        require(self.cancel not in prior_vetoes, 'reconcile dependency lineage')
        cut = claim.read_refs(self.repo, prior_vetoes) if prior_vetoes else {}
        conflicts = {ref: oid for ref, oid in cut.items() if oid is not None}
        ruling_pin = self.plan.get('prior_disposition_sha256')
        if conflicts:
            require(ruling_pin is not None, 'unresolved prior conflict')
            ruling = load_pinned(self.directory / 'prior-disposition.json', ruling_pin)
            basis = claim.read_regular(self.directory / 'prior-disposition-evidence')

            # An issuer's explicit disposition applies only to a genuinely different
            # completed-operation lineage. It cannot repair the conflicted observation.
            require(len(conflicts) == 1 and old.get('cut') and
                    old['fields']['vetoes'][-1] in conflicts, 'unresolved ancestor conflict')
            previous_owner = join.parse_object(claim.read_regular(self.directory / 'prior-owner.json'))['operation']
            next_owner = join.parse_object(claim.read_regular(self.directory / 'owner.json'))['operation']
            require(digest(claim.canonical(previous_owner)) == old['cut']['operation_sha256']
                    and (previous_owner['owner_pid'], previous_owner['owner_creation_filetime']) !=
                        (next_owner['owner_pid'], next_owner['owner_creation_filetime']),
                    'independent physical operation required')
            self.evidence()
            disposition = 'NO_RELIANCE_ON_PRIOR_OPERATION'
            result = old['fields'].get('result', {})
            output = result.get('receipt_token')
            if partial is not None:
                disposition = 'RECONCILED_PARTIAL_PUBLICATION'
            elif terminal is not None or output:
                attempt = old if terminal else claim.decode_json(claim.read_blob(self.repo, old['prior']))
                binding = attempt['fields']['publication']
                target = claim.receipt_ref(self.context, binding['target'])
                terminal = claim.read_refs(self.repo, (target, self.context['pointer_ref'],
                                            self.context['marker_ref'], self.context['invalidation_ref']))
                require(self.completed(binding, terminal) and self.plan['receipt'] == target + '@' + terminal[target],
                        'disputed publication not independently reconciled')
                disposition = 'RECONCILED_CURRENT_PUBLICATION'
            elif old['cut']['role'] == 'rotation':
                joined = claim.require_current_generation_join_v1(self.context)
                require(joined['receipt_token'] == old['cut']['receipt'] == self.plan['receipt'],
                        'disputed rotation output not current')
                disposition = 'RECONCILED_CURRENT_ROTATION'
            require(old.get('operation') not in (None, self.key)
                    and old.get('issuer') == self.plan['issuer'] and old.get('observation') != self.plan['observation_sha256']
                    and isinstance(ruling, dict) and ruling.get('reason', '').strip() and basis
                    and ruling == dict(reason=ruling['reason'], disposition=disposition,
                                       issuer=self.plan['issuer'], previous=prior, conflicts=conflicts, basis_sha256=digest(basis),
                                       successor_operation=self.key, successor_observation=self.plan['observation_sha256'])
                    and self.plan.get('interrupted') is None and (not self.plan.get('recovery') or partial is not None),
                    'unresolved prior conflict')
        else:
            require(ruling_pin is None and partial is None, 'inapplicable historical disposition')
        vetoes = [ref for ref in prior_vetoes if ref not in conflicts] + [self.cancel]
        fields = dict(vetoes=vetoes)
        if terminal:
            fields['completed_readback'] = prior
            cut.update(terminal)
        if conflicts:
            fields['prior_disposition'] = ruling
        cut.update(entry_cut)
        with claim.rotation_lease(self.context):
            if partial is not None:
                original = Receiver(old['directory'], old['appointment'], old['receiver'])
                snapshot = original.effects()
                phase = self.plan['recovery']['phase']
                require(snapshot['reconciliation']['head'] == prior
                        and snapshot['reconciliation']['effect'] == 'BOUND_' + phase
                        and snapshot['population']['refs'].get(old['fields']['entry_ref']) == prior
                        and claim.canonical(snapshot) == basis, 'partial-effect census differs')
                cut.update(partial)
                fields['original_attempt'] = prior
            return self.record('pending', prior, fields, dict(cut, **{self.cancel: None}))

    def conflict(self, report):
        """An independent, monotone stop. Never retry or roll back an attempted effect."""
        require(isinstance(report, str) and report.strip(), 'conflict detail required')
        oid = claim.write_blob(self.context, claim.canonical(dict(
            appointment=self.appointment, conflict=report, receiver=self.plan['receiver'])))
        # Never wait on the publisher's namespace gate to signal cancellation.
        # A single create-only ref races its expected-absent Git verify directly.
        with claim.receiving_leaf_gate(self.context):
            claim.git(self.repo, 'update-ref', self.cancel, oid, '0' * 40)
        require(claim.read_ref(self.repo, self.cancel) == oid, 'unconfirmed conflict')
        return oid

    def recheck(self, expected):
        try:
            require(self.evidence() == expected, 'changed delivery')
        except BaseException as error:
            try:
                if claim.read_ref(self.repo, self.cancel) is None:
                    self.conflict('supplemental evidence changed or unavailable')
            except BaseException as failed:
                raise Hold('STOP: conflict recording uncertain') from failed
            raise Hold('superseded delivery') from error

    def evidence(self):
        files = {n: claim.read_regular(self.directory / n) for n in INPUTS}
        disposition = corroborate(self.plan, files, self.observation_directory)
        require(digest(files['observation.json']) == self.plan['observation_sha256'],
                'unappointed evidence')
        return dict(join=disposition, files={k: digest(v) for k, v in files.items()})

    def guards(self):
        self.check_subject()
        plan = self.plan
        refs = {self.cancel: None, 'HEAD': plan['subject']['head'],
                self.context['controller_ref']: self.context['controller_oid'],
                self.context['marker_ref']: plan['marker'],
                self.context['invalidation_ref']: plan['invalidation']}
        for name in ('receipt', 'pointer'):
            token = plan[name]
            if name == 'pointer' and token is None:
                refs[self.context['pointer_ref']] = None
                continue
            ref, oid = token.split('@')
            if name == 'pointer':
                require(ref == self.context['pointer_ref'], 'foreign pointer')
            else:
                require(ref == claim.receipt_ref(self.context, plan['epoch']), 'foreign receipt')
            require(claim.OID.fullmatch(oid), 'invalid authority oid')
            refs[ref] = oid
        if plan['role'] == 'rotation':
            require(plan['pointer'] and plan['marker'], 'missing rotation endpoint')
        if plan.get('recovery') is not None:
            recovery = plan['recovery']
            target = claim.next_epoch(plan['epoch'])
            if plan['pointer'] is None:
                ref = claim._typed_publication_ref(self.context, target)
                oid, pending, _ = claim._typed_read_intent(self.context, claim._load_typed_pair_module(), target)
                receipt = claim.read_receipt(self.context, plan['receipt'])
                original = receipt['invalidation_oid']
                original = None if original == 'none' else original
                require(pending and pending['kind'] == 'UPDATE' and pending['boundary'] == 'ordinary-progress'
                        and pending['predecessor']['reference'] == plan['receipt']
                        and plan['invalidation'] in (original, pending['invalidation_oid'])
                        and claim.invalidation_record(self.context, pending['invalidation_oid']) ==
                        dict(oid=pending['invalidation_oid'], boundary='ordinary-progress',
                             event='progress-' + pending['candidate']['facts_sha256'])
                        and recovery == dict(phase='TYPED_INTENT', intent_oid=oid),
                        'unreconciled typed publication')
                refs.update({self.context['invalidation_ref']: pending['invalidation_oid'],
                             ref: oid, claim.anchor_ref(self.context, oid): oid,
                             claim.receipt_ref(self.context, target): None})
                return refs
            record, oid = claim.read_epoch(self.context, target)
            intent, intent_oid = claim.read_publication(self.context, record, oid, absent=True)
            observed = claim.authorities(self.context)
            phase = claim._pending_progress_phase(record, observed, intent)
            require(record['prepared']['predecessor']['receipt_oid'] == plan['receipt'].split('@')[1]
                    and refs[self.context['pointer_ref']] == record['expected_pointer_oid']
                    and recovery == dict(phase=phase, epoch_oid=oid, intent_oid=intent_oid),
                    'unreconciled partial progress')
            refs.update({self.context['pointer_ref']: observed['pointer'],
                         self.context['invalidation_ref']: observed['invalidation'],
                         claim.receipt_ref(self.context, target): None,
                         claim.epoch_ref(self.context, target): oid,
                         claim.publication_ref(self.context, target): intent_oid})
        return refs

    def completed(self, binding, observed):
        target = binding['target']
        receipt = claim.receipt_ref(self.context, target)
        if not observed.get(receipt):
            return False
        if observed[self.context['pointer_ref']] is None:
            _, intent, _ = claim._typed_read_intent(self.context, claim._load_typed_pair_module(), target)
            inputs = intent['candidate'] if intent else {}
            matched = (intent is not None and intent['predecessor']['reference'] == binding['predecessor']
                       and inputs.get('facts_sha256') == binding['facts_sha256']
                       and inputs.get('manifest_sha256') == binding['manifest_sha256']
                       and inputs.get('predicted_receipt_oid') == observed[receipt]
                       and inputs.get('guard_preview_sha256') == claim._canonical_digest(
                           claim.resolve_pre_pointer_guards(self.context)))
        else:
            epoch, _ = claim.read_epoch(self.context, target)
            review = epoch.get('progress_review', {})
            pred = epoch['prepared']['predecessor']
            matched = (binding['predecessor'] == pred['receipt_ref'] + '@' + pred['receipt_oid']
                       and review.get('manifest_sha256') == binding['manifest_sha256']
                       and digest(claim.read_blob(self.repo, review['facts_oid'])) == binding['facts_sha256']
                       and claim.require_current_generation_join_v1(self.context)['receipt_token']
                       == receipt + '@' + observed[receipt])
        return matched

    def publication_phase(self, binding, observed):
        target = binding['target']
        if observed[claim.receipt_ref(self.context, target)]:
            return 'COMPLETED_READBACK_ONLY' if self.completed(binding, observed) else 'EFFECT_UNCERTAIN'
        if self.plan['pointer'] is None:
            ref = claim._typed_publication_ref(self.context, target)
            if observed[ref] is not None:
                oid, intent, _ = claim._typed_read_intent(self.context, claim._load_typed_pair_module(), target)
                if (oid == observed[ref] and intent and intent['boundary'] == 'ordinary-progress'
                        and intent['predecessor']['reference'] == binding['predecessor']
                        and intent['candidate']['facts_sha256'] == binding['facts_sha256']
                        and intent['candidate']['manifest_sha256'] == binding['manifest_sha256']
                        and intent['invalidation_oid'] == observed[self.context['invalidation_ref']]):
                    return 'BOUND_TYPED_INTENT'
        elif observed[claim.epoch_ref(self.context, target)]:
            epoch, oid = claim.read_epoch(self.context, target)
            intent, intent_oid = claim.read_publication(self.context, epoch, oid, absent=True)
            review = epoch.get('progress_review', {})
            if (oid == observed[claim.epoch_ref(self.context, target)]
                    and intent_oid == observed[claim.publication_ref(self.context, target)]
                    and review.get('manifest_sha256') == binding['manifest_sha256']
                    and digest(claim.read_blob(self.repo, review['facts_oid'])) == binding['facts_sha256']):
                return 'BOUND_' + claim._pending_progress_phase(epoch, claim.authorities(self.context), intent)
        archive_ref = binding.get('archive_ref')
        if archive_ref and observed[archive_ref]:
            raw = claim.read_blob(self.repo, observed[archive_ref])
            require(raw.endswith(b'\n'), 'archive framing')
            manifest = claim.decode_json(raw[:-1])
            if (manifest.get('claim_id') == self.context['claim_id']
                    and manifest.get('progress_facts_sha256') == binding['canonical_facts_sha256']
                    and manifest['predecessor']['receipt_oid'] == binding['predecessor'].split('@')[1]):
                return 'BOUND_ARCHIVE_PREPARATION'
        return 'EFFECT_UNCERTAIN'

    def _run_members(self):
        root = self.context['run_root']
        files = {}
        def scan(path):
            with claim.DirectoryPin(path) as pin:
                names = pin.native.names() if pin.native is not None else os.listdir(pin.fd)
                for name in sorted(names):
                    leaf = path / name
                    info = os.lstat(leaf)
                    require(not claim.unsafe(info), 'aliased run member')
                    key = leaf.relative_to(root).as_posix()
                    if stat.S_ISDIR(info.st_mode):
                        files[key] = dict(kind='directory', identity=[info.st_dev, info.st_ino])
                        scan(leaf)
                    else:
                        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'unsupported run member')
                        raw = claim.read_regular(leaf)
                        require(claim.snapshot(os.lstat(leaf)) == claim.snapshot(info), 'unstable run member')
                        files[key] = dict(kind='file', identity=[info.st_dev, info.st_ino], size=len(raw),
                                          sha256=digest(raw))
                pin.verify()
        scan(root)
        return files

    def effects(self):
        """Read the physical run and the repository's authority refs on two matching cuts."""
        def capture():
            authorities = claim.git(self.repo, 'for-each-ref', '--format=%(objectname) %(refname)',
                                    'refs/implementaudit/').decode().splitlines()
            refs = {name: oid for oid, name in (line.split(' ', 1) for line in authorities)}
            return dict(subject=identity(self.context), refs=refs, run_members=self._run_members())
        before = self.reconcile()
        first = capture()
        require(capture() == first and self.reconcile() == before, 'unstable effect census')
        return dict(reconciliation=before, population=first, authority='READ_ONLY',
                    scope='current linked refs and run tree; unreferenced Git blobs and external delivery unknown')

    def reconcile(self):
        # No release and no retry. Report partial state even without a FINAL.
        head = claim.read_ref(self.repo, self.ref)
        record = self.current(head)
        vetoes = record['fields'].get('vetoes', [self.cancel])
        names = list(vetoes) + [self.ref]
        if record['phase'] in ('attempt', 'received'):
            target = claim.next_epoch(self.plan['epoch'])
            names.extend((claim.epoch_ref(self.context, target),
                          claim.publication_ref(self.context, target),
                          claim._typed_publication_ref(self.context, target),
                          claim.receipt_ref(self.context, target),
                          self.context['pointer_ref'], self.context['invalidation_ref']))
        entry = record['fields'].get('entry_ref')
        if entry:
            names.append(entry)
        binding = record['fields'].get('publication')
        if binding and binding.get('archive_ref'):
            names.append(binding['archive_ref'])
        observed = claim.read_refs(self.repo, names)
        require(observed[self.ref] == head, 'changed during reconciliation')
        status = {'pending': 'NO_DISPATCH', 'affirmed': 'NO_DISPATCH',
                  'received': 'RECEIVED', 'attempt': 'EFFECT_UNCERTAIN'}[record['phase']]
        if record['phase'] == 'attempt' and record['fields']['action'] in ('promote', 'use-health'):
            status = 'NO_RECEIVED_RELEASE_AT_THIS_CUT'
        binding = record['fields'].get('publication')
        if record['phase'] == 'attempt' and binding:
            if entry and observed[entry] is None:
                status = 'NO_PUBLICATION_ENTRY_AT_THIS_CUT'
            else:
                try:
                    status = self.publication_phase(binding, observed)
                except (RuntimeError, ValueError, KeyError, OSError):
                    status = 'EFFECT_UNCERTAIN'
        require(claim.read_refs(self.repo, names) == observed, 'changed during reconciliation')
        return dict(head=head, record=record, observed=observed, effect=status, authority='READ_ONLY')

    def receive(self, pending):
        require(self.current(pending)['phase'] == 'pending', 'decision already issued')
        check_time(self.plan['receive_until_ns'])
        evidence = self.evidence()
        refs = self.guards()
        require(claim.read_refs(self.repo, refs) == refs, 'phase or conflict drift')
        require(self.evidence() == evidence, 'unstable receiving')
        vetoes = self.current(pending)['fields']['vetoes']
        refs.update(dict.fromkeys(vetoes))
        return self.record('affirmed', pending, dict(evidence=evidence, vetoes=vetoes), refs)

    def dispatch(self, decision, permit):
        """Consume an independent action permit once. No free-form command execution."""
        # Match the publisher's Windows route custody through the entry and
        # return checks. Each observation still reads the refs again.
        if os.name == 'nt' and self.plan['role'] == 'rotation':
            with claim._CUSTODY.git_scope(self.repo, claim.fixed_git(), claim.git_environment()):
                return self._dispatch(decision, permit)
        return self._dispatch(decision, permit)

    def _dispatch(self, decision, permit):
        approved = self.current(decision)
        require(approved['phase'] == 'affirmed', 'read-only reconciliation required')
        vetoes = dict.fromkeys(approved['fields']['vetoes'])
        require(self.cancel in vetoes, 'missing operation fence')
        path = self.directory / 'permit.json'
        detail = load_pinned(path, permit)
        kind = detail['action']
        require((kind == 'retry') == (self.plan.get('recovery') is not None),
                'pending and fresh authorization differ')
        require(kind in (*PUBLICATIONS, 'promote', 'use-health')
                and (kind != 'use-health' or self.plan['role'] == 'health')
                and detail['issuer'] == self.plan['issuer']
                and detail['appointment'] == self.appointment and detail['decision'] == decision
                and type(detail['expires_ns']) is int, 'action not authorized')
        def deadline():
            check_time(min(self.plan['receive_until_ns'], detail['expires_ns']))
        def live():
            load_pinned(self.directory / 'appointment.json', self.appointment)
            deadline()
            load_pinned(path, permit)
            self.recheck(approved['fields']['evidence'])
            require(claim.read_ref(self.repo, self.cancel) is None, 'conflict reported')
        refs = dict(self.guards(), **vetoes)
        live()
        if kind in PUBLICATIONS:
            facts = self.directory / 'facts.json'
            target = detail['target']
            raw = claim.read_regular(facts)
            require(raw.endswith(b'\n') and digest(raw) == detail['facts_sha256'], 'facts drift')
            data = claim.decode_json(raw[:-1])
            require(data['kind'] == 'UPDATE' and data['controller'] == self.plan['subject']['controller']
                    and data['expected']['boundary'] == 'ordinary-progress'
                    and data['expected']['target_epoch'] == target
                    and data['expected']['predecessor_receipt'] == self.plan['receipt'],
                    'action is not the authorized ordinary successor')
            epoch = claim.epoch_ref(self.context, target)
            require(target == claim.next_epoch(self.plan['epoch'])
                    and refs.get(epoch) == detail['pending_epoch'], 'unbound epoch')
            refs[epoch] = detail['pending_epoch']
            if self.plan['pointer'] is None:
                ref = claim._typed_publication_ref(self.context, target)
                oid, pending, _ = claim._typed_read_intent(self.context, claim._load_typed_pair_module(), target)
                require((kind == 'retry') == (pending is not None), 'incorrect typed retry phase')
                if pending is not None:
                    require(refs[ref] == oid and pending['candidate']['manifest_sha256'] == detail['manifest_sha256']
                            and pending['candidate']['facts_sha256'] == digest(raw), 'changed typed candidate')
                refs[ref] = oid
                refs[claim.receipt_ref(self.context, target)] = None
            else:
                require((kind == 'retry') == (refs[epoch] is not None), 'incorrect retry phase')
            require(detail['reconciled_refs'] == digest(claim.git(self.repo, 'show-ref')),
                    'fresh reconciliation required')
        fields = dict(permit=permit, action=kind, vetoes=list(vetoes))
        if kind in PUBLICATIONS:
            fields['entry_ref'] = self.prefix + 'publication-entry'
            fields['publication'] = dict(target=target, predecessor=self.plan['receipt'],
                                         facts_sha256=digest(raw), manifest_sha256=detail['manifest_sha256'])
            if self.plan['pointer']:
                pointer = claim.decode_json(claim.read_blob(self.repo, self.plan['pointer'].split('@')[1]))
                generation = claim.next_epoch(pointer['projection_generation_id'])
                fields['publication'].update(
                    archive_ref='refs/implementaudit/state-archives/' + self.context['controller'] + '/' + generation,
                    canonical_facts_sha256=digest(claim.canonical(data)))
        expected_run_members = None
        if kind == 'retry' and self.plan.get('prior_disposition_sha256') is not None:
            ruling = load_pinned(self.directory / 'prior-disposition.json', self.plan['prior_disposition_sha256'])
            require(ruling.get('disposition') == 'RECONCILED_PARTIAL_PUBLICATION', 'unexpected retry disposition')
            basis = claim.read_regular(self.directory / 'prior-disposition-evidence')
            require(digest(basis) == ruling['basis_sha256'], 'changed prior disposition evidence')
            expected_run_members = claim.decode_json(basis)['population']['run_members']
        ticket = self.record('attempt', decision, fields, refs, recheck=live)
        def guarded():
            live()
            require(claim.read_ref(self.repo, self.ref) == ticket, 'attempt superseded')
            if kind in PUBLICATIONS:
                require(digest(claim.read_regular(facts)) == detail['facts_sha256'], 'changed facts')
            deadline()
            return {self.ref: ticket, **vetoes}
        try:
            guarded()
            if kind in PUBLICATIONS:
                claim.update_refs(self.context, {fields['entry_ref']: (ticket, None)}, guarded(), claim_recheck=live)
                context = dict(self.context, _receiving=guarded, _receiving_deadline=deadline, _publication_cut=refs)
                if expected_run_members is not None:
                    def admit_recovery():
                        guards = guarded()
                        lease = claim._RECEIVING_LEASE.get()
                        require(lease is not None and lease[0] is context, 'recovery admission outside its publication lease')
                        require(self._run_members() == expected_run_members,
                                'partial-effect physical state drifted before retry admission')
                        deadline()
                        # Subsequent guards cover the publisher's own newly landed bytes.
                        context['_receiving'] = guarded
                        return guards
                    context['_receiving'] = admit_recovery
                result = claim.publish_typed_pair_v1(context, facts, detail['manifest_sha256'])
            else:
                result = dict(action=kind, evidence=approved['fields']['evidence'], decision=decision,
                              authority='OBSERVATION_ONLY', subject=self.plan['subject'])
            final = self.record('received', ticket, dict(permit=permit, result=result, vetoes=list(vetoes)),
                                {**(refs if kind not in PUBLICATIONS else {}), **guarded()}, recheck=live)
            live()
            require(claim.read_refs(self.repo, vetoes) == vetoes, 'superseded after dispatch')
            return dict(record=final, result=result)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception as error:
            raise Hold('attempted effect uncertain; reconcile before any further action') from error


    def inspect(self, oid):
        record = self.current(oid)
        require(record['phase'] == 'received', 'no completed action')
        result = record['fields']['result']
        if 'evidence' in result:
            self.recheck(result['evidence'])
            check_time(self.plan['receive_until_ns'])
            permit = load_pinned(self.directory / 'permit.json', record['fields']['permit'])
            check_time(permit['expires_ns'])
        guards = dict.fromkeys(record['fields']['vetoes'])
        if 'evidence' in result:
            guards.update(self.guards())
        guards[self.ref] = oid
        require(claim.read_refs(self.repo, guards) == guards, 'superseded; reconcile effects')
        return record


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('appointment')
    parser.add_argument('receiver')
    parser.add_argument('action', choices=['enroll', 'receive', 'conflict', 'dispatch', 'inspect', 'reconcile', 'effects'])
    parser.add_argument('operands', nargs='*')
    args = parser.parse_args()
    receiver = Receiver(args.directory, args.appointment, args.receiver)
    print(json.dumps(getattr(receiver, args.action)(*args.operands)))


if __name__ == '__main__':
    main()
