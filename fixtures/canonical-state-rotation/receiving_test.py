"""Real claim repositories, Git CAS and receiver. Constructed delivery channels only."""
import contextlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claim_transaction_test as fixtures
CONTROLLER = fixtures.CONTROLLER
import native_job_owner_test as records

ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("receiving", ROOT / "scripts/native-receiving.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
c = gate.claim


def create(folder, context, role, token, op="constructed-v53"):
    subject = gate.identity(context)
    heads = c.authorities(context)
    worker = dict(host_pid=3, host_exit_code=1)
    h = role == "health"
    owner = records.owner_record() if h else records.profiled_owner()
    owner["operation"].update(operation_id=op)
    if op == "independent-subsequent":
        owner["operation"]["owner_creation_filetime"] += 1
    owner.update(operation_id=op)
    if not h:
        owner["operation"].update(cutoff_ms=60000, deadline_monotonic_ns=60000000005)
    owner["RETIRED"]["evidence"] = dict(spawn_closed_by="DRIVER_EXIT_ACCOUNTING_ZERO",
        accounting=dict(active=0,total=1),pid_list=[],pid_list_error=None,unsignaled_handles=[],
        handles_waited=1,unheld_members=0)
    status = "HEALTH_ONLY_COMPLETED" if h else "CANONICAL_ROTATION_ROTATED"
    final = records.result_fields(op=op, status=status, operation=owner["operation"], kind="FINAL")
    witness = dict(used_tokens=31,model_context_window=200)
    closed = dict(type="ValueError",reason="owned stdio interval closed")
    pointer = None if not heads["pointer"] else context["pointer_ref"]+"@"+heads["pointer"]
    plan = dict(schema="implementaudit.receiving.v1",directory=str(folder),run_id=owner["run_id"],
                operation_id=op,candidate=c.git(ROOT,"rev-parse","HEAD").decode().strip(),
                operation_sha256=gate.digest(c.canonical(owner["operation"])),
                kit=gate.delivery_identity(),receiver="fixture-receiver",issuer="fixture-issuer",
                subject=subject,role=role,receipt=token,marker=heads["marker"],pointer=pointer,
                epoch=token.split("@")[0].split("/")[-1],invalidation=heads["invalidation"],
                previous=None,receive_until_ns=time.time_ns()+300_000_000_000)
    if h:
        final.update(scope="health-only",health_turn_witness=witness,observation_complete=True,
            full_route_exercised=False,native_lease="NOT_EXERCISED",reservation="NOT_EXERCISED",
            rotation="NOT_EXERCISED",ready_publication="NOT_EXERCISED",loop_failure=closed,
            retirement=dict(disposition="WORKER_EXIT_OBSERVED",launch_sealed=True,pins_outstanding=[],
                            reasons=[],pipes=worker),
            custody=dict(first_interrupt=None,cleanup_errors=[],host_pid=3))
        plan.update(worker_exit=1,close_observation=closed,witness_sha256=gate.digest(c.canonical(witness)))
        ack = final
    else:
        final.update(stage=None,claim_result=dict(status="ROTATED",receipt_token=token,
                     pointer_token=pointer,marker_oid=heads["marker"],continuity_epoch=plan["epoch"]))
        ack = dict(status=status,stage=None,journal=str(folder/"journal.jsonl"))
    inputs = {"owner.json":records.canon(owner),"journal.jsonl":records.canon(final),
              "stdout":records.canon(ack),"stderr":b""}
    obs = dict(receiver=plan["receiver"],subject=subject,candidate=plan["candidate"],
               operation=owner["operation"],wrapper_exit=0,interruption_reported=False,
               conflict_reported=False,files={k:gate.digest(b) for k,b in inputs.items()})
    inputs["observation.json"] = c.canonical(obs)
    plan["observation_sha256"] = gate.digest(inputs["observation.json"])
    inputs["appointment.json"] = c.canonical(plan)
    for name,b in inputs.items():
        with (folder/name).open("xb") as f:
            f.write(b)
    return gate.Receiver(folder,gate.digest(inputs["appointment.json"]),plan["receiver"])


def permit(receiver, decision, action, **kwargs):
    detail = dict(issuer=receiver.plan["issuer"],appointment=receiver.appointment,
                  decision=decision,action=action,expires_ns=time.time_ns()+180_000_000_000,**kwargs)
    raw = c.canonical(detail)
    with (receiver.directory/"permit.json").open("xb") as f:
        f.write(raw)
    return gate.digest(raw)


def independent_after_disposition(case, r, token, head, conflict, **extra):
    folder = r.directory / 'independent'
    folder.mkdir()
    new = create(folder, r.context, 'health', token, op='independent-subsequent')
    plan = dict(new.plan, previous=head, reconciliation=head, **extra)
    def appoint():
        raw = c.canonical(plan)
        (folder / 'appointment.json').write_bytes(raw)
        return gate.Receiver(folder, gate.digest(raw), plan['receiver'])
    with case.assertRaises((gate.Hold, OSError)):
        appoint().enroll()
    (folder / 'prior-owner.json').write_bytes((r.directory / 'owner.json').read_bytes())
    basis = b'Constructed independent observation with a distinct operation identity.'
    ruling = dict(reason='New observation does not rely on the disputed delivery.',
                  disposition='NO_RELIANCE_ON_PRIOR_OPERATION', issuer=plan['issuer'],
                  previous=head, conflicts={r.cancel:conflict}, basis_sha256=gate.digest(basis),
                  successor_operation=new.key, successor_observation=plan['observation_sha256'])
    raw = c.canonical(ruling)
    plan['prior_disposition_sha256'] = gate.digest(raw)
    (folder / 'prior-disposition.json').write_bytes(raw)
    (folder / 'prior-disposition-evidence').write_bytes(basis)
    if extra.get('completed_readback'):
        with case.assertRaisesRegex(gate.Hold, 'unresolved prior conflict'):
            appoint().enroll()
        ruling['disposition'] = 'RECONCILED_CURRENT_PUBLICATION'
        raw = c.canonical(ruling)
        plan['prior_disposition_sha256'] = gate.digest(raw)
        (folder / 'prior-disposition.json').write_bytes(raw)
    new = appoint()
    decision = new.receive(new.enroll())
    key = permit(new, decision, 'use-health')
    new.inspect(new.dispatch(decision, key)['record'])
    return new


class Receiving(unittest.TestCase):
    def setup_case(self, role):
        subject = fixtures.RealHelperIntegration()
        self.addCleanup(subject.doCleanups)
        if os.name == 'nt':
            # The fixture's two different console producers use LF and CRLF.
            # Normalize only that comparison, never source or evidence bytes.
            check = subject.assertEqual
            def compare(first, second, *args):
                if (isinstance(first, bytes) and first.startswith(b'refs/implementaudit/continuity-receipts/')
                        and first.endswith(b'\n') and second == first[:-1] + b'\r\n'):
                    second = first
                check(first, second, *args)
            subject.assertEqual = compare
        subject.setUp()
        token = (subject.rotate()["receipt_token"] if role == "rotation" else subject.fixture.receipt)
        self.context = c.discover(CONTROLLER)
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.receiver = create(self.folder,self.context,role,token)
        self.pending = self.receiver.enroll()

    def ref(self, name):
        return c.read_ref(self.context["repo"],self.receiver.prefix+name)

    def check_role(self, role):
        self.setup_case(role)
        r = self.receiver
        rejected = []
        def refused(name, fn):
            with self.assertRaises((gate.Hold, OSError, c.RotationError, gate.join.Invalid)):
                fn()
            self.assertIsNone(self.ref("received"))
            self.assertIsNone(self.ref("attempt"))
            rejected.append(name)
        refused("no-decision",lambda:r.dispatch(self.pending,"0"*64))
        refused("wrong actor",lambda:gate.Receiver(self.folder,r.appointment,"different"))
        for name in gate.INPUTS:
            p=self.folder/name
            b=p.read_bytes()
            p.unlink()
            try:
                refused("missing "+name,lambda:r.receive(self.pending))
            finally:
                p.write_bytes(b)
        def alter(name,value,reason):
            p=self.folder/name
            b=p.read_bytes()
            p.write_bytes(value)
            try:
                refused(reason,lambda:r.receive(self.pending))
            finally:
                p.write_bytes(b)
        alter("stderr",b"conflict","stderr")
        alter("stdout",b"{}","ack")
        for k,v in [("interruption_reported",True),("interruption_reported",None),
                    ("conflict_reported",True),("wrapper_exit",1),("subject",{}),("operation",{})]:
            obj=json.loads((self.folder/"observation.json").read_bytes())
            obj[k]=v
            alter("observation.json",c.canonical(obj),str((k,v)))
        obj=json.loads((self.folder/"owner.json").read_bytes())
        obj["driver"]["exit_code"]=1
        alter("owner.json",records.canon(obj),"driver")
        approved=r.receive(self.pending)
        action="use-health" if role=="health" else "promote"
        key=permit(r,approved,action)
        refused("stale-decision",lambda:r.dispatch(self.pending,key))
        out=r.dispatch(approved,key)
        self.assertEqual(out["record"],self.ref("received"))
        self.assertEqual(r.inspect(out["record"])["fields"]["result"]["action"],action)
        with self.assertRaises(gate.Hold):
            r.dispatch(approved,key)
        r.conflict("reported after dispatch")
        with self.assertRaises(gate.Hold):
            r.inspect(out["record"])
        self.assertEqual(out["record"],self.ref("received"))
        print(json.dumps(dict(role=role,held=rejected,release=out["record"],late="superseded")),flush=True)

    def test_supersession_survives_restored_bytes(self):
        self.setup_case("health")
        r=self.receiver
        decision=r.receive(self.pending)
        key=permit(r,decision,"use-health")
        path=self.folder/"observation.json"
        original=path.read_bytes()
        path.write_bytes(c.canonical(dict(json.loads(original),interruption_reported=True)))
        with self.assertRaises(gate.Hold):
            r.dispatch(decision,key)
        self.assertTrue(self.ref("conflict"))
        self.assertTrue(r.reconcile()["observed"][r.cancel])
        path.write_bytes(original)
        with self.assertRaises(gate.Hold):
            r.dispatch(decision,key)
        self.assertIsNone(self.ref("attempt"))
        self.assertIsNone(self.ref("received"))

    def test_historical_disposition_is_separate_and_scoped(self):
        self.setup_case('health')
        r = self.receiver
        decision = r.receive(self.pending)
        key = permit(r, decision, 'use-health')
        head = r.dispatch(decision, key)['record']
        conflict = r.conflict('later conflict on original observation')
        independent_after_disposition(self, r, r.plan['receipt'], head, conflict)
        self.assertEqual(c.read_ref(r.repo, r.cancel), conflict)
        with self.assertRaises(gate.Hold):
            r.inspect(head)

    def test_interrupted_health_release(self):
        self.check_unreleased('health', 'use-health')

    def test_interrupted_promotion(self):
        self.check_unreleased('rotation', 'promote')

    def check_unreleased(self, role, action):
        self.setup_case(role)
        r = self.receiver
        decision = r.receive(self.pending)
        key = permit(r, decision, action)
        original = r.record
        def stop(phase, *args, **kwargs):
            if phase == 'received':
                raise InterruptedError('before observation release')
            return original(phase, *args, **kwargs)
        with patch.object(r, 'record', stop), self.assertRaises(gate.Hold):
            r.dispatch(decision, key)
        snapshot = r.effects()
        previous = snapshot['reconciliation']
        self.assertEqual(previous['effect'], 'NO_RECEIVED_RELEASE_AT_THIS_CUT')
        self.assertIn(r.prefix + 'attempt', snapshot['population']['refs'])
        self.assertNotIn(r.prefix + 'received', snapshot['population']['refs'])
        with self.assertRaises(gate.Hold):
            r.dispatch(decision, key)
        folder = r.directory / 'reappointed'
        folder.mkdir()
        for name in gate.INPUTS:
            (folder / name).write_bytes((r.directory / name).read_bytes())
        plan = dict(r.plan, directory=str(folder), previous=previous['head'], reconciliation=previous['head'],
                    interrupted=dict(appointment=r.appointment, phase='attempt'))
        raw = c.canonical(plan)
        (folder / 'appointment.json').write_bytes(raw)
        new = gate.Receiver(folder, gate.digest(raw), plan['receiver'])
        fresh = new.receive(new.enroll())
        release = new.dispatch(fresh, permit(new, fresh, action))
        self.assertEqual(new.inspect(release['record'])['fields']['result']['action'], action)

    def test_health(self):
        self.check_role("health")

    def test_rotation(self):
        self.check_role("rotation")



class PrePointerLeaf(unittest.TestCase):
    """The claim owner receives real refs and replaces only eligible physical leaves."""
    def test_landed_leaf_and_cancelled_remainder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            ctx = dict(repo=root, run_root=root, controller='leaf', _progress_leaves=True)
            (root / '.IMPLEMENTAUDIT').mkdir()
            expected = {None}
            write = lambda name: c._typed_replace_run_file(ctx, name, expected, b'new')
            self.assertEqual(write('first'), 'WRITTEN')
            ref = c.receiving_ref(ctx)
            oid = c.write_blob(ctx, b'pending')
            c.git(root, 'update-ref', ref, oid, '0' * 40)
            with self.assertRaises(c.TypedPublicationRefusal):
                write('second')
            self.assertEqual((root / 'first').read_bytes(), b'new')
            self.assertFalse((root / 'second').exists())
            self.assertFalse(list(root.glob('.typed-pair-*.tmp')))
            ctx['_receiving'] = lambda: {ref: oid}
            def expired():
                self.assertTrue(list(root.glob('.typed-pair-*.tmp')))
                raise gate.Hold('expired')
            ctx['_receiving_deadline'] = expired
            with self.assertRaisesRegex(gate.Hold, 'expired'):
                write('second')
            self.assertFalse((root / 'second').exists())
            self.assertFalse(list(root.glob('.typed-pair-*.tmp')))
            ctx['_receiving_deadline'] = lambda: None
            self.assertEqual(write('second'), 'WRITTEN')
            self.assertEqual((root / 'second').read_bytes(), b'new')


class Publication(unittest.TestCase):
    def setUp(self):
        import typed_publication_test as typed
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(typed, "HERE", self.folder))
        self.addCleanup(typed.tearDownModule)
        s = typed.TypedRepo(self)
        self.addCleanup(s.close)
        self.enterContext(contextlib.chdir(s.repo))
        self.subject = s
        history = {"STATE":[typed.history_record("fixture-1","Historical observation. "*6400)],"ROADMAP":[]}
        initial = s.initial_facts(history=history)
        initial["groups"]["ROADMAP"]["planning"]["action_selection"]["selected"] = [
            initial["groups"]["STATE"]["continuation"]["next_action"]]
        *_, result = s.publish_initial(initial)
        self.ctx = context = c.discover(typed.CONTROLLER)
        self.target = "G0002"
        if not self._testMethodName.startswith('test_pre_pointer'):
            result = c.run_canonical_rotation_v1(context, s.run/"owner-map.json",
                     c.projection_helper().calibration_contract_v1(),successor_output_profile="pooled-pair-v1")
            self.assertEqual(result["status"],"ROTATED")
            self.target = "G0003"
        pred = c.resolve_predecessor(context)
        expected = {k:pred[k] for k in ("head","tree","controller_oid","run_root_identity","claim_id","invalidation_oid")}
        expected["invalidation_oid"] = c.authorities(context)["invalidation"]
        expected.update(target_epoch=self.target,boundary="ordinary-progress",predecessor_receipt=result["receipt_token"])
        edit = dict(op="replace",pointer="/STATE/payload/continuation/value/next_action",
                    expected_sha256=gate.digest(c.canonical(pred["exact_next_action"])),
                    value="Review the outstanding test observation.")
        mirror = dict(edit,pointer="/ROADMAP/payload/planning/value/action_selection/selected/0")
        facts = dict(schema="implementaudit.typed-pair-facts.v1",controller=typed.CONTROLLER,
                     kind="UPDATE",expected=expected,changes=[edit,mirror],work_graph="UNCHANGED",evidence="UNCHANGED")
        if self.target == 'G0002':
            state = json.loads((s.run / 'STATE.md').read_bytes().split(b'\n')[16])
            lines = state['payload']['native_guards']['value']['lines']
            index = max(i for i, line in enumerate(lines) if line.startswith('| G0001 |'))
            row = '| G0002 | ordinary-progress | not measured | actual source `%s` / `%s` | yes | fixture progress |' % (pred['head'], pred['tree'])
            facts['native_line_edits'] = dict(STATE=[dict(op='insert_after', index=index,
                                                          expected_line=lines[index], line=row)], ROADMAP=[])
        self.path=self.folder/"facts.json"
        self.path.write_bytes(typed.raw_facts(facts))
        preview=self.folder/"preview"
        preview.mkdir()
        self.manifest=c.prepare_typed_pair_v1(context,self.path,preview)["manifest_sha256"]
        self.epoch=c.epoch_ref(context,self.target)
        self.receipt=c.receipt_ref(context,self.target)
        self.predecessor=result["receipt_token"]
        self.next_action=edit["value"]

    def ready(self, role="rotation"):
        r=create(self.folder,self.ctx,role,self.predecessor)
        self.r=r
        self.pending=r.enroll()
        self.assertIsNone(self.ref(self.epoch))
        self.decision=r.receive(self.pending)
        self.key=permit(r,self.decision,"publish",facts_sha256=gate.digest(self.path.read_bytes()),
                        target=self.target,pending_epoch=None,manifest_sha256=self.manifest,
                        reconciled_refs=gate.digest(c.git(r.repo,"show-ref")))

    def ref(self,name):
        return c.read_ref(self.ctx["repo"],name)

    def dispatch(self):
        return self.r.dispatch(self.decision,self.key)

    def test_receiver_loss_after_attempt(self):
        self.ready()
        original=self.r.record
        def stop(phase,*args,**kwargs):
            result=original(phase,*args,**kwargs)
            if phase=="attempt":
                raise SystemExit(73)
            return result
        with patch.object(self.r,"record",stop),self.assertRaises(SystemExit):
            self.dispatch()
        self.assertIsNotNone(self.ref(self.r.prefix+"attempt"))
        cut = self.r.effects()
        self.assertEqual(cut['reconciliation']['effect'], 'NO_PUBLICATION_ENTRY_AT_THIS_CUT')
        self.assertNotIn(self.r.prefix + 'publication-entry', cut['population']['refs'])
        self.assertEqual(self.r.reconcile()["record"]["phase"],"attempt")
        self.assertIsNone(self.ref(self.epoch))
        with self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertIsNone(self.ref(self.epoch))

    def test_conflicted_unentered_publication(self):
        self.ready(role='health')
        record = self.r.record
        def stop(phase, *args, **kwargs):
            result = record(phase, *args, **kwargs)
            if phase == 'attempt':
                raise KeyboardInterrupt()
            return result
        with patch.object(self.r, 'record', stop), self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        attempt = self.ref(self.r.prefix+'attempt')
        conflict = self.r.conflict('disputed observation before publisher entry')
        independent_after_disposition(self, self.r, self.predecessor, attempt, conflict)
        self.assertEqual(self.ref(self.r.cancel), conflict)
        self.assertIsNone(self.ref(self.receipt))
        self.assertIsNone(self.ref(self.r.prefix+'publication-entry'))
        with self.assertRaises(gate.Hold):
            self.dispatch()

    def test_fresh_recovery_requires_reconciliation(self):
        class Interrupted(BaseException):
            pass
        original=c.update_refs
        def stop(ctx,updates,*args,**kw):
            value=original(ctx,updates,*args,**kw)
            if self.epoch in updates:
                raise Interrupted()
            return value
        with patch.object(c,"update_refs",stop),self.assertRaises(Interrupted):
            c.publish_typed_pair_v1(self.ctx,self.path,self.manifest)
        oid=self.ref(self.epoch)
        self.assertTrue(oid)
        self.assertIsNone(self.ref(self.receipt))
        r=create(self.folder,self.ctx,"health",self.predecessor)
        plan=dict(r.plan,recovery=dict(phase="ALLOCATED",epoch_oid=oid,intent_oid=None))
        raw=c.canonical(plan)
        (self.folder/"appointment.json").write_bytes(raw)
        r=gate.Receiver(self.folder,gate.digest(raw),plan["receiver"])
        decision=r.receive(r.enroll())
        with self.assertRaises(c.TypedPublicationRefusal):
            c.publish_typed_pair_v1(self.ctx,self.path,self.manifest)
        self.assertIsNone(self.ref(self.receipt))
        key=permit(r,decision,"retry",facts_sha256=gate.digest(self.path.read_bytes()),
                   target="G0003",pending_epoch=oid,manifest_sha256=self.manifest,
                   reconciled_refs=gate.digest(c.git(r.repo,"show-ref")))
        result=r.dispatch(decision,key)
        self.assertEqual(self.ref(self.epoch),oid)
        self.assertEqual(result["result"]["receipt_token"],c.require_current_generation_join_v1(self.ctx)["receipt_token"])

    def test_enrolled_allocation_recovery(self):
        self.check_enrolled_recovery(False)

    def test_pre_pointer_enrolled_recovery(self):
        self.check_enrolled_recovery(True)

    def test_pre_pointer_enrolled_foreign_invalidation(self):
        self.check_enrolled_recovery(True, preempt=True)

    def check_enrolled_recovery(self, typed, *, preempt=False):
        self.ready(role='health')
        cut = c._typed_publication_ref(self.ctx, self.target) if typed else self.epoch
        original = c.update_refs
        class Interrupted(BaseException):
            pass
        def interrupt(ctx, updates, *args, **kwargs):
            result = original(ctx, updates, *args, **kwargs)
            if cut in updates:
                raise Interrupted()
            return result
        with patch.object(c, 'update_refs', interrupt), self.assertRaises(Interrupted):
            self.dispatch()
        attempt = self.ref(self.r.prefix + 'attempt')
        self.assertEqual(self.r.reconcile()['head'], attempt)
        self.assertIsNone(self.ref(self.receipt))
        effect = self.r.effects()['reconciliation']['effect']
        self.assertEqual(effect, 'BOUND_TYPED_INTENT' if typed else 'BOUND_ALLOCATED')
        allocation = self.ref(cut)
        self.assertTrue(allocation)
        folder = self.folder / 'recovery'
        folder.mkdir()
        for name in (*gate.INPUTS, 'facts.json'):
            (folder / name).write_bytes((self.folder / name).read_bytes())
        plan = dict(self.r.plan, directory=str(folder), previous=attempt, reconciliation=attempt,
                    interrupted=dict(appointment=self.r.appointment, phase='attempt'),
                    recovery=(dict(phase='TYPED_INTENT', intent_oid=allocation) if typed else
                              dict(phase='ALLOCATED', epoch_oid=allocation, intent_oid=None)))
        raw = c.canonical(plan)
        (folder / 'appointment.json').write_bytes(raw)
        changes = [dict(issuer='different-issuer')]
        if typed:
            changes.append(dict(invalidation=self.ref(self.ctx['invalidation_ref'])))
        for substitution in changes:
            other = c.canonical(dict(plan, **substitution))
            (folder / 'appointment.json').write_bytes(other)
            with self.assertRaisesRegex(gate.Hold, 'unrelated or resolved interruption'):
                gate.Receiver(folder, gate.digest(other), plan['receiver']).enroll()
            self.assertEqual(self.ref(self.r.ref), attempt)
        (folder / 'appointment.json').write_bytes(raw)
        r = gate.Receiver(folder, gate.digest(raw), plan['receiver'])
        if preempt:
            result = self.subject.claim('--invalidate-continuity', self.ctx['controller'], '--boundary',
                                        'manual-resume', '--event', 'separate-fixture-episode')
            self.assertEqual(result.returncode, 0, result.stderr)
            with self.assertRaises(gate.Hold):
                r.enroll()
            self.assertEqual(self.ref(self.r.ref), attempt)
            self.assertEqual(self.ref(cut), allocation)
            self.assertIsNone(self.ref(self.receipt))
            return
        decision = r.receive(r.enroll())
        self.assertNotEqual(r.prefix, self.r.prefix)
        key = permit(r, decision, 'retry', facts_sha256=gate.digest(self.path.read_bytes()),
                     target=self.target, pending_epoch=None if typed else allocation, manifest_sha256=self.manifest,
                     reconciled_refs=gate.digest(c.git(r.repo, 'show-ref')))
        result = r.dispatch(decision, key)
        self.assertEqual(result['result']['receipt_token'], self.receipt + '@' + self.ref(self.receipt))
        if not typed:
            self.assertEqual(result['result']['receipt_token'], c.require_current_generation_join_v1(self.ctx)['receipt_token'])
        self.assertEqual(self.ref(cut), allocation)
        self.assertEqual(self.ref(self.r.prefix + 'attempt'), attempt)
        with self.assertRaises(gate.Hold):
            r.dispatch(decision, key)

    def test_pre_pointer_partial_and_fresh_discrimination(self):
        class Interrupted(BaseException):
            pass
        ref = c._typed_publication_ref(self.ctx, self.target)
        original = c._typed_replace_run_file
        effects = []
        def cut(ctx, name, allowed, raw):
            result = original(ctx, name, allowed, raw)
            if result == 'WRITTEN':
                effects.append(name)
                raise Interrupted()
            return result
        with patch.object(c, '_typed_replace_run_file', cut), self.assertRaises(Interrupted):
            c.publish_typed_pair_v1(self.ctx, self.path, self.manifest)
        oid = self.ref(ref)
        self.assertTrue(oid)
        self.assertEqual(len(effects), 1)
        self.assertIsNone(self.ref(self.receipt))
        r = create(self.folder, self.ctx, 'health', self.predecessor)
        decision = r.receive(r.enroll())
        kw = dict(target=self.target, pending_epoch=None, manifest_sha256=self.manifest,
                  facts_sha256=gate.digest(self.path.read_bytes()))
        fresh = permit(r, decision, 'publish', **kw, reconciled_refs=gate.digest(c.git(r.repo, 'show-ref')))
        with self.assertRaisesRegex(gate.Hold, 'incorrect typed retry phase'):
            r.dispatch(decision, fresh)
        self.assertIsNone(self.ref(r.prefix + 'attempt'))
        folder = self.folder / 'recovery'
        folder.mkdir()
        for name in (*gate.INPUTS, 'facts.json'):
            (folder / name).write_bytes((self.folder / name).read_bytes())
        plan = dict(r.plan, directory=str(folder), previous=decision, reconciliation=decision,
                    interrupted=dict(appointment=r.appointment, phase='affirmed'),
                    recovery=dict(phase='TYPED_INTENT', intent_oid=oid))
        raw = c.canonical(plan)
        (folder / 'appointment.json').write_bytes(raw)
        retry = gate.Receiver(folder, gate.digest(raw), plan['receiver'])
        decision = retry.receive(retry.enroll())
        key = permit(retry, decision, 'retry', **kw, reconciled_refs=gate.digest(c.git(r.repo, 'show-ref')))
        result = retry.dispatch(decision, key)
        self.assertEqual(self.ref(ref), oid)
        self.assertEqual(result['result']['receipt_token'], self.receipt + '@' + self.ref(self.receipt))

    def test_pre_pointer_conflict_withholds_remaining_files(self):
        self.ready(role='health')
        original = c._typed_replace_run_file
        landed = []
        def report(ctx, name, allowed, raw):
            result = original(ctx, name, allowed, raw)
            if result == 'WRITTEN':
                landed.append((name, raw))
                if len(landed) == 1:
                    self.r.conflict('disputed observation between physical replacements')
            return result
        with patch.object(c, '_typed_replace_run_file', report), self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(len(landed), 1)
        name, raw = landed[0]
        self.assertEqual((self.subject.run / name).read_bytes(), raw)
        self.assertTrue(self.ref(self.r.cancel))
        self.assertTrue(self.ref(c._typed_publication_ref(self.ctx, self.target)))
        self.assertIsNone(self.ref(self.receipt))

    def test_pre_pointer_independently_authorized_rotation_after_release(self):
        r = create(self.folder, self.ctx, 'health', self.predecessor)
        decision = r.receive(r.enroll())
        permit_id = permit(r, decision, 'use-health')
        r.inspect(r.dispatch(decision, permit_id)['record'])
        # Separate constructed rotation authority. Its threshold derives from the pair.
        result = c.run_canonical_rotation_v1(self.ctx, self.subject.run / 'owner-map.json',
                                             c.projection_helper().calibration_contract_v1())
        self.assertEqual(result['status'], 'ROTATED')
        self.assertEqual(c.require_current_generation_join_v1(self.ctx)['receipt_token'], result['receipt_token'])

    def test_pre_pointer_superseding_rotation_conflict(self):
        r = create(self.folder, self.ctx, 'health', self.predecessor)
        decision = r.receive(r.enroll())
        key = permit(r, decision, 'use-health')
        r.inspect(r.dispatch(decision, key)['record'])
        original = c._dg18_maintenance_effect_v1
        reports = []
        def before_archive(ctx, method, *args, **kwargs):
            result = original(ctx, method, *args, **kwargs)
            if method == 'read_selected_dg18_rotation_hold_v1' and not reports:
                reports.append(r.conflict('report received before superseding archive'))
            return result
        def archives():
            return c.git(r.repo, 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit/state-archives/')
        before = archives()
        with patch.object(c, '_dg18_maintenance_effect_v1', before_archive), self.assertRaisesRegex(
                c.projection_helper().RotationError, r.cancel):
            c.run_canonical_rotation_v1(self.ctx, self.subject.run / 'owner-map.json',
                                        c.projection_helper().calibration_contract_v1())
        self.assertEqual(len(reports), 1)
        self.assertEqual(archives(), before)
        self.assertIsNone(self.ref(self.receipt))

    def test_pre_pointer_disputed_partial_needs_complete_census(self):
        self.check_disputed_partial(False)

    def test_pre_pointer_drift_at_retry_admission(self):
        self.check_disputed_partial(True)

    def check_disputed_partial(self, drift):
        self.ready(role='health')
        original = c._typed_replace_run_file
        landed = []
        def interrupt(ctx, name, allowed, raw):
            status = original(ctx, name, allowed, raw)
            if status == 'WRITTEN':
                landed.append((name, raw))
                raise KeyboardInterrupt()
            return status
        with patch.object(c, '_typed_replace_run_file', interrupt), self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        self.assertEqual(len(landed), 1)
        r = self.r
        attempt = self.ref(r.prefix+'attempt')
        veto = r.conflict('original health delivery disputed after T2')
        snapshot = r.effects()
        self.assertEqual(snapshot['reconciliation']['effect'], 'BOUND_TYPED_INTENT')
        name, raw = landed[0]
        self.assertEqual(snapshot['population']['run_members'][name]['sha256'], gate.digest(raw))
        intent = self.ref(c._typed_publication_ref(self.ctx, self.target))
        folder = self.folder/'replacement'
        folder.mkdir()
        new = create(folder, self.ctx, 'health', self.predecessor, op='independent-subsequent')
        for filename, value in [('facts.json', self.path.read_bytes()),
                                ('prior-owner.json', (r.directory/'owner.json').read_bytes())]:
            (folder/filename).write_bytes(value)
        plan = dict(new.plan, previous=attempt, reconciliation=attempt,
                    recovery=dict(phase='TYPED_INTENT', intent_oid=intent))
        def appointment(basis):
            rule = dict(reason='Independent health observation; verify the exact landed files and typed cut.',
                        disposition='RECONCILED_PARTIAL_PUBLICATION', issuer=plan['issuer'],
                        previous=attempt, conflicts={r.cancel:veto}, basis_sha256=gate.digest(basis),
                        successor_operation=new.key, successor_observation=plan['observation_sha256'])
            ruling = c.canonical(rule)
            (folder/'prior-disposition.json').write_bytes(ruling)
            (folder/'prior-disposition-evidence').write_bytes(basis)
            raw = c.canonical(dict(plan, prior_disposition_sha256=gate.digest(ruling)))
            (folder/'appointment.json').write_bytes(raw)
            return gate.Receiver(folder, gate.digest(raw), plan['receiver'])
        with self.assertRaisesRegex(gate.Hold, 'partial-effect census differs'):
            appointment(b'changed name alone').enroll()
        self.assertEqual(self.ref(r.ref), attempt)
        receiver = appointment(c.canonical(snapshot))
        decision = receiver.receive(receiver.enroll())
        key = permit(receiver, decision, 'retry', facts_sha256=gate.digest(self.path.read_bytes()),
                     target=self.target, pending_epoch=None, manifest_sha256=self.manifest,
                     reconciled_refs=gate.digest(c.git(r.repo,'show-ref')))
        if drift:
            leaf = self.subject.run / name
            publish = c.publish_typed_pair_v1
            def changed(ctx, *args):
                # A new physical object can carry the already-valid bytes and mode.
                before = leaf.stat()
                temporary = leaf.with_name('fixture-replacement.tmp')
                temporary.write_bytes(leaf.read_bytes())
                temporary.chmod(before.st_mode)
                os.replace(temporary, leaf)
                self.assertNotEqual(leaf.stat().st_ino, before.st_ino)
                return publish(ctx, *args)
            with patch.object(c, 'publish_typed_pair_v1', changed), self.assertRaises(gate.Hold) as stopped:
                receiver.dispatch(decision, key)
            self.assertIn('physical state drifted', str(stopped.exception.__cause__))
            self.assertIsNone(self.ref(self.receipt))
            self.assertEqual(self.ref(c._typed_publication_ref(self.ctx,self.target)),intent)
            self.assertEqual((self.subject.run/name).read_bytes(), landed[0][1])
            self.assertTrue(self.ref(receiver.prefix+'publication-entry'))
            return
        result = receiver.dispatch(decision,key)
        self.assertEqual(result['result']['receipt_token'], self.receipt+'@'+self.ref(self.receipt))
        self.assertEqual(self.ref(r.cancel),veto)
        self.assertEqual(self.ref(r.prefix+'attempt'),attempt)
        self.assertEqual(self.ref(c._typed_publication_ref(self.ctx,self.target)),intent)
        self.assertEqual((self.subject.run/name).read_bytes(), landed[0][1])

    def test_pre_pointer_fresh(self):
        self.ready(role='health')
        result = self.dispatch()
        self.assertEqual(result['result']['receipt_token'], self.receipt + '@' + self.ref(self.receipt))

    def test_dependent_rotation_and_readback_while_enrolled(self):
        # A real unresolved decision prevents starting another canonical rotation.
        # Looking up the already-current result remains available.
        self.ready()
        before = c.git(self.ctx['repo'], 'show-ref')
        with self.assertRaisesRegex(c.TypedPublicationRefusal, 'RECEIVING_REQUIRED'):
            c.run_canonical_rotation_v1(self.ctx, self.subject.run / 'owner-map.json',
                                        c.projection_helper().calibration_contract_v1())
        self.assertEqual(c.recover_rotation_v1(self.ctx)['status'], 'ALREADY_CURRENT')
        self.assertEqual(c.git(self.ctx['repo'], 'show-ref'), before)
        self.assertEqual(self.r.reconcile()['head'], self.decision)

    def test_archive_expiry_before_publication(self):
        self.ready()
        helper = c.projection_helper()
        original = helper._publish_progress_archive
        captured = []
        def expire(repo, pred, ref, oid, extra):
            if pred is None:
                return original(repo, pred, ref, oid, extra)
            captured.append(ref)
            with patch.object(gate, 'check_time', side_effect=gate.Hold('expired')):
                original(repo, pred, ref, oid, extra)
        with patch.object(helper, '_publish_progress_archive', expire), self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(len(captured), 1)
        self.assertIsNone(self.ref(captured[0]))
        self.assertIsNone(self.ref(self.epoch))
        self.assertIsNone(self.ref(self.receipt))
        self.assertEqual(self.r.reconcile()['record']['phase'], 'attempt')

    def test_report_before_draft_creation(self):
        self.ready()
        helper = c.projection_helper()
        original = helper._write_preparation_draft_v1
        directories = []
        def report(root, generation, *args, **kwargs):
            folder = root / 'state-generations' / generation / 'draft'
            directories.append(folder)
            self.assertFalse(folder.exists())
            self.r.conflict('reported before draft creation')
            return original(root, generation, *args, **kwargs)
        with patch.object(helper, '_write_preparation_draft_v1', report), self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(len(directories), 1)
        self.assertFalse(directories[0].exists())
        self.assertIsNone(self.ref(self.receipt))
        self.assertEqual(self.r.reconcile()['effect'], 'BOUND_ARCHIVE_PREPARATION')

    def test_success(self):
        self.ready()
        with self.assertRaises(c.TypedPublicationRefusal):
            c.publish_typed_pair_v1(self.ctx,self.path,self.manifest)
        self.assertIsNone(self.ref(self.epoch))
        result=self.dispatch()
        joined=c.require_current_generation_join_v1(self.ctx)
        self.assertEqual(joined["receipt_token"],result["result"]["receipt_token"])
        self.assertEqual(joined["pointer"]["exact_next_action"],self.next_action)
        self.assertEqual(result["record"],self.ref(self.r.prefix+"received"))
        print("real ordinary receipt and exact action verified",flush=True)

    def test_cancel_at_git(self):
        self.ready()
        original=c.git_process
        observed=[]
        def race(repo,*args,**kw):
            if args[:2]==("update-ref","--stdin") and (b"update "+self.epoch.encode()+b"\0") in kw["input_bytes"] and not observed:
                observed.append(self.r.conflict("delivered after local check, before Git commit"))
            return original(repo,*args,**kw)
        with patch.object(c,"git_process",race),self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(len(observed),1)
        self.assertIsNone(self.ref(self.epoch))
        self.assertIsNone(self.ref(self.receipt))
        self.assertIsNone(self.ref(self.r.prefix+"received"))
        self.assertIsNotNone(self.ref(self.r.prefix+"attempt"))
        cut = self.r.effects()
        self.assertEqual(cut['reconciliation']['effect'], 'BOUND_ARCHIVE_PREPARATION')
        self.assertIn(self.r.prefix + 'publication-entry', cut['population']['refs'])
        self.assertEqual(self.r.reconcile()["record"]["phase"],"attempt")

    def test_conflict_after_effect(self):
        self.check_terminal(False)

    def test_pre_pointer_completed_readback(self):
        self.check_terminal(True)

    def check_terminal(self, typed):
        self.ready("health")
        original=c.update_refs
        observed=[]
        def race(ctx,updates,*args,**kw):
            result=original(ctx,updates,*args,**kw)
            if self.receipt in updates:
                observed.append(self.r.conflict("received after terminal receipt CAS"))
            return result
        with patch.object(c,"update_refs",race),self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(len(observed),1)
        self.assertIsNotNone(self.ref(self.receipt))
        self.assertEqual(self.r.reconcile()["observed"][self.receipt],self.ref(self.receipt))
        self.assertIsNone(self.ref(self.r.prefix+"received"))
        self.assertEqual(self.r.reconcile()['effect'], 'COMPLETED_READBACK_ONLY')
        before=c.git(self.ctx["repo"],"show-ref")
        if not typed:
            self.assertEqual(c.require_current_generation_join_v1(self.ctx)["pointer"]["exact_next_action"],self.next_action)
        snap = self.r.effects()
        self.assertIn('STATE.md', snap['population']['run_members'])
        cut = snap['reconciliation']
        binding = cut['record']['fields']['publication']
        for key in ('manifest_sha256', 'facts_sha256', 'predecessor'):
            with self.subTest(key=key):
                self.assertFalse(self.r.completed(dict(binding, **{key: 'foreign'}), cut['observed']))
        with self.assertRaises(gate.Hold):
            self.dispatch()
        self.assertEqual(before,c.git(self.ctx["repo"],"show-ref"))
        attempt = self.ref(self.r.prefix + 'attempt')
        token = self.receipt + '@' + self.ref(self.receipt)
        independent_after_disposition(self, self.r, token, attempt, self.ref(self.r.cancel),
                                      completed_readback=attempt)
        self.assertEqual(self.ref(self.r.prefix + 'attempt'), attempt)
        self.assertEqual(self.ref(self.receipt), token.split('@')[1])




if __name__ == "__main__":
    if len(sys.argv) > 1:
        unittest.main(verbosity=2)
    # Each case owns its original process lifetime and unmodified peak bound.
    # Do not accumulate unrelated fixtures or reset a running operation.
    tests = [suite.__name__ + "." + method for suite in (PrePointerLeaf, Receiving, Publication)
             for method in unittest.defaultTestLoader.getTestCaseNames(suite)]
    failures = []
    for name in tests:
        rc = subprocess.run([sys.executable, "-X", "utf8", "-B",
                             str(Path(__file__).resolve()), name], timeout=600).returncode
        if rc:
            failures.append(name)
    print(json.dumps(dict(attempted=tests, failures=failures)))
    raise SystemExit(bool(failures))
