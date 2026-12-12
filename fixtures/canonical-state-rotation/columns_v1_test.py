#!/usr/bin/env python3
"""columns-v1 protected-row wire encoding: codec golden and refusal controls.

Codec qualification only. No owner path, producer, reader, native or currentness
claim. The oracle below is written from the design tables independently of the
module under test; the golden is generated only from that oracle and the base
projection (`--write-golden`), never from the codec.
"""
from __future__ import annotations

import contextlib
import copy
import functools
import importlib.util
import inspect
import json
import pathlib
import subprocess
import sys
import types
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GOLDEN = HERE / "columns-v1-golden.json"
BASE_COMMIT = "47c530492528a6f14b0188ce8a0277f5ec2db2f7"
KEY, ENCODING = "protected_row_encoding", "columns-v1"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


F = load("columns_v1_projection_fixture", HERE / "protected_projection_v2_test.py")
MODULE = F.MODULE
sha, canonical = F.sha, F.canonical

# ---------------------------------------------------------------- independent oracle (design section 1)
INSTRUCTION = (("record_id", "issuer", "subject", "scope", "applicability", "status", "evidence_refs",
                "issued_epoch", "expires_at", "supersedes"),
               {"applicability": ["APPLIES", "DOES_NOT_APPLY", "UNRESOLVED"],
                "status": ["ACTIVE", "SATISFIED", "SUPERSEDED", "REVOKED", "EXPIRED", "AMBIGUOUS"]})
TERMINAL = (("record_id", "kind", "status", "scope", "evidence_refs"),
            {"kind": ["ONE_SHOT", "MARKER", "HANDOFF", "EXTERNAL_EFFECT"],
             "status": ["PLANNED", "PENDING", "ISSUED", "CONSUMED", "BLOCKED", "CANCELLED", "NOT_GRANTED"]})
GENERAL = (("record_id", "status", "description", "scope", "evidence_refs"),
           {"status": ["OPEN", "BLOCKED", "DONE", "DEFERRED", "UNVERIFIED", "PRESERVED", "ACTIVE", "SATISFIED",
                       "EXPIRED", "SUPERSEDED", "REVOKED", "UNRESOLVED"]})
DEFERRAL = (("record_id", "status", "description", "scope", "evidence_refs", "revisit_trigger"),
            {"status": ["DEFERRED", "READY", "DONE", "BLOCKED"]})
LISTS = ([("STATE", g, None, INSTRUCTION) for g in ("instructions", "authorisations")]
         + [("STATE", "terminal", s, TERMINAL) for s in ("one_shots", "markers", "handoffs", "external_effects")]
         + [("STATE", g, None, GENERAL) for g in ("andons", "original_reds", "non_verdicts", "evidence_ceilings", "steers")]
         + [("ROADMAP", "obligations", None, GENERAL), ("ROADMAP", "deferrals", None, DEFERRAL)])
MEMBER = len(canonical({KEY: ENCODING})) - 2 + 1          # '"protected_row_encoding":"columns-v1"' plus its comma


def rows(bodies, role, group, sub=None):
    value = bodies[role]["payload"][group]["value"]
    return value[sub] if sub else value


def oracle_encode(keyed):
    wire = copy.deepcopy(keyed)
    for role, group, sub, (columns, codes) in LISTS:
        target = rows(wire, role, group, sub)
        target[:] = [[codes[c].index(row[c]) if c in codes else row[c] for c in columns] for row in target]
    for role in ("STATE", "ROADMAP"):
        wire[role][KEY] = ENCODING
    return wire


def receipt(wire, raw):
    identity = wire["STATE"]["payload"]["identity"]["value"]
    current = wire["STATE"]["transition"] or wire["STATE"]["continuity"]
    action = wire["STATE"]["payload"]["continuation"]["value"]["next_action"]
    if current["expected_receipt_schema"].endswith(".v2"):
        fields = ["implementaudit.continuity-receipt.v2", identity["controller_id"], "e" * 40, identity["claim_id"],
                  identity["candidate"], identity["tree"], sha(raw["STATE"]), sha(raw["ROADMAP"]),
                  current["invalidation_oid"] or "none", current["boundary"], current["continuity_epoch"], action]
    else:
        fields = ["implementaudit.continuity-receipt.v3", identity["controller_id"], identity["claim_id"],
                  identity["run_root_identity"], current["continuity_epoch"], current["invalidation_oid"],
                  "refs/implementaudit/current-generations/" + identity["controller_id"], "f" * 40,
                  sha(raw["STATE"]), sha(raw["ROADMAP"]), "9" * 64, "8" * 64, action, current["predecessor_receipt_ref_oid"]]
    return ("\t".join(fields) + "\n").encode()


def make_pair(wire, semantic=None, texts=None, raw=None):
    """Exact wire frames; owner leaves from the semantic (keyed) payload; hashes of the wire files."""
    semantic = semantic or wire
    artifacts = {key: value.encode() for key, value in (texts or GOLD["artifact_texts"]).items()}
    raw = raw or F.render_pair(wire)
    artifacts["receipt"] = receipt(wire, raw)
    return raw["STATE"], raw["ROADMAP"], F.build_owner_map(semantic, raw, artifacts), artifacts


def frame_body(raw):
    return json.loads(raw.decode("utf-8").split("\n")[16])


