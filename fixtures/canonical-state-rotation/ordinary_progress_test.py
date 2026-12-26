"""Pure A1 controls. No claim execution, issuer, or protected subject."""
import importlib.util
from pathlib import Path
import unittest
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ordinary_typed", ROOT / "skills/implementaudit/scripts/canonical_typed_pair.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


class OrdinaryProgress(unittest.TestCase):
    def setUp(self):
        self.token = "refs/implementaudit/continuity-receipts/test/G0001@" + "a" * 40
        self.facts = {"kind": "UPDATE", "controller": "test", "changes": [{"op": "replace"}],
                      "expected": {"boundary": "ordinary-progress", "invalidation_oid": None,
                                   "predecessor_receipt": self.token, "target_epoch": "G0002"}}
        self.obs = {"controller": "test", "controller_oid": "b" * 40, "claim_id": "c" * 32,
                    "facts_raw": b"explicit authored facts", "invalidation": None, "pending_intent": None,
                    "predecessor": {"receipt_token": self.token,
                                    "receipt": {"continuity_epoch": "G0001", "invalidation_oid": "none"}}}

    def test_progress_facts_are_explicit_and_separate(self):
        path = ROOT / "skills/implementaudit/scripts/compile-work-graph.py"
        loader = importlib.util.spec_from_file_location("progress_compiler", path)
        compiler = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(compiler)
        facts = dict(self.facts, schema=T.FACTS_SCHEMA, work_graph="UNCHANGED", evidence="UNCHANGED",
                     changes=[dict(op="replace", pointer="/STATE/payload/continuation/value/next_action",
                                   expected_sha256="e" * 64, value="Receive independent findings")])
        facts["expected"].update(claim_id="c" * 32, run_root_identity="root", head="1" * 40,
                                 tree="2" * 40, controller_oid="b" * 40)
        def parse(v):
            return T.parse_facts(compiler.canonical_json_v1(v), compiler)
        self.assertEqual(parse(facts), facts)
        with self.assertRaises(T.TypedPairRefusal):
            parse(dict(facts, native_episode="DERIVE"))
        with self.assertRaises(T.TypedPairRefusal):
            parse(dict(facts, expected=dict(facts["expected"], boundary="progress-lookalike")))
        native = dict(facts, expected=dict(facts["expected"], boundary="manual-resume"))
        self.assertEqual(parse(native), native)

    def test_partial_progress_phases_do_not_repeat_effects(self):
        loader = importlib.util.spec_from_file_location("phase_claim", ROOT / "skills/implementaudit/scripts/claim-run-rotation.py")
        claim = importlib.util.module_from_spec(loader)
        sys.modules[loader.name] = claim
        self.addCleanup(sys.modules.pop, loader.name)
        loader.loader.exec_module(claim)
        old, new, inv, marker, ctl = [k * 40 for k in "abcde"]
        record = dict(controller_oid=ctl, expected_pointer_oid=old, expected_marker_oid=marker,
                      transition=dict(transition_kind="ordinary-progress", invalidation_oid=inv))
        prior = dict(pointer=old, marker=marker, controller=ctl, invalidation=inv)
        landed = dict(prior, pointer=new)
        intent = dict(pointer_oid=new)
        phase = claim._pending_progress_phase
        self.assertEqual(phase(record, prior, None), "ALLOCATED")
        self.assertEqual(phase(record, prior, intent), "INTENT")
        self.assertEqual(phase(record, landed, intent), "POINTER")
        for state, pub in ((landed, None), (prior, dict(pointer_oid=old)),
                           (dict(landed, pointer="f"*40), intent),
                           (dict(prior, marker=None), intent),
                           (dict(prior, controller="f"*40), None),
                           (dict(landed, invalidation="f"*40), intent)):
            with self.subTest(state=state), self.assertRaises(claim.RotationError):
                phase(record, state, pub)

    def test_progress_guards_retain_sources_and_fence_new_denial(self):
        loader = importlib.util.spec_from_file_location("guard_claim", ROOT / "skills/implementaudit/scripts/claim-run-rotation.py")
        claim = importlib.util.module_from_spec(loader)
        sys.modules[loader.name] = claim
        self.addCleanup(sys.modules.pop, loader.name)
        loader.loader.exec_module(claim)
        sources = dict(compiler_admission_blob="a"*40, compiler_owner_blob="b"*40,
                       compiler_selection=dict(source_blob="c"*40, manifest=dict(blob_oid="d"*40)))
        review = dict(facts_oid="e"*40, manifest=dict(sources=sources))
        self.assertEqual(set(claim._progress_evidence(review)), {v*40 for v in "abcde"})
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            def git(*args, data=None):
                return subprocess.check_output(["git", "-C", str(repo), *args], input=data).decode().strip()
            git("init", "--template=")
            (repo / ".IMPLEMENTAUDIT/.r36-locks").mkdir(parents=True)
            ctx = dict(controller="test", repo=repo)
            ref = "refs/implementaudit/dg18-maintenance-denials/test"
            guards = claim._progress_maintenance(ctx)
            self.assertEqual(guards, {ref: None, "refs/implementaudit/receiving/test": None})
            oid = git("hash-object", "-w", "--stdin", data=b"constructed preemption")
            git("update-ref", ref, oid)
            target = "refs/implementaudit/continuity-invalidations/test"
            with self.assertRaises(claim.CASFailure):
                claim.update_refs(ctx, {target:(oid,None)}, guards)
            self.assertIsNone(claim.read_ref(repo, target))

    def test_admission_is_atomic_with_intent(self):
        loader = importlib.util.spec_from_file_location("progress_claim", ROOT / "skills/implementaudit/scripts/claim-run-rotation.py")
        claim = importlib.util.module_from_spec(loader)
        sys.modules[loader.name] = claim
        loader.loader.exec_module(claim)
        self.addCleanup(sys.modules.pop, loader.name)
        for preempt in (False, True):
            with self.subTest(preempt=preempt), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                def git(*args, data=None):
                    return subprocess.check_output(["git", "-C", str(repo), *args], input=data).decode().strip()
                git("init", "--template=")
                (repo / ".IMPLEMENTAUDIT/.r36-locks").mkdir(parents=True)
                ref = "refs/implementaudit/continuity-invalidations/test"
                intent = "refs/implementaudit/typed-pair-publications/test/G0002"
                context = dict(repo=repo, controller="test", invalidation_ref=ref)
                oid = git("hash-object", "-w", "--stdin", data=b"isolated intent")
                guards = {ref: None}
                updates = {intent: (oid, None)}
                progress = T.blob_oid(self.plan())
                t2 = claim._typed_progress_guards(context, guards, updates, self.plan(), progress, oid)
                self.assertEqual(guards, {ref: None})
                self.assertNotIn(ref, t2)
                self.assertEqual(updates[ref], (progress, None))
                self.assertEqual(updates[claim.anchor_ref(context, oid)], (oid, None))
                if preempt:
                    git("update-ref", ref, oid)
                    with self.assertRaises(claim.CASFailure):
                        claim.update_refs(context, updates, t2)
                    self.assertIsNone(claim.read_ref(repo, intent))
                    self.assertEqual(claim.read_ref(repo, ref), oid)
                else:
                    claim.update_refs(context, updates, t2)
                    self.assertEqual(claim.read_ref(repo, intent), oid)
                    self.assertEqual(claim.read_ref(repo, ref), progress)
                    with self.assertRaises(claim.CASFailure):
                        claim.update_refs(context, updates, t2)

    def test_progress_is_source_provenance_only(self):
        path = ROOT / "skills/implementaudit/scripts/canonical_hot_projection.py"
        loader = importlib.util.spec_from_file_location("progress_projection", path)
        projection = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(projection)
        self.assertNotIn("ordinary-progress", projection._V2_NATIVE_BOUNDARIES)
        self.assertNotIn("ordinary-progress", projection._V2_BOUNDARIES)
        row = T._continuity("test", "G0002", T.blob_oid(self.plan()), self.token, "ordinary-progress")
        projection._v2_continuity(row, "test")
        for changed in (dict(row, expected_receipt_schema="implementaudit.continuity-receipt.v3"),
                        T._continuity("test", "G0001", None, None, "ordinary-progress"),
                        dict(row, boundary="progress-lookalike")):
            with self.assertRaises(projection.ProjectionV2Error):
                projection._v2_continuity(changed, "test")

    def test_effective_change_excludes_provenance_only(self):
        for current, evidence in ((b"a", {"e": b"2"}), (b"b", {"e": b"1"})):
            T.require_progress_change(b"a", current, {"e": b"1"}, evidence)
        with self.assertRaisesRegex(T.TypedPairRefusal, "PROGRESS_UNCHANGED"):
            T.require_progress_change(b"a", b"a", {"e": b"1"}, {"e": b"1"})

    def test_retained_progress_binding(self):
        import copy
        receipt = dict(controller="test", controller_oid="b" * 40, head="1" * 40, tree="2" * 40,
                       continuity_epoch="G0002", invalidation_oid=T.blob_oid(self.plan()),
                       boundary=T.PROGRESS, state_sha256="3" * 64, roadmap_sha256="4" * 64)
        files = [{"path": n, "sha256": receipt.get(n.split(".")[0].lower() + "_sha256", "9" * 64)}
                 for n in T.OWNED_FILES]
        candidate = dict(files=files, facts_sha256=T.sha256(self.obs["facts_raw"]), predicted_receipt_oid="5" * 40)
        intent = dict(schema=T.INTENT_SCHEMA, kind="UPDATE", boundary=T.PROGRESS, controller_oid="b" * 40,
                      head=receipt["head"], tree=receipt["tree"], invalidation_oid=receipt["invalidation_oid"],
                      predecessor=dict(kind="RECEIPT", reference=self.token), candidate=candidate)
        event = dict(oid=receipt["invalidation_oid"], boundary=T.PROGRESS, event="progress-" + candidate["facts_sha256"])
        check = T.check_progress_binding
        check(intent, receipt, "5" * 40, self.token, event)
        for section, key, value in [(None, "head", "f" * 40), (None, "kind", "INITIAL"),
                                    ("candidate", "facts_sha256", "0" * 64),
                                    ("candidate", "predicted_receipt_oid", "0" * 40),
                                    ("candidate", "files", files + files[:1]),
                                    ("predecessor", "reference", self.token + "x")]:
            bad = copy.deepcopy(intent)
            (bad[section] if section else bad)[key] = value
            with self.subTest(key=key), self.assertRaises(T.TypedPairRefusal):
                check(bad, receipt, "5" * 40, self.token, event)
        with self.assertRaises(T.TypedPairRefusal):
            check(None, receipt, "5" * 40, self.token, event)

    def plan(self):
        return T.progress_invalidation(self.facts, self.obs)

    def test_private_provenance_and_exact_recovery(self):
        self.assertNotIn("ordinary-progress", T.NATIVE_BOUNDARIES)
        raw = self.plan()
        self.assertEqual(raw.split(b"\t")[4], b"ordinary-progress")
        oid = T.blob_oid(raw)
        self.obs["invalidation"] = {"oid": oid, "boundary": "ordinary-progress"}
        with self.assertRaises(T.TypedPairRefusal):
            self.plan()
        self.obs["pending_intent"] = {"boundary": "ordinary-progress", "invalidation_oid": oid,
                                     "candidate": {"facts_sha256": T.sha256(self.obs["facts_raw"])}}
        self.assertEqual(self.plan(), raw)
        self.obs["facts_raw"] += b"changed"
        with self.assertRaises(T.TypedPairRefusal):
            self.plan()

    def test_native_event_preempts_and_cannot_be_relabelled(self):
        live = "d" * 40
        self.obs["invalidation"] = {"oid": live, "boundary": "new-session"}
        for expected in (None, live):
            self.facts["expected"]["invalidation_oid"] = expected
            with self.assertRaises(T.TypedPairRefusal):
                self.plan()
        self.obs["predecessor"]["receipt"]["invalidation_oid"] = live
        self.assertNotEqual(T.blob_oid(self.plan()), live)

    def test_no_empty_update_or_cross_episode(self):
        for key, value in (("changes", []), ("kind", "INITIAL"), ("native_episode", "DERIVE")):
            with self.subTest(key=key), self.assertRaises(T.TypedPairRefusal):
                T.progress_invalidation(dict(self.facts, **{key: value}), self.obs)

    def test_no_stale_receipt_or_skipped_epoch(self):
        for key, value in (("predecessor_receipt", self.token + "x"), ("target_epoch", "G0003")):
            expected = dict(self.facts["expected"], **{key: value})
            with self.subTest(key=key), self.assertRaises(T.TypedPairRefusal):
                T.progress_invalidation(dict(self.facts, expected=expected), self.obs)

    def test_pending_other_intent_blocks_replacement(self):
        self.obs["pending_intent"] = {"boundary": "new-session"}
        with self.assertRaises(T.TypedPairRefusal):
            self.plan()


