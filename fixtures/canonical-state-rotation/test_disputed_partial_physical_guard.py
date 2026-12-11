"""Executable regression controls for Astra's disputed-partial physical-drift fix:
1. Migrated INTENT stray file between enroll() and dispatch() -> REFUSED (Hold)
2. Migrated POINTER stray file between enroll() and dispatch() -> REFUSED (Hold)
3. Migrated ALLOCATED / INTENT / POINTER clean disputed-partial -> PUBLISHED + BOUND_ARCHIVE_PREPARATION holds
"""
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(ROOT / "fixtures/canonical-state-rotation"))
import receiving_test as t


class DisputedPartialPhysicalGuardRegression(unittest.TestCase):
    def _setup_migrated(self, stop_at):
        f = t.Publication("test_success")
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.ready(role="health")
        if stop_at == "ARCHIVE":
            with patch.object(t.c, "_allocate_progress", side_effect=KeyboardInterrupt()):
                with self.assertRaises(KeyboardInterrupt):
                    f.dispatch()
        elif stop_at == "ALLOCATED":
            with patch.object(t.c, "complete_epoch", side_effect=KeyboardInterrupt()):
                with self.assertRaises(KeyboardInterrupt):
                    f.dispatch()
        elif stop_at == "INTENT":
            with patch.object(t.c, "_finish_publication", side_effect=KeyboardInterrupt()):
                with self.assertRaises(KeyboardInterrupt):
                    f.dispatch()
        elif stop_at == "POINTER":
            real_finish = t.c._finish_publication
            def stop_after_pointer(context, record, epoch_oid, pointer, pointer_oid, intent_oid, observation, *, pointer_landed=False):
                real_upd = t.c.update_refs
                def hook_upd(ctx, updates, guards, **kw):
                    res = real_upd(ctx, updates, guards, **kw)
                    if ctx["pointer_ref"] in updates:
                        raise KeyboardInterrupt()
                    return res
                with patch.object(t.c, "update_refs", hook_upd):
                    return real_finish(context, record, epoch_oid, pointer, pointer_oid, intent_oid, observation, pointer_landed=pointer_landed)
            with patch.object(t.c, "_finish_publication", stop_after_pointer):
                with self.assertRaises(KeyboardInterrupt):
                    f.dispatch()
        attempt = f.ref(f.r.prefix + "attempt")
        veto = f.r.conflict(f"disputed {stop_at.lower()} partial")
        snapshot = f.r.effects()
        return f, attempt, veto, snapshot

    def _successor(self, f, attempt, veto, snapshot, recovery):
        folder = f.folder / f"reg-{recovery['phase'].lower()}-{time.time_ns()}"
        folder.mkdir()
        new = t.create(folder, f.ctx, "health", f.predecessor, op="independent-subsequent")
        (folder / "facts.json").write_bytes(f.path.read_bytes())
        (folder / "prior-owner.json").write_bytes((f.r.directory / "owner.json").read_bytes())
        basis = t.c.canonical(snapshot)
        rule = dict(
            reason=f"Independent health observation; reconciled {recovery['phase']} partial.",
            disposition="RECONCILED_PARTIAL_PUBLICATION",
            issuer=new.plan["issuer"],
            previous=attempt,
            conflicts={f.r.cancel: veto},
            basis_sha256=t.gate.digest(basis),
            successor_operation=new.key,
            successor_observation=new.plan["observation_sha256"],
        )
        ruling = t.c.canonical(rule)
        (folder / "prior-disposition.json").write_bytes(ruling)
        (folder / "prior-disposition-evidence").write_bytes(basis)
        plan = dict(
            new.plan,
            pointer=f.r.plan["pointer"],
            invalidation=f.r.plan["invalidation"],
            previous=attempt,
            reconciliation=attempt,
            prior_disposition_sha256=t.gate.digest(ruling),
            recovery=recovery,
        )
        raw = t.c.canonical(plan)
        (folder / "appointment.json").write_bytes(raw)
        return t.gate.Receiver(folder, t.gate.digest(raw), plan["receiver"])

    def _permit_retry(self, f, r2, decision):
        return t.permit(
            r2, decision, "retry",
            facts_sha256=t.gate.digest(f.path.read_bytes()),
            target=f.target, pending_epoch=f.ref(f.epoch), manifest_sha256=f.manifest,
            reconciled_refs=t.gate.digest(t.c.git(f.r.repo, "show-ref")),
        )

    def test_migrated_intent_disputed_partial_refuses_post_enroll_stray_file(self):
        f, attempt, veto, snapshot = self._setup_migrated("INTENT")
        epoch_oid = f.ref(f.epoch)
        intent_oid = f.ref(t.c.publication_ref(f.ctx, f.target))
        r2 = self._successor(f, attempt, veto, snapshot, dict(phase="INTENT", epoch_oid=epoch_oid, intent_oid=intent_oid))
        decision = r2.receive(r2.enroll())
        (f.ctx["run_root"] / "state-generations" / f.target / "STRAY-POST-ENROLL.txt").write_bytes(b"stray")
        with self.assertRaises(t.gate.Hold):
            r2.dispatch(decision, self._permit_retry(f, r2, decision))
        self.assertIsNone(f.ref(f.receipt))
        self.assertEqual(f.ref(f.r.cancel), veto)

    def test_migrated_pointer_disputed_partial_refuses_post_enroll_stray_file(self):
        f, attempt, veto, snapshot = self._setup_migrated("POINTER")
        epoch_oid = f.ref(f.epoch)
        intent_oid = f.ref(t.c.publication_ref(f.ctx, f.target))
        r2 = self._successor(f, attempt, veto, snapshot, dict(phase="POINTER", epoch_oid=epoch_oid, intent_oid=intent_oid))
        decision = r2.receive(r2.enroll())
        (f.ctx["run_root"] / "state-generations" / f.target / "STRAY-POST-ENROLL.txt").write_bytes(b"stray")
        with self.assertRaises(t.gate.Hold):
            r2.dispatch(decision, self._permit_retry(f, r2, decision))
        self.assertIsNone(f.ref(f.receipt))
        self.assertEqual(f.ref(f.r.cancel), veto)

    def test_migrated_clean_phases_and_archive_hold(self):
        # Negative: BOUND_ARCHIVE_PREPARATION holds
        fa, atta, vetoa, snapa = self._setup_migrated("ARCHIVE")
        r2a = self._successor(fa, atta, vetoa, snapa, dict(phase="ARCHIVE_PREPARATION", epoch_oid=None, intent_oid=None))
        with self.assertRaises((t.gate.Hold, t.c.RotationError)):
            r2a.enroll()
        self.assertIsNone(fa.ref(fa.receipt))

        # Positive: ALLOCATED, INTENT, POINTER clean completion
        for phase in ("ALLOCATED", "INTENT", "POINTER"):
            f, attempt, veto, snapshot = self._setup_migrated(phase)
            epoch_oid = f.ref(f.epoch)
            intent_oid = None if phase == "ALLOCATED" else f.ref(t.c.publication_ref(f.ctx, f.target))
            r2 = self._successor(f, attempt, veto, snapshot, dict(phase=phase, epoch_oid=epoch_oid, intent_oid=intent_oid))
            decision = r2.receive(r2.enroll())
            res = r2.dispatch(decision, self._permit_retry(f, r2, decision))
            self.assertEqual(res["result"]["status"], "PUBLISHED")
            self.assertEqual(f.ref(f.r.cancel), veto)


if __name__ == "__main__":
    unittest.main(verbosity=2)