def oracle_pointers(raw, generation="G0002"):
    """Pointer rows from raw bytes only, with the anchors used by F.archive_pointers."""
    out, history = [], []
    for role in ("STATE", "ROADMAP"):
        data = raw[role]
        common = {"source_role": role, "source_sha256": sha(data), "source_bytes": len(data), "blob_oid": F.blob(data)}
        out.append(dict(common, role=role + "_PREIMAGE", source_pointer="", record_id=role + ".md",
                        record_sha256=common["source_sha256"], owner=role + ".md"))
        for index, row in enumerate(frame_body(data)["history"]):
            history.append(dict(common, role="HISTORY_RECORD", source_pointer="/history/%d" % index,
                                record_id=row["record_id"], record_sha256=sha(canonical(row)), owner=row["owner"]))
    controller = frame_body(raw["STATE"])["payload"]["identity"]["value"]["controller_id"]
    return [dict(row, schema_version="implementaudit.typed-archive-pointer.v2",
                 archive_ref="refs/implementaudit/state-archives/" + controller + "/" + generation,
                 preparation_generation_id=generation, archive_manifest_oid="7" * 40,
                 archive_manifest_sha256="6" * 64, authority="ARCHIVED_ONLY_HISTORY") for row in out + history]


# ---------------------------------------------------------------- golden authoring (oracle + base projection only)
def instr(rid, issuer, subject, scope, appl, status, refs, expires, supersedes):
    return {"record_id": rid, "issuer": issuer, "subject": subject, "scope": scope, "applicability": appl,
            "status": status, "evidence_refs": refs, "issued_epoch": "G0001", "expires_at": expires,
            "supersedes": supersedes}


def general(rid, status, description, scope="R0039 fixture", refs=("evidence",)):
    return {"record_id": rid, "status": status, "description": description, "scope": scope, "evidence_refs": list(refs)}


def term(rid, kind, status, scope, refs=("evidence",)):
    return {"record_id": rid, "kind": kind, "status": status, "scope": scope, "evidence_refs": list(refs)}


MARKDOWN = "Keep \\*literal\\* \\| pipe \\_ \\`tick\\` \\[x\\](y) # not a heading \"quoted\" back\\\\slash"
COMPOSED, DECOMPOSED = "café", "café"


def full_case():
    bodies = F.fixture_bodies()
    s, r = bodies["STATE"]["payload"], bodies["ROADMAP"]["payload"]
    s["instructions"]["value"] = [
        instr("instruction-1", "user", "Preserve exact audit instructions", "R0039/#215", "APPLIES", "SUPERSEDED", ["evidence"], None, []),
        instr("instruction-2", "owner — " + COMPOSED + " / " + DECOMPOSED, MARKDOWN,
              "R0039/#215 ملف \U0001d518", "APPLIES", "ACTIVE", ["evidence", "receipt"],
              "2027-01-31T00:00:00Z", ["instruction-1"]),
        instr("instruction-expired", "user", "Expired instruction", "R0039/#215", "APPLIES", "EXPIRED", [], None, []),
        instr("instruction-satisfied", "user", "Satisfied\nacross\tlines", "R0039", "DOES_NOT_APPLY", "SATISFIED", [], None, []),
        instr("instruction-ambiguous", "relay", "Unclear applicability", "R0039", "UNRESOLVED", "AMBIGUOUS", [], None, [])]
    s["authorisations"]["value"].append(
        instr("authorisation-2", "owner", "Revoked grant", "R0039", "DOES_NOT_APPLY", "REVOKED", ["work_graph"],
              "2026-12-31", ["authorisation-1"]))
    t = s["terminal"]["value"]
    t["one_shots"].append(term("oneshot-2", "ONE_SHOT", "PLANNED", "planned " + DECOMPOSED, []))
    t["handoffs"].append(term("handoff-2", "HANDOFF", "NOT_GRANTED", "refused handoff"))
    t["external_effects"] += [term("effect-2", "EXTERNAL_EFFECT", "CANCELLED", "cancelled publication"),
                              term("effect-3", "EXTERNAL_EFFECT", "BLOCKED", MARKDOWN)]
    s["andons"]["value"] += [general("andon-2", "BLOCKED", "Blocked andon"), general("andon-3", "DONE", "Closed andon", refs=())]
    s["original_reds"]["value"].append(general("red-2", "UNRESOLVED", "Unresolved RED " + COMPOSED + DECOMPOSED))
    s["non_verdicts"]["value"].append(general("non-verdict-2", "UNVERIFIED", "Unverified claim"))
    s["evidence_ceilings"]["value"] += [general("ceiling-2", "SATISFIED", "Satisfied ceiling"),
                                        general("ceiling-3", "EXPIRED", "Expired ceiling", refs=("evidence", "work_graph"))]
    s["steers"]["value"] += [general("steer-2", "SUPERSEDED", "Superseded steer"), general("steer-3", "REVOKED", "Revoked steer"),
                             general("steer-4", "DEFERRED", "Deferred steer")]
    r["obligations"]["value"].append(general("obligation-2", "OPEN", MARKDOWN, "R0039 \U0001d518"))
    r["deferrals"]["value"] += [dict(general("deferral-2", "READY", "Ready"), revisit_trigger=DECOMPOSED + " arrives"),
                                dict(general("deferral-3", "DONE", "Done", refs=()), revisit_trigger="never"),
                                dict(general("deferral-4", "BLOCKED", "Blocked"), revisit_trigger=COMPOSED)]
    pending = s["pending_boundaries"]["value"][0]          # object-form accepted witness (kept keyed)
    evidence = json.loads(F.FIXTURE.read_text())["artifact_texts"]["evidence"].encode()
    pending["result"] = {"state": "SUCCEEDED", "original_response_sha256": sha(b"bad"), "returned_response_sha256": sha(b"correct")}
    pending["consumption"] = {"state": "ACCEPTED", "covered_boundary_ids": [pending["boundary_id"]],
                              "witness": {"evidence_ref": "evidence", "sha256": sha(evidence),
                                          "observation_scope": pending["observation"]["scope"],
                                          "cutoff": pending["observation"]["cutoff"], "boundary_ids": [pending["boundary_id"]]}}
    return bodies