class MigratedProgress(unittest.TestCase):
    def setUp(self):
        import runpy
        f = runpy.run_path(str(Path(__file__).with_name("native_resume_v2_test.py")))
        self.helpers = f
        self.rotation = f["H"]
        self.fixture = f["F"]
        self.chp = f["M"]
        self.source = f["migrated_preimage"]()
        current = self.source["current_continuity"]
        identity = self.source["payload"]["STATE"]["identity"]["value"]
        self.old = self.source["payload"]["STATE"]["continuation"]["value"]["next_action"]
        self.edit = dict(op="replace", pointer="/STATE/payload/continuation/value/next_action",
                         expected_sha256=T.sha256(self.chp._v2_canonical(self.old)), value="Verify the changed reader")
        self.facts = dict(schema=T.FACTS_SCHEMA, controller=identity["controller_id"], kind="UPDATE",
                          changes=[self.edit], work_graph="UNCHANGED", evidence="UNCHANGED",
                          expected=dict(claim_id=identity["claim_id"], controller_oid="a" * 40,
                                        head=identity["candidate"], tree=identity["tree"],
                                        run_root_identity=identity["run_root_identity"], target_epoch="G0003",
                                        predecessor_receipt=self.source["current_receipt_ref_oid"],
                                        invalidation_oid=current["invalidation_oid"], boundary=T.PROGRESS))

    def derive(self, facts):
        return T.migrated_progress_payload(self.source, facts, self.chp)

    def test_selected_action_requires_explicit_matching_pair(self):
        plan = self.source["payload"]["ROADMAP"]["planning"]["value"]["action_selection"]
        plan["selected"].append(self.old)
        path = "/ROADMAP/payload/planning/value/action_selection/selected/"
        mirror = dict(self.edit, pointer=path + "1")
        changed = self.derive(dict(self.facts, changes=[mirror, self.edit]))
        selection = changed["ROADMAP"]["planning"]["value"]["action_selection"]
        self.assertEqual(selection, dict(plan, selected=[plan["selected"][0], self.edit["value"]]))
        self.assertEqual(plan["selected"][1], self.old)
        self.assertEqual(self.derive(self.facts)["ROADMAP"], self.source["payload"]["ROADMAP"])
        def replace(value):
            return [dict(self.edit, value=value), dict(mirror, value=value)]
        unrelated = dict(mirror, pointer=path + "0",
                         expected_sha256=T.sha256(self.chp._v2_canonical(plan["selected"][0])))
        for changes in ([mirror], [self.edit, unrelated], [self.edit, mirror, mirror],
                        [self.edit, dict(mirror, value="Different action")],
                        [self.edit, dict(mirror, expected_sha256="f" * 64)],
                        [self.edit, dict(mirror, pointer=path + "01")],
                        [self.edit, dict(mirror, pointer=path + "2")],
                        [self.edit, dict(mirror, pointer=path.replace("selected", "omitted") + "0")],
                        replace(plan["omitted"][0]), replace(plan["selected"][0])):
            with self.subTest(changes=changes), self.assertRaises(T.TypedPairRefusal):
                self.derive(dict(self.facts, changes=changes))

    def test_edit_rebinds_mirror_without_mutating_archive(self):
        result = self.derive(self.facts)
        state = result["STATE"]
        self.assertEqual(state["continuation"]["value"]["next_action"], self.edit["value"])
        self.assertIn("| Next action | " + self.edit["value"] + " |", state["native_guards"]["value"]["lines"])
        self.assertEqual(self.source["payload"]["STATE"]["continuation"]["value"]["next_action"], self.old)
        self.assertEqual(result["ROADMAP"], self.source["payload"]["ROADMAP"])
        for group in ("authorisations", "identity", "pending_boundaries", "evidence_ceilings"):
            self.assertEqual(state[group], self.source["payload"]["STATE"][group])

    def test_stale_or_nonordinary_input_refuses(self):
        for key,value in (("boundary","manual-resume"), ("target_epoch","G0004"), ("invalidation_oid","e"*40),
                          ("predecessor_receipt",self.token_from_wrong_epoch()), ("claim_id","foreign")):
            with self.subTest(key=key), self.assertRaises(T.TypedPairRefusal):
                self.derive(dict(self.facts,expected=dict(self.facts["expected"], **{key:value})))
        for edit in (dict(self.edit,expected_sha256="e"*64),dict(self.edit,value=self.old),
                     dict(self.edit,value="new\n| Next action | injected |"),
                     dict(self.edit,pointer="/STATE/payload/authorisations/value",value=[],
                          expected_sha256=T.sha256(self.chp._v2_canonical(self.source["payload"]["STATE"]["authorisations"]["value"])))):
            with self.subTest(edit=edit), self.assertRaises(T.TypedPairRefusal):
                self.derive(dict(self.facts,changes=[edit]))

    def test_migrated_pair_reconstruction(self):
        import copy
        h, f = self.chp, self.fixture
        ptrs = f.archive_pointers(self.source, "G0003")
        draft = h.derive_hot_pair_v2(self.source, transition=None, archive_pointers=ptrs, **f.LIMITS)
        transition = f.successor(self.source)
        transition.update(schema_version="implementaudit.ordinary-progress-transition.v1",
                          transition_kind=T.PROGRESS, boundary=T.PROGRESS,
                          invalidation_oid=T.blob_oid(T.migrated_event(self.facts, h)))
        def render(facts, tr=transition, base=draft):
            return T.render_migrated_progress(self.source, base, tr, facts, h, h.PROTECTED_EXPANSION_LIMIT)
        out = render(self.facts)
        self.assertEqual(out, render(self.facts))
        self.assertEqual(out["archive_pointers"], draft["archive_pointers"])
        self.assertEqual(out["payload"], self.derive(self.facts))
        self.assertEqual(out["protected_manifest"]["PRESERVED_PAYLOAD"]["payload"], out["payload"])
        self.assertIn(self.edit["value"].encode(), out["state_bytes"])
        self.assertIn(self.edit["value"].encode(), out["roadmap_bytes"])
        self.assertNotIn(T.PROGRESS, h._V2_NATIVE_BOUNDARIES)
        with self.assertRaises(h.ProjectionV2Error):
            h.derive_hot_pair_v2(self.source, transition=transition, archive_pointers=ptrs, **f.LIMITS)
        bad = copy.deepcopy(self.facts)
        bad["changes"][0]["value"] = "Substitution"
        with self.assertRaises(T.TypedPairRefusal):
            render(bad)
        with self.assertRaises(ValueError):
            render(self.facts, dict(transition, boundary="manual-resume"))
        with self.assertRaises(ValueError):
            render(self.facts, base=dict(draft, state_bytes=draft["state_bytes"] + b"x"))

    def test_progress_rederivation_requires_bound_facts(self):
        h, f, r = self.chp, self.fixture, self.rotation
        ptrs = f.archive_pointers(self.source, "G0003")
        tr = f.successor(self.source)
        tr.update(schema_version="implementaudit.ordinary-progress-transition.v1",
                  transition_kind=T.PROGRESS, boundary=T.PROGRESS,
                  invalidation_oid=T.blob_oid(T.migrated_event(self.facts, h)))
        prepared = dict(schema="implementaudit.ordinary-progress-prepared.v1",
                        predecessor=dict(controller_oid="a"*40), progress_facts=self.facts,
                        exact_next_action=self.edit["value"])
        def derive(item):
            return r._generation_candidate(self.source, tr, ptrs, {}, item, h.PROTECTED_EXPANSION_LIMIT)
        result = derive(prepared)
        self.assertIn(self.edit["value"].encode(), result["state_bytes"])
        for item in (dict(prepared, exact_next_action=self.old), dict(prepared, progress_facts=None),
                     dict(prepared, predecessor=dict(controller_oid="b"*40)),
                     dict(prepared, schema="implementaudit.native-resume-prepared.v1")):
            with self.assertRaises(r.RotationError):
                derive(item)

    def test_real_archive_retains_preimage_and_reconstructs_edit(self):
        h, a = self.rotation, self.helpers["A"]
        with tempfile.TemporaryDirectory() as tmp:
            s = a.make_subject(Path(tmp) / "repo")
            repo, run = s["repo"], s["run"]
            initial = a.prepare(s)
            first = h.finalize_canonical_projection(repo, run, initial, a.transition(s, initial))
            self.helpers["fixture_commit_pointer"](s, first["pointer"])
            before = h.read_canonical_generation(repo, run, first["pointer"])
            pred = s["predecessor"]
            invalidation = "refs/implementaudit/continuity-invalidations/" + pred["controller"]
            a.git(repo, "update-ref", invalidation, pred["invalidation_oid"], "0" * 40)
            self.facts["controller"] = pred["controller"]
            self.facts["expected"].update({k:pred[k] for k in
                ("controller_oid", "claim_id", "run_root_identity", "head", "tree", "invalidation_oid")})
            self.facts["expected"]["predecessor_receipt"] = pred["receipt_ref"] + "@" + pred["receipt_oid"]
            self.edit["expected_sha256"] = T.sha256(self.chp._v2_canonical(pred["exact_next_action"]))
            import copy
            oversized = copy.deepcopy(self.facts)
            oversized["changes"][0]["value"] = "x" * 132000
            refs = a.git(repo, "show-ref")
            with self.assertRaises(h.RotationError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, oversized)
            self.assertEqual(a.git(repo, "show-ref"), refs)
            self.assertFalse((run / "state-generations/G0003").exists())
            from unittest.mock import patch
            archive = "refs/implementaudit/state-archives/" + pred["controller"] + "/G0003"
            displaced = a.git(repo, "hash-object", "-w", "--stdin", data=b"fresh event").decode().strip()
            fired = []
            real_git = h.git
            def preempt(root, *args, **kwargs):
                data = kwargs.get("input_bytes") or b""
                if args[0] == "update-ref" and (archive in args or archive.encode() in data):
                    fired.append(True)
                    a.git(repo, "update-ref", invalidation, displaced, pred["invalidation_oid"])
                return real_git(root, *args, **kwargs)
            with patch.object(h, "git", side_effect=preempt), self.assertRaises(h.RotationError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, self.facts)
            self.assertEqual(fired, [True])
            self.assertEqual(h._ref(repo, invalidation), displaced)
            self.assertIsNone(h._ref(repo, archive, absent=True))
            self.assertFalse((run / "state-generations/G0003").exists())
            # Restore this synthetic fixture only after the refused CAS and absence checks.
            a.git(repo, "update-ref", invalidation, pred["invalidation_oid"], displaced)
            write = h._write_verified
            def cut(path, *args, **kwargs):
                if path.name == "ordinary-progress-owner-map.json":
                    raise InterruptedError("after archive CAS")
                return write(path, *args, **kwargs)
            with patch.object(h, "_write_verified", side_effect=cut), self.assertRaises(InterruptedError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, self.facts)
            anchored = a.git(repo, "show-ref")
            self.assertIsNotNone(h._ref(repo, archive))
            owner_map = run / "state-generations/G0003/ordinary-progress-owner-map.json"
            self.assertFalse(owner_map.exists())
            change = copy.deepcopy(self.facts)
            change["changes"][0]["value"] = "Do not take over this slot"
            with self.assertRaises(h.RotationError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, change)
            self.assertFalse(owner_map.exists())
            a.git(repo, "update-ref", invalidation, displaced, pred["invalidation_oid"])
            with self.assertRaises(h.RotationError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, self.facts)
            self.assertFalse(owner_map.exists())
            a.git(repo, "update-ref", invalidation, pred["invalidation_oid"], displaced)
            prepared = h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, self.facts)
            self.assertTrue(owner_map.is_file())
            self.assertEqual(a.git(repo, "show-ref"), anchored)
            wrong = copy.deepcopy(self.facts)
            wrong["changes"][0]["value"] = "Other edit"
            retained = a.git(repo, "show-ref")
            with self.assertRaises(h.RotationError):
                h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, wrong)
            self.assertEqual(a.git(repo, "show-ref"), retained)
            self.assertEqual(h.prepare_progress_draft(repo, run, pred["controller"], "G0003", pred, self.facts),
                             prepared)
            event = T.migrated_event(self.facts, self.chp)
            oid = a.git(repo, "hash-object", "-w", "--stdin", data=event).decode().strip()
            tr = {k:pred[k] for k in ("controller","claim_id","run_root_identity","head","tree")}
            tr.update(schema="implementaudit.ordinary-progress-transition.v1", transition_kind=T.PROGRESS,
                      payload_source="preimage", boundary=T.PROGRESS, invalidation_oid=oid,
                      projection_generation_id="G0003", continuity_epoch="G0003",
                      predecessor_receipt_ref_oid=self.facts["expected"]["predecessor_receipt"],
                      expected_receipt_ref_schema={"ref":T.receipt_ref(pred["controller"],"G0003"),
                                                   "schema":"implementaudit.continuity-receipt.v3"},
                      failed_transition_epoch=None, failed_transition_generation=None,
                      failed_transition_receipt_ref_oid=None)
            state = run / "state-generations/G0003/STATE.md"
            def cut_final(path, *args, **kwargs):
                if path == state.with_name("ROADMAP.md"):
                    raise InterruptedError("after immutable STATE")
                return write(path, *args, **kwargs)
            with patch.object(h, "_write_verified", side_effect=cut_final), self.assertRaises(InterruptedError):
                h.finalize_canonical_projection(repo, run, prepared, tr)
            identity = (state.stat().st_ino, state.stat().st_mtime_ns, state.read_bytes())
            self.assertFalse(state.with_name("ROADMAP.md").exists())
            output = h.finalize_canonical_projection(repo, run, prepared, tr, resume_progress=True)
            self.assertEqual(identity, (state.stat().st_ino, state.stat().st_mtime_ns, state.read_bytes()))
            after = h.read_canonical_generation(repo, run, output["pointer"])
            self.assertEqual(output["pointer"]["exact_next_action"], self.edit["value"])
            original = h._archive_preimage(repo, after["archive_manifest"])
            for key in ("state_bytes","roadmap_bytes"):
                self.assertEqual(original[key], before[key])
                self.assertIn(self.edit["value"].encode(), after[key])
            self.assertEqual(h._ref(repo, pred["pointer_ref"]), pred["pointer_oid"])
            import copy
            altered = copy.deepcopy(prepared)
            altered["progress_facts"]["changes"][0]["value"] = "Substituted action"
            altered["exact_next_action"] = "Substituted action"
            with self.assertRaises(h.RotationError):
                h.finalize_canonical_projection(repo, run, altered, tr)
            self.helpers["fixture_commit_pointer"](s, output["pointer"])
            successor = s["predecessor"]
            successor["exact_next_action"] = output["pointer"]["exact_next_action"]
            further = h.prepare_native_resume_draft(repo, run, pred["controller"], "G0004", successor,
                                                     native_boundary="new-session")
            self.assertEqual(further["exact_next_action"], self.edit["value"])
            following = self.helpers["helper_native_transition"](s, "new-session")
            landed = h.finalize_canonical_projection(repo, run, further, following)
            latest = h.read_canonical_generation(repo, run, landed["pointer"])
            self.assertEqual(latest["protected_manifest"]["PRESERVED_PAYLOAD"]["payload"],
                             after["protected_manifest"]["PRESERVED_PAYLOAD"]["payload"])


    def test_pooled_progress_sizes_actual_edit_at_limit(self):
        r, h = self.rotation, self.chp
        e = self.facts["expected"]
        ref, oid = e["predecessor_receipt"].split("@")
        pred = dict(controller=self.facts["controller"], controller_oid=e["controller_oid"],
                    claim_id=e["claim_id"], run_root_identity=e["run_root_identity"],
                    head=e["head"], tree=e["tree"], continuity_epoch="G0002",
                    projection_generation_id="G0002", receipt_ref=ref, receipt_oid=oid)
        value = self.source["payload"]["STATE"]["continuation"]["value"]["last_check"]
        edit = dict(op="replace", pointer="/STATE/payload/continuation/value/last_check",
                    expected_sha256=T.sha256(h._v2_canonical(value)), value="x")
        facts = dict(self.facts, changes=[edit])
        def size(length):
            edit["value"] = "x" * length
            return sum(r._progress_size_preview(self.source, pred, facts, self.old, "pointer-v2",
                                                "pooled-pair-v1", h.PROTECTED_EXPANSION_LIMIT))
        baseline = size(1)
        exact = 1 + 131072 - baseline
        self.assertEqual(size(exact), 131072)
        with self.assertRaises(r.RotationError):
            size(exact + 1)
        self.assertEqual(size(exact - 1), 131071)
        self.assertEqual(size(1), baseline)

    def token_from_wrong_epoch(self):
        return self.source["current_receipt_ref_oid"].replace("G0002", "G0001")


if __name__ == "__main__":
    unittest.main()