def empty_case():
    bodies = F.fixture_bodies()
    for role, group, sub, _spec in LISTS:
        rows(bodies, role, group, sub)[:] = []
    bodies["ROADMAP"]["payload"]["compensations"]["value"] = []
    return bodies


@functools.lru_cache(maxsize=None)
def base_module():
    raw = subprocess.run(["git", "-C", str(ROOT), "show", BASE_COMMIT + ":skills/implementaudit/scripts/canonical_hot_projection.py"],
                         capture_output=True, check=True).stdout
    module = types.ModuleType("columns_v1_base_projection")
    module.__file__ = "base:canonical_hot_projection.py"
    sys.modules[module.__name__] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def text(raw):
    return {role: raw[role].decode("utf-8") for role in raw}


def write_golden():
    base = base_module()
    cases = {}
    texts = json.loads(F.FIXTURE.read_text())["artifact_texts"]
    for name, keyed in (("full", full_case()), ("empty", empty_case())):
        st, rd, owners, artifacts = make_pair(keyed, texts=texts)
        pre = base.parse_canonical_pair_v2(st, rd, owner_map=owners, artifacts=artifacts)
        frames = {"keyed_v2": {"STATE": st, "ROADMAP": rd}}
        wire = oracle_encode(keyed)
        compact = F.render_pair(wire)
        frames["compact_v2"] = compact
        for profile in ("pointer-v2", "group-v1"):
            draft = base.derive_hot_pair_v2(pre, transition=None, archive_pointers=F.archive_pointers(pre),
                                            profile=profile, **F.LIMITS)
            keyed_draft = {"STATE": draft["state_bytes"], "ROADMAP": draft["roadmap_bytes"]}
            bodies = {role: frame_body(keyed_draft[role]) for role in keyed_draft}
            encoded = oracle_encode(bodies)
            if profile == "pointer-v2":
                for role in encoded:
                    encoded[role]["archive_pointers"] = oracle_pointers(compact)
            frames["keyed_" + profile] = keyed_draft
            frames["compact_" + profile] = F.render_pair(encoded)
        _s, _r, compact_owners, _a = make_pair(wire, keyed, texts=texts)
        payload = {role: keyed[role]["payload"] for role in keyed}
        status = "/STATE/payload/instructions/value/1/status" if name == "full" else "/STATE/payload/instructions/value"
        cases[name] = {"keyed_bodies": keyed,
                       "frames": {k: text(v) for k, v in frames.items() if k in FROZEN_TEXT},
                       "frame_sha256": {k: {role: sha(v[role]) for role in v} for k, v in frames.items()},
                       "expanded_payload": canonical(payload).decode("utf-8"),
                       "expanded_payload_sha256": sha(canonical(payload)),
                       "compact_owner_map_sha256": sha(canonical(compact_owners)),
                       "compact_owner_leaf_count": len([row for row in compact_owners if row["source_kind"] == "PAIR"]),
                       "compact_owner_map_samples": [row for row in compact_owners
                                                     if row["field"] == status or row["source_kind"] == "ARTIFACT"],
                       "expansion_charge": len(st) + len(rd) + 2 * MEMBER}
    golden = {"schema": "dg18.columns-v1-golden.v1", "authority": "NONE; fixture qualification only",
              "base_commit": BASE_COMMIT, "encoding": ENCODING, "artifact_texts": texts, "cases": cases,
              "generator": "columns_v1_test.py --write-golden: independent oracle + base projection; never the codec"}
    GOLDEN.write_text(json.dumps(golden, indent=1, sort_keys=True, ensure_ascii=True) + "\n", encoding="ascii", newline="\n")


FROZEN_TEXT = ("keyed_v2", "compact_v2", "compact_group-v1")
GOLD = json.loads(GOLDEN.read_text(encoding="ascii")) if GOLDEN.exists() else None


def frames(case, name):
    return {role: value.encode("utf-8") for role, value in GOLD["cases"][case]["frames"][name].items()}


def frozen(case, name):
    return GOLD["cases"][case]["frame_sha256"][name]


def hashes(raw):
    return {role: sha(raw[role]) for role in raw}


# ---------------------------------------------------------------- tests
BASE_CONTROLS = {"test_golden_covers_required_content", "test_historical_keyed_frames_and_charge_are_exact",
                 "test_keyed_inputs_are_byte_identical_to_the_base_projection"}


class ColumnsV1Codec(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(GOLD, "golden fixture missing")
        if self._testMethodName in BASE_CONTROLS:     # must already pass on the base projection
            return
        self.assertTrue(hasattr(MODULE, "encode_protected_rows_v1"), "COLUMNS_V1_CODEC_MISSING")

    def keyed(self, case="full"):
        return copy.deepcopy(GOLD["cases"][case]["keyed_bodies"])

    def compact(self, case="full", wire_mutation=None, keyed_mutation=None):
        keyed = self.keyed(case)
        if keyed_mutation:
            keyed_mutation(keyed)
        wire = oracle_encode(keyed)
        if wire_mutation:
            wire_mutation(wire)
        return make_pair(wire, keyed)

    def parse(self, pair, limit=None):
        state, roadmap, owners, artifacts = pair
        if limit is None:                                   # public API: base signature, default admission
            return MODULE.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)
        return MODULE._v2_parse(state, roadmap, owners, artifacts, limit)   # internal owner-budget path

    def refuses(self, reason, pair, *, early=True, **kw):
        guards = contextlib.ExitStack()
        if early:                                           # no semantic validator may see expanded data
            for name in ("_v2_payload_schema", "validate_protected_payload_v2"):
                guards.enter_context(mock.patch.object(MODULE, name, side_effect=AssertionError("expanded payload reached " + name)))
        with guards:
            with self.assertRaises(MODULE.ProjectionV2Error) as caught:
                self.parse(pair, **kw)
        self.assertTrue(str(caught.exception).startswith(reason), str(caught.exception))
        return str(caught.exception)

    def same_refusal_as_base(self, pair, expected):
        """Absent profile: identical refusal text (and so refusal order) to the base projection."""
        texts = []
        for module in (base_module(), MODULE):
            with self.assertRaises(module.ProjectionV2Error) as caught:
                module.parse_canonical_pair_v2(pair[0], pair[1], owner_map=pair[2], artifacts=pair[3])
            texts.append(str(caught.exception))
        self.assertEqual(texts[1], texts[0])
        self.assertEqual(texts[1], expected)

    # -- golden and invariants
    def test_golden_covers_required_content(self):
        full, empty = self.keyed("full"), self.keyed("empty")
        seen = {}
        for role, group, sub, spec in LISTS:
            self.assertTrue(rows(full, role, group, sub), group + (sub or ""))
            self.assertEqual(rows(empty, role, group, sub), [])
            for row in rows(full, role, group, sub):
                for column in spec[1]:
                    seen.setdefault((id(spec), column), set()).add(row[column])
        for spec in (INSTRUCTION, TERMINAL, GENERAL, DEFERRAL):       # every code of every table occurs
            for column, names in spec[1].items():
                self.assertEqual(seen[(id(spec), column)], set(names), column)
        raw = frames("full", "compact_v2")["STATE"]
        for needle in (COMPOSED.encode(), DECOMPOSED.encode(), "\U0001d518".encode(), b"\\\\*literal\\\\*", b"2027-01-31T00:00:00Z"):
            self.assertIn(needle, raw)
        expiries = [row["expires_at"] for row in rows(full, "STATE", "instructions") + rows(full, "STATE", "authorisations")]
        self.assertIn(None, expiries)
        self.assertTrue(any(type(value) is str for value in expiries))
        self.assertTrue(any(row["supersedes"] for row in rows(full, "STATE", "instructions")))
        self.assertTrue(all(row["evidence_refs"] for row in rows(full, "STATE", "andons")[:1]))
        witness = full["STATE"]["payload"]["pending_boundaries"]["value"][0]["consumption"]["witness"]
        self.assertIsInstance(witness, dict)                 # object-form pending-boundary witness
        self.assertIn(canonical(witness), raw)

    def test_historical_keyed_frames_and_charge_are_exact(self):
        for case in ("full", "empty"):
            keyed = self.keyed(case)
            raw = F.render_pair(keyed)
            self.assertEqual(raw, frames(case, "keyed_v2"))
            self.assertEqual(GOLD["cases"][case]["expansion_charge"], len(raw["STATE"]) + len(raw["ROADMAP"]) + 2 * MEMBER)

    def test_compact_parse_expands_to_the_keyed_payload_and_binds_wire_hashes(self):
        for case in ("full", "empty"):
            with self.subTest(case=case):
                pair = self.compact(case)
                self.assertEqual({"STATE": pair[0], "ROADMAP": pair[1]}, frames(case, "compact_v2"))
                self.assertEqual(hashes(frames(case, "compact_v2")), frozen(case, "compact_v2"))
                pre = self.parse(pair)
                self.assertEqual(sha(canonical(pre["owner_map"])), GOLD["cases"][case]["compact_owner_map_sha256"])
                self.assertEqual(len([r for r in pre["owner_map"] if r["source_kind"] == "PAIR"]),
                                 GOLD["cases"][case]["compact_owner_leaf_count"])
                for sample in GOLD["cases"][case]["compact_owner_map_samples"]:
                    self.assertIn(sample, pre["owner_map"])
                # Invariant 1: canonical(expand(wire).payload) == canonical keyed payload (independently built).
                self.assertEqual(canonical(pre["payload"]).decode("utf-8"), GOLD["cases"][case]["expanded_payload"])
                keyed_pre = self.parse(make_pair(self.keyed(case)))
                self.assertEqual(canonical(pre["payload"]), canonical(keyed_pre["payload"]))
                self.assertEqual(pre["state_bytes"], pair[0])
                raw = {"STATE": pair[0], "ROADMAP": pair[1]}
                for role in ("STATE", "ROADMAP"):
                    self.assertEqual(pre["bodies"][role][KEY], ENCODING)
                    self.assertEqual(pre["source_hashes"][role], sha(raw[role]))
                    self.assertEqual(canonical(pre["bodies"][role]), canonical(frame_body(raw[role])))
                self.assertEqual(pre["protected_manifest"]["PRESERVED_PAYLOAD"]["payload"], keyed_pre["payload"])
                if case == "full":
                    field = {row["field"]: row for row in pre["owner_map"]}["/STATE/payload/instructions/value/1/status"]
                    self.assertEqual(field["source_pointer"], "/payload/instructions/value/1/status")
                    self.assertEqual(field["value_sha256"], sha(canonical("ACTIVE")))
                    self.assertEqual(field["source_sha256"], sha(pair[0]))
                    self.assertIsInstance(pre["bodies"]["STATE"]["payload"]["instructions"]["value"][1], list)

    def test_roundtrip_encode_of_expand_reproduces_wire_bodies(self):
        for case in ("full", "empty"):
            pre = self.parse(self.compact(case))
            encoded = MODULE.encode_protected_rows_v1(pre["payload"])
            wire = oracle_encode(self.keyed(case))
            self.assertEqual(canonical(encoded), canonical({role: wire[role]["payload"] for role in wire}))
            for role in ("STATE", "ROADMAP"):
                body = dict(pre["bodies"][role], payload=encoded[role])
                self.assertEqual(canonical(body), GOLD["cases"][case]["frames"]["compact_v2"][role].split("\n")[16].encode("utf-8"))

    def test_compact_drafts_keep_the_profile_and_match_golden(self):
        for case in ("full", "empty"):
            pre = self.parse(self.compact(case))
            for profile in ("pointer-v2", "group-v1"):
                with self.subTest(case=case, profile=profile):
                    draft = MODULE.derive_hot_pair_v2(pre, transition=None, archive_pointers=F.archive_pointers(pre),
                                                      profile=profile, **F.LIMITS)
                    raw = {"STATE": draft["state_bytes"], "ROADMAP": draft["roadmap_bytes"]}
                    self.assertEqual(hashes(raw), frozen(case, "compact_" + profile))
                    if profile == "group-v1":
                        self.assertEqual(raw, frames(case, "compact_group-v1"))
                    self.assertEqual(draft["payload"], pre["payload"])
                    MODULE.verify_projection_equivalence_v2(pre, draft)
                    wire = {r: frame_body(raw[r]) for r in raw}
                    semantic = {r: dict(wire[r], payload=self.keyed(case)[r]["payload"]) for r in wire}
                    again = self.parse(make_pair(wire, semantic))
                    self.assertEqual(again["payload"], pre["payload"])
                    self.assertEqual(again["bodies"]["STATE"][KEY], ENCODING)

    def test_keyed_inputs_are_byte_identical_to_the_base_projection(self):
        base = base_module()
        pairs = [F.fixture_pair(), F.fixture_pair(F.native_profile_bodies()),
                 make_pair(self.keyed("full")), make_pair(self.keyed("empty"))]
        for index, pair in enumerate(pairs):
            with self.subTest(pair=index):
                state, roadmap, owners, artifacts = pair
                old = base.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)
                new = self.parse(pair)
                self.assertTrue(MODULE._v2_same(old, new))
                self.assertNotIn(KEY, new["bodies"]["STATE"])
                for profile in ("pointer-v2", "group-v1"):
                    a = base.derive_hot_pair_v2(old, transition=None, archive_pointers=F.archive_pointers(old), profile=profile, **F.LIMITS)
                    b = MODULE.derive_hot_pair_v2(new, transition=None, archive_pointers=F.archive_pointers(new), profile=profile, **F.LIMITS)
                    self.assertEqual((a["state_bytes"], a["roadmap_bytes"]), (b["state_bytes"], b["roadmap_bytes"]))
                    self.assertTrue(MODULE._v2_same(a, b))
                    self.assertTrue(MODULE._v2_same(base.verify_projection_equivalence_v2(old, a),
                                                    MODULE.verify_projection_equivalence_v2(new, b)))
        for case in ("full", "empty"):                          # historical keyed v2/v3 drafts as sources
            pair = make_pair(self.keyed(case))
            old = base.parse_canonical_pair_v2(pair[0], pair[1], owner_map=pair[2], artifacts=pair[3])
            for profile in ("pointer-v2", "group-v1"):
                draft = base.derive_hot_pair_v2(old, transition=None, archive_pointers=F.archive_pointers(old), profile=profile, **F.LIMITS)
                raw = {"STATE": draft["state_bytes"], "ROADMAP": draft["roadmap_bytes"]}
                self.assertEqual(hashes(raw), frozen(case, "keyed_" + profile))
                self.assertNotIn(KEY.encode(), raw["STATE"] + raw["ROADMAP"])
                again = make_pair({r: frame_body(raw[r]) for r in raw})
                self.assertTrue(MODULE._v2_same(base.parse_canonical_pair_v2(again[0], again[1], owner_map=again[2], artifacts=again[3]),
                                                self.parse(again)))

    # -- refusal matrix (codec-decidable, before any expanded payload is returned or validated)
    def test_unknown_encoding_values_refuse(self):
        for value in (None, "columns-v3", "", 1, True, ["columns-v1"]):
            with self.subTest(value=value):
                def mutate(wire, value=value):
                    for role in wire:
                        wire[role][KEY] = value
                self.refuses("UNKNOWN_PROTECTED_ROW_ENCODING", self.compact(wire_mutation=mutate))

    def test_mixed_profiles_between_halves_refuse(self):
        for case, role in (("full", "STATE"), ("full", "ROADMAP"), ("empty", "STATE"), ("empty", "ROADMAP")):
            with self.subTest(case=case, role=role):
                self.refuses("MIXED_PROTECTED_ROW_ENCODING",
                             self.compact(case, wire_mutation=lambda wire, role=role: wire[role].pop(KEY)))

    def test_row_width_refuses_with_role_path_and_index(self):
        cases = [(lambda w: rows(w, "STATE", "instructions")[1].pop(), "STATE /payload/instructions/value/1"),
                 (lambda w: rows(w, "STATE", "terminal", "one_shots")[0].append("extra"), "STATE /payload/terminal/value/one_shots/0"),
                 (lambda w: rows(w, "ROADMAP", "deferrals")[2].insert(2, "inserted"), "ROADMAP /payload/deferrals/value/2"),
                 (lambda w: rows(w, "ROADMAP", "obligations")[0].clear(), "ROADMAP /payload/obligations/value/0")]
        for mutate, where in cases:
            with self.subTest(where=where):
                message = self.refuses("PROTECTED_ROW_WIDTH", self.compact(wire_mutation=mutate))
                self.assertIn(where, message)

    def test_column_types_refuse(self):
        cases = [("STATE", "instructions", None, 0, 0, 7), ("STATE", "instructions", None, 0, 6, "evidence"),
                 ("STATE", "instructions", None, 0, 6, [1]), ("STATE", "instructions", None, 0, 8, 0),
                 ("STATE", "instructions", None, 0, 9, None), ("STATE", "andons", None, 0, 3, None),
                 ("STATE", "terminal", "markers", 0, 4, {"x": 1}), ("ROADMAP", "deferrals", None, 0, 5, ["t"]),
                 ("STATE", "steers", None, 0, 2, False), ("STATE", "authorisations", None, 0, 7, None)]
        for role, group, sub, index, column, value in cases:
            with self.subTest(group=group, sub=sub, column=column, value=value):
                def mutate(w, a=(role, group, sub, index, column, value)):
                    rows(w, a[0], a[1], a[2])[a[3]][a[4]] = a[5]
                self.refuses("PROTECTED_COLUMN_TYPE", self.compact(wire_mutation=mutate))

    def test_column_codes_refuse_booleans_and_out_of_range(self):
        cases = []
        for role, group, sub, (columns, codes) in LISTS:
            for column, names in codes.items():
                for value in (True, False, -1, len(names), "0", None, names[0]):
                    cases.append((role, group, sub, columns.index(column), value))
        for role, group, sub, column, value in cases:
            with self.subTest(group=group, sub=sub, column=column, value=value):
                def mutate(w, a=(role, group, sub, column, value)):
                    rows(w, a[0], a[1], a[2])[0][a[3]] = a[4]
                self.refuses("PROTECTED_COLUMN_CODE", self.compact(wire_mutation=mutate))

    def test_maximum_codes_are_admitted(self):
        def mutate(keyed):
            rows(keyed, "STATE", "andons")[0]["status"] = "UNRESOLVED"
            rows(keyed, "ROADMAP", "deferrals")[0]["status"] = "BLOCKED"
            rows(keyed, "STATE", "instructions")[2]["applicability"] = "UNRESOLVED"
        pre = self.parse(self.compact(keyed_mutation=mutate))
        self.assertEqual(pre["payload"]["STATE"]["andons"]["value"][0]["status"], "UNRESOLVED")
        self.assertEqual(pre["payload"]["ROADMAP"]["deferrals"]["value"][0]["status"], "BLOCKED")

    def test_mixed_representation_refuses(self):
        def object_row(wire):
            rows(wire, "STATE", "steers")[1] = copy.deepcopy(rows(self.keyed(), "STATE", "steers")[1])
        self.refuses("PROTECTED_ROW_REPRESENTATION", self.compact(wire_mutation=object_row))
        for mutate in (lambda w: w["STATE"]["payload"]["andons"].update(value={}),
                       lambda w: w["STATE"]["payload"]["terminal"].update(value=[]),
                       lambda w: w["STATE"]["payload"]["terminal"]["value"].pop("markers")):
            self.refuses("PROTECTED_ROW_REPRESENTATION", self.compact(wire_mutation=mutate))

    def keyed_fault(self, *mutations):
        keyed = self.keyed()
        wire = copy.deepcopy(keyed)
        for mutate in mutations:
            mutate(wire)
        return make_pair(wire, keyed)

    def test_absent_profile_keeps_base_refusals_and_order(self):
        def arrays(wire):
            for role, group, sub, (columns, _codes) in LISTS:
                target = rows(wire, role, group, sub)
                target[:] = [[row[c] for c in columns] for row in target]
        def obligation_array(wire):
            rows(wire, "ROADMAP", "obligations")[0] = ["obligation-1", 1, "d", "s", []]
        def bad_route(wire):
            wire["STATE"]["payload"]["continuation"]["value"]["route"] = "sideways"
        self.same_refusal_as_base(self.keyed_fault(arrays), "instruction has missing or unknown fields")
        self.same_refusal_as_base(self.keyed_fault(obligation_array), "protected record has missing or unknown fields")
        # Two simultaneous faults: the earlier STATE fault must win, exactly as in base.
        self.same_refusal_as_base(self.keyed_fault(obligation_array, bad_route), "continuation route is outside its closed vocabulary")
        self.same_refusal_as_base(self.keyed_fault(lambda w: w["STATE"].update(schema_version="implementaudit.canonical-pair.v3")),
                                  "mixed canonical-pair v2/v3 bodies refused")
        self.same_refusal_as_base(self.keyed_fault(lambda w: w["STATE"]["payload"]["andons"].update(owner="ROADMAP.md")),
                                  "andons native owner mismatch")
        self.same_refusal_as_base(self.keyed_fault(lambda w: w["ROADMAP"]["payload"].update(andons=w["STATE"]["payload"].pop("andons"))),
                                  "STATE payload has missing or unknown fields")

    def test_derived_validator_vocabularies_keep_base_refusals(self):
        """The incumbent row validators now read the codec tables; keyed refusals must stay base-identical."""
        cases = [(lambda w: rows(w, "ROADMAP", "deferrals")[0].update(revisit_trigger=""), "protected revisit_trigger must be a nonempty string"),
                 (lambda w: rows(w, "ROADMAP", "deferrals")[0].update(status="OPEN"), "protected status is outside its closed vocabulary"),
                 (lambda w: rows(w, "STATE", "steers")[0].update(status="READY"), "protected status is outside its closed vocabulary"),
                 (lambda w: rows(w, "STATE", "andons")[0].update(description=""), "protected description must be a nonempty string"),
                 (lambda w: rows(w, "ROADMAP", "obligations")[0].update(scope=""), "protected scope must be a nonempty string"),
                 (lambda w: rows(w, "STATE", "andons")[0].update(revisit_trigger="x"), "protected record has missing or unknown fields"),
                 (lambda w: rows(w, "STATE", "instructions")[0].update(applicability="ACTIVE"), "applicability is outside its closed vocabulary"),
                 (lambda w: rows(w, "STATE", "authorisations")[0].update(status="OPEN"), "instruction status is outside its closed vocabulary"),
                 (lambda w: rows(w, "STATE", "instructions")[0].pop("supersedes"), "instruction has missing or unknown fields"),
                 (lambda w: rows(w, "STATE", "terminal", "markers")[0].update(kind="ONE_SHOT"), "terminal record kind mismatch"),
                 (lambda w: rows(w, "STATE", "terminal", "handoffs")[0].update(status="OPEN"), "terminal status is outside its closed vocabulary"),
                 (lambda w: w["STATE"]["payload"]["terminal"]["value"].update(extra=[]), "terminal has missing or unknown fields")]
        for index, (mutate, expected) in enumerate(cases):
            with self.subTest(case=index):
                self.same_refusal_as_base(self.keyed_fault(mutate), expected)

    def test_public_parse_signature_is_the_base_signature_and_transform_is_private(self):
        self.assertEqual(str(inspect.signature(MODULE.parse_canonical_pair_v2)),
                         str(inspect.signature(base_module().parse_canonical_pair_v2)))
        for name in ("expand_protected_rows_v1", "verify_protected_row_roundtrip_v1"):
            self.assertFalse(hasattr(MODULE, name), name + " must not be a public unchecked transform")
        self.assertTrue(all(p.default is inspect.Parameter.empty for p in inspect.signature(MODULE._v4_intake).parameters.values()),
                        "intake must be given the actual wire charge and limit")

    def test_unknown_and_mixed_pair_schema_refuse_at_intake(self):
        def schema(*values):
            def mutate(wire):
                for role, value in zip(("STATE", "ROADMAP"), values):
                    wire[role]["schema_version"] = value
            return mutate
        self.refuses("canonical schema/role mismatch", self.compact(wire_mutation=schema(*["implementaudit.canonical-pair.v9"] * 2)))
        for values in (("implementaudit.canonical-pair.v3", "implementaudit.canonical-pair.v2"),
                       ("implementaudit.canonical-pair.v2", "implementaudit.canonical-pair.v3")):
            self.refuses("mixed canonical-pair v2/v3 bodies refused", self.compact(wire_mutation=schema(*values)))

    def test_group_placement_and_owner_refuse_at_intake(self):
        def move(wire):
            wire["ROADMAP"]["payload"]["andons"] = wire["STATE"]["payload"].pop("andons")
        self.refuses("PROTECTED_GROUP_PLACEMENT", self.compact(wire_mutation=move))
        self.refuses("PROTECTED_GROUP_PLACEMENT", self.compact(wire_mutation=lambda w: w["ROADMAP"]["payload"].update(
            native_episode={"owner": "R0033/continuity", "value": {}})))
        for role, group, owner in (("STATE", "andons", "ROADMAP.md"), ("STATE", "identity", "STATE.md"),
                                   ("ROADMAP", "deferrals", "STATE.md"), ("ROADMAP", "frontier", "ROADMAP.md")):
            with self.subTest(group=group):
                self.refuses("PROTECTED_GROUP_OWNER", self.compact(
                    wire_mutation=lambda w, a=(role, group, owner): w[a[0]]["payload"][a[1]].update(owner=a[2])))
        self.refuses("PROTECTED_GROUP_OWNER", self.compact(wire_mutation=lambda w: w["STATE"]["payload"]["steers"].update(extra=1)))

    def test_literal_wire_float_code_and_duplicate_key_refuse(self):
        state, roadmap, owners, artifacts = self.compact()
        first = frame_body(state)["payload"]["andons"]["value"][0]
        needle = canonical(first[:2])[:-1]                    # '["andon-1",<code>'
        self.assertIn(needle, state)
        self.refuses("canonical JSON body is invalid", (state.replace(needle, needle + b".0", 1), roadmap, owners, artifacts))
        wrapper = b'"andons":{"owner":"STATE.md",'
        self.assertIn(wrapper, state)
        self.refuses("canonical JSON body is invalid",
                     (state.replace(wrapper, wrapper + b'"owner":"STATE.md",', 1), roadmap, owners, artifacts))

    def test_terminal_kind_in_wrong_list_refuses(self):
        for sub, code in (("one_shots", 1), ("markers", 0), ("handoffs", 3), ("external_effects", 2)):
            with self.subTest(sub=sub):
                def mutate(w, sub=sub, code=code):
                    rows(w, "STATE", "terminal", sub)[0][1] = code
                self.refuses("PROTECTED_TERMINAL_KIND", self.compact(wire_mutation=mutate))

    def test_noncanonical_lexical_and_reencoding_refuse(self):
        state, roadmap, owners, artifacts = self.compact()
        for old, new in ((b'"columns-v1"', b'"columns-v1" '), (b'"record_id":', b'"record_id" :')):
            spaced = state.replace(old, new, 1)
            self.assertNotEqual(spaced, state)
            self.refuses("JSON body is not canonical exact bytes", (spaced, roadmap, owners, artifacts))
        first = frame_body(state)["payload"]["andons"]["value"][0]
        needle = canonical(first)
        zero = needle.replace(b"," + str(first[1]).encode() + b",", b",-0,", 1) if first[1] == 0 else None
        if zero:
            self.refuses("JSON body is not canonical exact bytes", (state.replace(needle, zero, 1), roadmap, owners, artifacts))
        encode = MODULE.encode_protected_rows_v1
        for tamper in (lambda p: p["STATE"]["andons"]["value"][0].update(status="DONE"),
                       lambda p: p["ROADMAP"]["obligations"]["value"].reverse(),
                       lambda p: p["STATE"]["instructions"]["value"][1]["evidence_refs"].reverse(),
                       lambda p: p["STATE"]["instructions"]["value"][0].update(expires_at="")):
            def injected(payload, tamper=tamper):           # expanded payload disagrees with the wire
                payload = copy.deepcopy(payload)
                tamper(payload)
                return encode(payload)
            with mock.patch.object(MODULE, "encode_protected_rows_v1", side_effect=injected):
                self.refuses("NONCANONICAL_PROTECTED_ROW_ENCODING", (state, roadmap, owners, artifacts))

    def test_roundtrip_failure_stops_before_any_semantic_validator(self):
        calls = []
        def injected(payload):
            calls.append(1)
            raise MODULE.ProjectionV2Error("NONCANONICAL_PROTECTED_ROW_ENCODING: injected")
        with mock.patch.object(MODULE, "encode_protected_rows_v1", side_effect=injected):
            self.refuses("NONCANONICAL_PROTECTED_ROW_ENCODING", self.compact())
            self.parse(make_pair(self.keyed()))              # absent profile: no round trip
        self.assertEqual(calls, [1])

    def test_expansion_bound_minus_one_at_limit_and_plus_one(self):
        for case in ("full", "empty"):
            charge = GOLD["cases"][case]["expansion_charge"]
            pair = self.compact(case)
            self.parse(pair, limit=charge + 1)                 # charge is limit - 1
            self.parse(pair, limit=charge)                     # charge is at the limit
            with mock.patch.object(MODULE, "_v2_clone", side_effect=AssertionError("allocated before the bound")):
                self.refuses("PROTECTED_EXPANSION_BOUND", pair, limit=charge - 1)   # one over
        keyed = make_pair(self.keyed())
        self.parse(keyed, limit=1)                             # historical keyed rows carry no expansion charge

    def test_encode_refuses_rows_it_cannot_represent(self):
        payload = {role: copy.deepcopy(self.keyed()[role]["payload"]) for role in ("STATE", "ROADMAP")}
        for tamper, reason in ((lambda p: p["STATE"]["andons"]["value"][0].update(status="LATER"), "PROTECTED_COLUMN_CODE"),
                               (lambda p: p["STATE"]["andons"]["value"][0].pop("scope"), "PROTECTED_ROW_REPRESENTATION"),
                               (lambda p: p["ROADMAP"]["obligations"]["value"][0].update(extra="x"), "PROTECTED_ROW_REPRESENTATION"),
                               (lambda p: p["STATE"]["andons"]["value"].append(["andon-9"]), "PROTECTED_ROW_REPRESENTATION")):
            value = copy.deepcopy(payload)
            tamper(value)
            with self.assertRaises(MODULE.ProjectionV2Error) as caught:
                MODULE.encode_protected_rows_v1(value)
            self.assertTrue(str(caught.exception).startswith(reason), str(caught.exception))

    # -- incumbent owners stay authoritative over the expanded population
    def test_incumbent_refusals_still_apply_after_expansion(self):
        def swap(keyed_wire):
            row = rows(keyed_wire, "STATE", "andons")[0]
            row[2], row[3] = row[3], row[2]
        self.refuses("owner map leaf binding mismatch", self.compact(wire_mutation=swap), early=False)
        def duplicate(keyed):
            rows(keyed, "STATE", "andons")[0]["record_id"] = "steer-1"
        self.refuses("protected record identity is ambiguous", self.compact(keyed_mutation=duplicate), early=False)
        def cross_file(keyed):                             # encoded STATE row vs encoded ROADMAP row
            rows(keyed, "ROADMAP", "obligations")[0]["record_id"] = rows(keyed, "STATE", "andons")[0]["record_id"]
        self.refuses("protected record identity is ambiguous", self.compact(keyed_mutation=cross_file), early=False)
        def encoded_to_object(keyed):                      # encoded row vs object-form dependency row
            rows(keyed, "ROADMAP", "dependencies")[0]["record_id"] = rows(keyed, "STATE", "steers")[0]["record_id"]
        self.refuses("protected record identity is ambiguous", self.compact(keyed_mutation=encoded_to_object), early=False)
        keyed = self.keyed()
        wire = oracle_encode(keyed)
        keyed_raw = F.render_pair(keyed)
        state, roadmap, _owners, artifacts = make_pair(wire, keyed)
        artifacts_keyed = dict(artifacts)
        owners = F.build_owner_map(keyed, keyed_raw, artifacts_keyed)
        self.refuses("owner rows do not bind complete source bytes", (state, roadmap, owners, artifacts), early=False)


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-golden"]:
        write_golden()
        print("wrote", GOLDEN)
    else:
        unittest.main()
