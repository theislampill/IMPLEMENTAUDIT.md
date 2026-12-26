"""Frozen route-projection controls; constructed data grants no native credit."""
import ast
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(sys.argv.pop(1)).resolve()
spec = importlib.util.spec_from_file_location("oe_native_route_tests", ROOT / "scripts/operational-evidence.py")
oe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oe)
SEED = json.loads((ROOT / "fixtures/operational-evidence/review-native-before.json").read_bytes())


from unittest.mock import patch

# These are explicit injected source/interface inputs, never native witnesses.
LANE = PurePosixPath('/r0038-source-interface-fixture')
PEERS = ROOT / 'source-peers/route-graph/skills/implementaudit/scripts'
def load_peer(name):
    path = PEERS / name
    return oe._native_module_from_bytes(path.read_bytes(), path,
        'fixture_' + name.replace('-', '_'), '$fixture.owner')
RT = load_peer('route-transaction.py')
WG = load_peer('compile-work-graph.py')

def h(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def ident(text):
    return {'identity': text, 'digest': 'sha256:' + h({'identity': text})}

def seal(value):
    value = copy.deepcopy(value)
    value.pop('digest', None)
    value['digest'] = h(value)
    return value

def record(root):
    scope = ident('review:bounded')
    boundary = {'kind': 'handoff-resume', 'event_id': 'nonprotected-source-control'}
    boundary['digest'] = 'sha256:' + h(boundary)
    action = {'identity': 'review', 'class': 'INDEPENDENT_REVIEW', 'argv': ['route-trigger', 'INDEPENDENT_REVIEW']}
    action['digest'] = 'sha256:' + h(action)
    return dict(schema='implementaudit.route-decision.v1', predicate_version='R0033.route-predicate.v1',
        controller_id='bounded-control', claim_id='1' * 32, explicit_run_root=str(root),
        continuity_generation='G000A', continuity_receipt='refs/implementaudit/continuity-receipts/bounded-control/G000A@' + 'a' * 40,
        host_id='source-control-host', host_session_id='source-control-session', host_binding_generation='G000B',
        host_correlation_id='sha256:' + 'b' * 64, scope=scope, boundary=boundary, action=action,
        inputs=[dict(identity='test-input', path='input.txt', digest='sha256:' + 'c' * 64, status='CURRENT')],
        record_identity='sha256:' + 'd' * 64, expiry_fingerprint='sha256:' + 'e' * 64,
        decision='REQUIRED', classification='MECHANICALLY_REQUIRED', route_transaction_id='sha256:' + 'f' * 64,
        obligation_id='sha256:' + '1' * 64, route_state='UNSATISFIED')

def summary(rec):
    return dict(controller_id=rec['controller_id'], controller_record_oid='2' * 40,
        ref='refs/implementaudit/route-decisions/' + rec['controller_id'], record_oid='3' * 40,
        **{k: rec[k] for k in ('record_identity', 'decision', 'classification', 'route_transaction_id', 'obligation_id', 'route_state')})

def export_value(rec):
    """Actual new adapter, with pre-existing native IO predicates injected."""
    route = summary(rec)
    with patch.object(RT, 'validate_pure_current_route', return_value=route), \
         patch.object(RT, 'current_ref', return_value=(route['record_oid'], rec)), \
         patch.object(RT, 'validate_canonical_route_record_bytes'):
        return RT.read_current_route_scope_v1(LANE, rec['controller_id'])

def binding(rec):
    return dict(acquisition='NATIVE_CONTINUITY_VERIFIED', controller=rec['controller_id'], claim=rec['claim_id'],
        receipt=rec['continuity_receipt'], epoch=rec['continuity_generation'], candidate_head='4' * 40,
        candidate_tree='5' * 40, worktree_digest='6' * 64, continuity_helper_digest='7' * 64,
        read_set={}, input_root_identity=hashlib.sha256(str(LANE).encode()).hexdigest())

def node(name, *, kind='TASK', scopes=(), requires=()):
    return dict(id=name, parent=None if name == 'root' else 'root', kind=kind, state='OPEN', requires=list(requires),
        optional=[], reads=[], writes=[], acceptance=[], resources=[], authority=[], effect='READ_ONLY',
        authorization='PERMITTED', independence='KNOWN', resource_demand=1, rank=0, route_scopes=list(scopes),
        logical_delivery=None, future_consumer=None, invalidators=[], independent_results=True,
        context=dict(locality='GOVERNOR', governor_cost=1, child_cost=2, return_cost=1, useful_value=3), done_evidence=None)

def fenced(value):
    return ('```implementaudit-work-graph\n' + json.dumps(value, ensure_ascii=False) + '\n```\n').encode()

def snapshot(rec, *, version=2):
    first = dict(schema='implementaudit.work-graph-route-fact.v1',
        scope=rec['scope']['identity'], obligation=rec['obligation_id'], generation='G000A', binding='legacy',
        continuity='legacy', status='SATISFIED', satisfaction='caller-yes', expected_satisfaction='caller-yes', source_digest='9' * 64)
    nodes = [node('root', kind='PLAN'), node('scoped', scopes=[rec['scope']['identity']]),
        node('scoped_two', scopes=[rec['scope']['identity'], 'second-boundary']),
        node('dependent', requires=['scoped']), node('independent'), node('uncovered', scopes=['second-boundary'])]
    state = dict(schema='implementaudit.native-state.v1', campaign='source-control', root='root', original_scope='source-interface',
        nodes=sorted(n['id'] for n in nodes), event=dict(id='event-one', kind='REDERIVE', subject='root'),
        context=dict(host_capacity=4, operator_ceiling=None, reserve=0, route_facts=[] if version == 2 else [first], outstanding_deliveries=[]))
    return {'STATE.md': fenced(state), 'ROADMAP.md': fenced(dict(schema='implementaudit.native-roadmap.v1', phases=[])),
            'tasks/controls.md': fenced(dict(schema='implementaudit.native-spec.v1', nodes=nodes))}

def native_compile(rec):
    observed = WG._RouteScopeObservation(export_value(rec), WG._NATIVE_ROUTE_OBSERVATION_KEY)
    # Explicit fixture injection. This is not acquired native evidence.
    return WG._compile_native_documents_v1(snapshot(rec), binding(rec), _route_observation=observed)

class NativeRouteProjectionTests(unittest.TestCase):
    def test_source_peer_inventory_and_cross_source_pins(self):
        for group in ("route-graph", "native-runtime"):
            directory = ROOT / "source-peers" / group
            manifest = json.loads((directory / "SOURCE_MANIFEST.json").read_bytes())
            declared = set()
            for row in manifest["files"]:
                path = ROOT / row["path"]
                self.assertFalse(path.is_symlink())
                self.assertEqual(path.resolve(), path)
                self.assertTrue(path.is_relative_to(directory))
                self.assertEqual(path.relative_to(directory).as_posix(), row["materialized_path"])
                self.assertNotIn(path, declared)
                declared.add(path)
                raw = path.read_bytes()
                self.assertEqual(len(raw), row["bytes"])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
            alias_root = directory / "prospective-or"
            if group == "native-runtime" and ("prospective_or_files" in manifest or alias_root.exists()):
                expected_names = {"compaction-source-owner-codex-app.py", "owned_stdio_loop.py"}
                aliases = manifest["prospective_or_files"]
                self.assertEqual(len(aliases), len(expected_names))
                for row in aliases:
                    path = ROOT / row["path"]
                    self.assertIn(path.name, expected_names)
                    self.assertEqual(path, alias_root / path.name)
                    self.assertEqual(path.resolve(), path)
                    self.assertFalse(path.is_symlink())
                    self.assertNotIn(path, declared)
                    self.assertEqual(row["materialized_path"], f"skills/implementaudit/scripts/{path.name}")
                    body = path.read_bytes()
                    self.assertEqual(len(body), row["bytes"])
                    self.assertEqual(hashlib.sha256(body).hexdigest(), row["sha256"])
                    declared.add(path)
            if group == "native-runtime" and "prospective_or_unselected_caller" in manifest:
                row = manifest["prospective_or_unselected_caller"]
                # DG18 records reviewed preimage identities beside the current unselected caller.
                preimages = {key for key in row if key.startswith("dg18_") and key.endswith("_preimage")}
                self.assertEqual(set(row) - preimages, {"path", "bytes", "sha256", "state"})
                for key in preimages:
                    self.assertEqual(set(row[key]), {"bytes", "sha256"})
                    self.assertIsInstance(row[key]["bytes"], int)
                    self.assertRegex(row[key]["sha256"], r"\A[0-9a-f]{64}\Z")
                self.assertEqual(row["state"], "UNSELECTED_SOURCE_ONLY")
                path = ROOT / row["path"]
                self.assertEqual(path, alias_root / "owned_stdio_or_start.py")
                self.assertEqual(path.resolve(), path)
                self.assertFalse(path.is_symlink())
                self.assertNotIn(path, declared)
                body = path.read_bytes()
                self.assertEqual(len(body), row["bytes"])
                self.assertEqual(hashlib.sha256(body).hexdigest(), row["sha256"])
                slots = [item.value for item in ast.parse(body).body if isinstance(item, ast.Assign)
                         and any(isinstance(t, ast.Name) and t.id == "OR_STAGE_A_GRANT_PIN"
                                 for t in item.targets)]
                self.assertEqual(len(slots), 1)
                self.assertIsInstance(slots[0], ast.Constant)
                self.assertIsNone(slots[0].value)
                declared.add(path)
            retained_root = directory / "c02-retained"
            if group == "native-runtime" and ("retained_c02" in manifest or retained_root.exists()):
                retained = manifest["retained_c02"]
                self.assertEqual(set(retained), {"state", "files"})
                self.assertEqual(retained["state"], "RETAINED_SOURCE_NOT_NATIVE_ADMISSION")
                self.assertTrue(retained["files"])
                for row in retained["files"]:
                    self.assertEqual(set(row), {"path", "bytes", "sha256", "mode"})
                    path = ROOT / row["path"]
                    self.assertEqual(path.parent, retained_root)
                    self.assertEqual(path.resolve(), path)
                    self.assertFalse(path.is_symlink())
                    self.assertNotIn(path, declared)
                    raw = path.read_bytes()
                    self.assertEqual(len(raw), row["bytes"])
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                    self.assertIn(row["mode"], {"100644", "100755"})
                    if sys.platform != "win32":
                        self.assertEqual(path.stat().st_mode & 0o777, int(row["mode"][-3:], 8))
                    declared.add(path)
            additive = manifest.get("additive_host_source_peers")
            if group == "native-runtime" and additive is not None:
                # Additive host occurrence sources: pinned source only, never C02 members or native admission.
                self.assertEqual(additive["native_admission"], "NOT_ESTABLISHED_BY_SOURCE_COPY")
                self.assertIs(additive["codex_members_changed"], False)
                self.assertTrue(additive["files"])
                for row in additive["files"]:
                    self.assertEqual(row["state"], "UNSELECTED_SOURCE_ONLY")
                    path = ROOT / row["path"]
                    self.assertTrue(path.is_relative_to(directory))
                    self.assertEqual(path.resolve(), path)
                    self.assertFalse(path.is_symlink())
                    self.assertNotIn(path, declared)
                    raw = path.read_bytes()
                    self.assertEqual(len(raw), row["bytes"])
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                    self.assertIn(row["mode"], {"100644", "100755"})
                    declared.add(path)
            actual = {p for p in directory.rglob("*") if p.is_file() and p.name != "SOURCE_MANIFEST.json"}
            self.assertEqual(actual, declared)
        primary = (ROOT / "scripts/operational-evidence.py").read_bytes()
        producer = (PEERS / "route-transaction.py").read_bytes()
        self.assertEqual(WG._NATIVE_STATIC_OWNER_SHA256, hashlib.sha256(primary).hexdigest())
        self.assertEqual(WG._NATIVE_STATIC_OWNER_BYTES, len(primary))
        self.assertEqual(WG._NATIVE_ROUTE_PRODUCER_PROFILES_V1[WG._NATIVE_ROUTE_PRODUCER_SHA256],
                         WG._NATIVE_ROUTE_PRODUCER_BYTES)
        self.assertEqual(WG._NATIVE_ROUTE_PRODUCER_PROFILES_V1.get(hashlib.sha256(producer).hexdigest()),
                         len(producer))
        self.assertNotIn(hashlib.sha256(producer + b"\n").hexdigest(), WG._NATIVE_ROUTE_PRODUCER_PROFILES_V1)

    def test_compiler_allocation_does_not_enlarge_generic_reads(self):
        # The D8 compiler allowance applies only to the selected compiler.
        # Preserve the default bound and exercise each real refusal path.
        self.assertEqual(oe._DG18_COMPILER_ALLOCATION_BYTES_V2, 524288)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'size-control'
            for limit, options in ((262144, {}), (524288, {'maximum': oe._DG18_COMPILER_ALLOCATION_BYTES_V2})):
                with self.subTest(limit=limit):
                    data = b'x' * limit
                    path.write_bytes(data)
                    self.assertEqual(oe._native_file(path, '$fixture.boundary', **options), data)
                    path.write_bytes(data + b'x')
                    with self.assertRaises(oe.OperationalEvidenceError) as refusal:
                        oe._native_file(path, '$fixture.boundary', **options)
                    self.assertEqual(refusal.exception.code, 'OE_NATIVE_CURRENT_FILE')
                    self.assertEqual(refusal.exception.path, '$fixture.boundary')

    def test_current_compiler_bound_and_ordered_profile_history(self):
        # Preserve the original plain fingerprint rows while checking the real reader.
        history = json.loads((ROOT / 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-profile-history-v34.json').read_bytes())
        previous_static = ['cc9c176794edf6d3aec64ad25a480a5c580109f2961dae87fd4c5138b3ce003a', 449237]
        current_static = ['bb7e2a0e745d0cd453b35802b63d60481765a959c98a5fa086053e23165ff880', 453115]
        # Merge-parent currents (DG18 5e4f639a, then main 1d0c64bf) follow the merged current.
        parent_statics = [['a15727f6453410f65c5c140ca43421579d6ddf485ae1aa5aa1945f769326712a', 450533],
                          ['e8877c46ebe0a015561ba85c5bae373611cc4032e3e911fd6f5dedc6bc7bdb39', 445513]]
        previous_route = ['2308eb3ca555489de9a349bd6879a7163086da8e9fbe06bc45bb04b980b964cc', 409328]
        parent_routes = [['9afbc7e3a54059f9a7065c24b37a84d91bdc4dfd96a7ef0f508b5b1eb8e9c9e4', 409651],
                         ['d39bb7bea69517a958c4749402a34aa83b687ac6005630d6badb0ea3569a1e5a', 408518]]
        current_route = ['42a489109e8ebec2657cd7796f5f3d113fabc8b7072a365b9827e7ab07ae9b3f', 410312]
        # The DG21 composition (main + DG18) selects new currents; DG18's currents become history.
        dg18_current_static, dg18_current_route = current_static, current_route
        parent_statics.append(['9dc859572afbda7177b8e4b3d089ed95beafac1820971eacc850fc6fa79886ff', 475650])
        parent_statics.append(['a88f7fccee8a9d880c0b4f2640a78a17f04c0a36e3a4cb6a912d425d70b0d0d6', 479092])
        parent_statics.append(['af358ff8b9bc9cc933bbfe327ca31c075744fe3d02d9025bf22b2756587d6d92', 482004])
        parent_statics.append(['4c86b982a43317a758ff8e5e714d806965b3584745694263adab6d608f17041c', 483281])
        parent_statics.append(['e2747d4a4d68f5bb4afe048d2dac8b84ee90104a093dc239a60030e9e3ddf81a', 484558])
        parent_statics.append(['c3a82570a644340fc9fd6d73ab65dc538d5adf6bd3b54e7b82af45a89b51f090', 485835])
        parent_statics.append(['ec2a05ae8a8dc8ad7690f5e80e12d801d9ba97b6a82ce0082d75e1ee5dedcb72', 487112])
        parent_statics.append(['49c0aea258d9758c6f0e2b5b8735eb8b0f760d418c06f21fbe21c98f0f8fcaa7', 488389])
        parent_statics.append(['a4e2b45eda5510024549400a8585d0b2fb390bb52343e2422173c08c61ab2d76', 489666])
        parent_statics.append(['22181b20259e4348b04f8889c24b71abf94157fc5a9f4769bb40ff807f4cddef', 490943])
        parent_statics.append(['ce9268ae690f3144532c948a4196912a13abcb8251546498dda21cc14c30aca3', 492220])
        parent_statics.append(['ed87c00a460661f16a440040fb900a5d531ea55c968f9fb4b4350887f50b5276', 493497])
        parent_statics.append(['3bc035128639a846deb5ae80c471d76265483a10d4bf49f38212c3202275ea7b', 494774])
        parent_statics.append(['35c7a710f59fb74ff8ec4711dd4681ed07e1d7fdc37cc2b2a8bd4e843b8396e4', 496051])
        parent_statics.append(['1c8ed025947a8d6e35df8701c0c2d439cc3e3c79132642a826f96f003bcb1f02', 497328])
        parent_statics.append(['94dfe9a72438b350fc4535e837113d1c6eadde54efe190ee39acc21fd986b499', 498605])
        parent_statics.append(['9734c224044cb2d1d3d5115f7d41b77644a17c4da1f75c2157a8310866d683d2', 499882])
        parent_statics.append(['0b8aabaa6af78e54cb5ff797f29eaf22c02baa26c4be9f8f2f8edfe5ef4aa262', 501159])
        parent_statics.append(['040374583f8c17067909ba11e81124e7e6c06e623951a7c0e2a7707bbd525342', 502436])
        parent_statics.append(['7bc3502b75ca019c09e16e1f5eeee090a4a460f4a80302225c16e682ffd5cd4b', 503713])
        parent_statics.append(['c2eac785eec135c6cf816c453dc4ffde3ec05a3d5abb3f30f185a0b84e7a9d54', 504990])
        parent_statics.append(['c7834583ccf2e4e0fe3fcd507f89ce82a54f48cfc5aa9d12facf7ff0318f0437', 506267])
        parent_statics.append(['928fa38f9f6b1873e60bd8df2e4bd110babe2056f6f1fe188813ce278839b6d0', 507544])
        parent_statics.append(['b9d219cdf46cbf419f2549b46f1275fbcf4c2ae4f589fe7ee2fa71bfb6461124', 508821])
        parent_statics.append(['5447dc3507c0d3d182dc4127597c00dfe377d223b799aacc55aa66f37652b163', 510098])
        parent_statics.append(['e5b29700380acb8efb4d32ff54554998b8141d122c660377011a85d77ea2d045', 511375])
        parent_statics.append(['4facf5b9ea751fecafe94ef868190ce1ec503e4fc9e0c4287061f5fd655fdae6', 512766])
        parent_statics.append(['3353c911fa170e1fc039eb94623dbf0951e6f5797d435cedfe3238c1e5f6ec2c', 514043])
        parent_statics.append(['03c86ba3e8b707f4fbd9d3e9549246b68f27eec047610dfb1bd3334c7153e4e3', 515320])
        parent_statics.append(['0c2a14304a72d850c4e458d2e78f48a76e4aeb3b17a729b931e8bc1ea71fbe0b', 516597])
        parent_statics.append(['a32bcafb6465f490c87368ae0abb31d6bf1f44a48cd9bfe38503793a81f7be67', 517874])
        parent_statics.append(['fe55a9adc1289d9e585b4ec1e38c9235cb709a4c9209d2788223fb53edcbcd4c', 519151])
        parent_statics.append(['0efc99c5cb4bf34cd049e7084446ee88991e2d3d5d8d839ca15452cde8babaaa', 520428])
        parent_statics.append(['21b781eefd5e02345dbad82658d15bc7ebbd30a028869223689ad8f221c121b3', 521705])
        parent_statics.append(['1af4b0f024fbc02dbe86461a20a58b9873caee103fb364bc837cfc89495de32d', 522982])
        parent_statics.append(['19937c467b7ab7f7e289ebf849dac499fec55f3374a8bc1089f94e41443e9d02', 524259])
        parent_statics.append(['10bf2e2954cd50c48129f03fdf5c3c35cfe486cdd99149dc29ec10ca7fc7899c', 525536])
        parent_statics.append(['9ea1d58a39c526415d1249d55d02a74e6a0920c673d512b19aa5d182d9e7c10d', 526813])
        parent_statics.append(['9efc3995cfcb84d255986e560be74c0af861927886a2ae4d4d9dd1bbf24d70ec', 528090])
        parent_statics.append(['7cdfda4bb721f628fdf6657ee39843ad63843bebe4646580a20518e6abf07a3b', 529367])
        parent_statics.append(['157459015e470c522e410c6b5e652853aeaf92d2966baa40d99ff7cd4a8cf914', 530644])
        parent_statics.append(['72b27516781c2be4f368c4a30da81915b197b49499673b2d9df5a08e9847a643', 531921])
        parent_statics.append(['9892444d3f4c4db51fbe3bb2f4967ebcf45554bb66f2d58a263605213063e334', 533198])
        parent_statics.append(['d82219fe4887c945514f70b65a6dbdc2364ab1be1822a18777fffc6390dc1d71', 534475])
        parent_statics.append(['f08a9d7d33c359c385af5c481892a5f93809b063c6cd9b84ad5632ca7e2a8e65', 535752])
        parent_statics.append(['db5ae10054b13821e20bf7a01f9854313097b07427458ff446a20c23cb04ce0a', 537029])
        parent_statics.append(['5ba15437207aa731484bc47c17710993a2fb3038e83c00ac8a1be18548b15585', 538306])
        parent_statics.append(['c52fa34ec448b4c4a0c7c51e7039adb270a5259fd723b728ba10d20955c6bc6d', 539583])
        parent_statics.append(['8175d594745a88ebc2a8fd3eb65447cfd6ee572515aff5cd1e294d33ed09f3c5', 540860])
        parent_statics.append(['533e7d8f93d17391966c7f30537d87b79997e0d8b3df7785a1e0d140fdfe3a91', 542137])
        parent_statics.append(['768860f5082e251ddebeb64541a8d5132a4c1ddf58fb520af9c309d2026c99d3', 543414])
        parent_statics.append(['f877b840f2954ccf82e99f34cf2f0699a1c3ab3a1ddf4ad82516599dccec22e4', 544691])
        parent_statics.append(['98a88ebfb7aca6406f064441e134f02b68fe2beb1dd8c2350f23f39ded899679', 545968])
        parent_statics.append(['cc34ab1cb6bbea4e326210b89e673b7e6b316da961450db6c08dd125735cc301', 547245])
        parent_statics.append(['2d3146efd0e7b2663440e169545aaebf77f027b7736b7810e28ab4b3412b550c', 548522])
        parent_statics.append(['dbfe7f5e15f5b763d9ea2700cd19684452b7e151f84146eee62ee280e0d1c2ea', 549799])
        parent_statics.append(['2b67d8b7931c0b6ac35473c8203539e337e65bd59ee57f03b0568e2713f29675', 551076])
        parent_statics.append(['e61c1f30d0409fff3994f6b1eea6be9742685a9d0621770d6e3ad35e6f4c5a00', 552353])
        parent_statics.append(['d1d162413e2290459e9803d86f55c6476512b71b64d4809d2bcedc2c5fd5bb94', 553630])
        parent_statics.append(['e6dec3de21ab166c8c37064e58339501a53e38af2e5e81e78a8343e3c1a25c3f', 554907])
        parent_statics.append(['21585416276a270f18e94fd07e8fabef63add47ec49e4a4e1f8a611f121a4607', 556184])
        current_static = ['472b8b0e9a6468940b3075ead1e02cef21a69ea3ba0ce4d7f2ead6b45dc10c54', 557469]
        parent_routes.append(['47913c1d627c935cb1ad06752f133a1a7a85095007c1c13530be1f2d57799390', 415283])
        parent_routes.append(['ee130e0e26fc2260a8d3394b36f564ba8d55eca58a1467d1cf93e07fd793b647', 415524])
        parent_routes.append(['fceece21593503e853adcdee80e39e00c80377e8748e2c2b60bd1edfdfb46a51', 415765])
        parent_routes.append(['58daa7acd343d431b86a05212c1896dff80b38ab36baf77f1d3b08ce5b444e8b', 416006])
        parent_routes.append(['7e2537256b9a822dd31f2ccff999bd2ce56cf040971e7c082a3d490ac2c8acd9', 416247])
        parent_routes.append(['831bd50622ce561103bcfa79be7222cbc006bec9954fb7a6d2714e818f9990fb', 416488])
        parent_routes.append(['0938aeb8ae81858c0787f6e5b9d1b8fb4595f0e07d59a19a34a36028222f2a75', 416729])
        parent_routes.append(['0cd29c9b80918757fabb4b8f5e75f322f6653cc61a15b7ed0647a85e0d5a93a1', 416970])
        parent_routes.append(['c5a480cca96ff73a2c35f644d74378a607732a8e753040b3fb5764d8259f515f', 417211])
        parent_routes.append(['203d99f6f573bba256b4e6b2502b168d63e66f468454753a80540a19d534ce48', 417452])
        parent_routes.append(['4f225b3da8cfeaa8c1243bd0daf95527e70569714fcec6f3d6dbd193d5e8683c', 417693])
        parent_routes.append(['1adbe40d82aa35a119adb92d1ec306f42002ada5153c30ec0a173f42b858265b', 417934])
        parent_routes.append(['6aa88f47a63570e6b3b4d4363b30c476c30a4e8436394a62211072f12dde5124', 418175])
        parent_routes.append(['d6cd99ff1a8242beac782be7425818aa62465dc9435fff3abc38ec3aac31617b', 418416])
        parent_routes.append(['1fda7003d66582e99c29f6fcb4654fe094149c8ec4e9757b52dd3a1b7733b56b', 418657])
        parent_routes.append(['b59a5b0bd30ef68c7dffea19426e979ef5f9f33d6a71e78a132c7b8448d36191', 418898])
        parent_routes.append(['1616de12d01365018c692f2655bbd4384c1adebdcde4467f5696d24af00508d6', 419139])
        parent_routes.append(['0ba4d55431925f3ec1a1f5e922564307e97ba4d61fb046d2538d896338845920', 419380])
        parent_routes.append(['50b0ed6c5bb946c651c480dd44d3b7d73dc71c253d2b745ba7105be56cc99475', 419621])
        parent_routes.append(['65f4c9830791aec7133f583b14354e51389deaff661d2a12127265a5782696df', 419862])
        parent_routes.append(['805d6de043652605b41f9fa127066971280079be04b67c3a18c3baa465bd9932', 420103])
        parent_routes.append(['aed861ad1ef5ff9ef820ac69886a0c77a3ad10295266a6cc99e9b705a19ff8e0', 420344])
        parent_routes.append(['1dabfbbb29e13c6ba2527d3e25db73888e0d753968556adde12fb901cd6e6d6a', 420585])
        parent_routes.append(['11f90293a6203eb57c263c47ba0c8ebcfd81330af9f955cd586c24def810bc20', 420826])
        parent_routes.append(['98187961dc7be35f5ef5c97703cb9f31e7c98ccc89dc676ce7153c3d1869346f', 421067])
        parent_routes.append(['9fba14d3206d335853bbfed759ed208729dfc4ad420f30a42a1279fb9f23b959', 421308])
        parent_routes.append(['0cd0504a46cd82ad0fce350cfebb9387f8ffeff85bbd5ee88e550085ee8cc4d9', 421549])
        parent_routes.append(['7258d20b5548cfad40467b5bd786fc162a0738bc0ab493e2880c315e54fe8d85', 421790])
        parent_routes.append(['176c2d741d106012cbda367fc7b371bb97d947f12836f86bd101ed1e6a242d06', 422031])
        parent_routes.append(['bc6abf0de97bd608be536c0c0073b098e5fcdd53a46eb5febbf276cbe9e10771', 422272])
        parent_routes.append(['c663c9d48c01ae66ca336e1cff3d6c6ebc9ab26bc1f5c5aecaa37430a7b72e2a', 422513])
        parent_routes.append(['f79a760025b2fc783f56de847224f797427aebcea1c4b40b8f0351a7d81515f5', 422754])
        parent_routes.append(['2460b5738303034d9ef6d60b6bb21daf38d941bc39216e28d63264cfdaee7ca8', 422995])
        parent_routes.append(['15baaee0ffe4c4bb44a1f65caaa4e899c1d63638c872b7c565f5b15d3b60e2fa', 423236])
        parent_routes.append(['739f8fd720cdd29aa2dd9f0b7315a3b3e41182c49d05a821721e9f4d5bb25a1e', 423477])
        parent_routes.append(['72eefcb40d1b476620eba52106be218590ef0433159edb6185897e0a9c95cbca', 423718])
        parent_routes.append(['9e99b1c98469f1334d8f82dca90bf74263597bb0f44289dd43ec2d629baac940', 423959])
        parent_routes.append(['35f3591f6c22523d35073ab2e5ae70ab0fc58e80188efddf8a924822247ef2fa', 424200])
        parent_routes.append(['f6cf1de616cf53e0291152802b18323d3a32b59ae3db92c745fa01549566938e', 424441])
        parent_routes.append(['0133fe8b535e14924ceea57766cdddd10d32ea2a740306c9480a3bfbaecabbbb', 424682])
        parent_routes.append(['fb872f4313a4fc1c4a01cdeede554325a5c475e1bf4150aeac5ce76e93ecaf9d', 424923])
        parent_routes.append(['6eb024cd55bdac4fd4ba23f04b09fc12491655950116bf49d8259a86b47a737c', 425164])
        parent_routes.append(['d1388a517809cb2e51380ec57d9bd0727f576897a0b4fd172b2521ccac502fcd', 425405])
        parent_routes.append(['63feae49124882377069f71a8baa1eaf3afe7b3d1386566192a0f897eda5722f', 425646])
        parent_routes.append(['2de9f4712af92898d960647054d2bb0cd0a940a8750b6993a11c75198a89c439', 425887])
        parent_routes.append(['459cd2a09b953b8b2759f58b720bfe52aa304e5ffabd7edcbedf8a9e1830cfef', 426128])
        parent_routes.append(['b4e9d5ef76b5f97ff998a84cfe38aee8df7ef03a1023e17581207803f9621958', 426369])
        parent_routes.append(['6bcb64e7ec86a87b1db1388ce9f0953ce470bc96d11d28191fc7dbe01317605c', 426610])
        parent_routes.append(['ee8821f9404c8a0ab4035001f2a370f458055fe749dd1185f322936db32fe285', 426851])
        parent_routes.append(['a2ddcd95d86eb0958cb99bc71153081fecba20b20c033b6817751514a3d40868', 427092])
        parent_routes.append(['c866c45ab63812bcaa1c378aeee23a994adb3e2b5997a025d3e8e6eb475629d2', 427333])
        parent_routes.append(['fcdb69c2addfadf0731596c7cd471a59826a5681764fa7acffea4056c221bb1e', 427574])
        parent_routes.append(['125ddae89cdd7f0ba9cdab66ca4838236c16ee6f9d4f1d66844b548d8ae3f575', 427815])
        parent_routes.append(['257978126af9ce94ca87f9d6ce904b0a19b6c58d20a9b651e1c566fed0c20317', 428056])
        parent_routes.append(['b7b61f737ed9bd5916f404697595f832f20700e27bc363025ce6e31f41f33ec5', 428297])
        parent_routes.append(['7115a5c9064c4391839a159f4616d1a8abee21157cf3e3a7a106bc0b56393b8a', 428538])
        parent_routes.append(['31ae41689c9f2bea9d6419d6a68b6c1e2d1a0cb3d5a1819c42fcffab07d6b1e3', 428779])
        parent_routes.append(['49cb3cf5c899bba73893b3e31453373bd3d7bfeeedbeadff99ec01547d296f56', 429020])
        parent_routes.append(['4ec415048ada3f05a649fb0dff9c4fff50f4ca7ff01b56b9b61e7ca0dd1bef65', 429261])
        parent_routes.append(['e39e3a63b6d9f9d76c3fe8a55c62cd553e92363b2634d9293debed718b5765f8', 429502])
        current_route = ['4bea4cb80c11fd0af7bc1f6794a494a163d670b8586855618a9cc5ee43345362', 429743]
        for path, expected in [(ROOT / 'scripts/operational-evidence.py', current_static),
                               (PEERS / 'route-transaction.py', current_route)]:
            raw = path.read_bytes()
            self.assertEqual([hashlib.sha256(raw).hexdigest(), len(raw)], expected)
        paths = {'canonical': ROOT / 'skills/implementaudit/scripts/compile-work-graph.py',
                 'peer': PEERS / 'compile-work-graph.py'}
        for subject, path in paths.items():
            with self.subTest(subject=subject):
                raw = path.read_bytes()
                self.assertLessEqual(len(raw), 524288)
                self.assertEqual(oe._native_file(path, '$fixture.compiler_bound',
                                                 oe._DG18_COMPILER_ALLOCATION_BYTES_V2), raw)
                if len(raw) > 262144:
                    with self.assertRaises(oe.OperationalEvidenceError) as generic:
                        oe._native_file(path, '$fixture.generic')
                    self.assertEqual(generic.exception.code, 'OE_NATIVE_CURRENT_FILE')
                owner = oe._native_module_from_bytes(raw, path, 'bounded_profile_' + subject, '$fixture.compiler')
                for name, expected in history['ordered_profiles'][subject].items():
                    actual = [list(item) for item in getattr(owner, name).items()]
                    if name == '_NATIVE_STATIC_OWNER_PROFILES_V1':
                        retained = [dg18_current_static, *parent_statics, previous_static, *expected]
                        current = current_static
                    elif name == '_NATIVE_ROUTE_PRODUCER_PROFILES_V1':
                        retained = [*expected, previous_route, *parent_routes, dg18_current_route]
                        current = current_route
                    else:
                        self.assertEqual(actual, expected)
                        continue
                    # Composed current is admitted, and no reviewed historical row is lost or duplicated.
                    self.assertIn(current, actual)
                    self.assertEqual(len(actual), len({tuple(row) for row in actual}))
                    for row in retained:
                        self.assertIn(row, actual)

    def material(self, satisfied=False, record_overrides=None):
        rec = record(LANE / ".IMPLEMENTAUDIT/runs/native-route-projection")
        rec.update(record_overrides or {})
        baseline = native_compile(rec)
        if satisfied:
            rec["route_state"] = "SATISFIED"
            rec["record_identity"] = "sha256:" + "7" * 64
            rec["lifecycle"] = {"governor_decision": {"digest": "sha256:" + "8" * 64}}
        graph = native_compile(rec)
        cells = [dict(id=n["id"], deps=n["requires"], optional_deps=n["optional"],
            route_scopes=n["route_scopes"], state=n["state"]) for n in baseline["nodes"]]
        canonical = oe.canonical_json_v1(dict(schema="implementaudit.work-graph.v1",
            population={"total_cells": len(cells)}, cells=cells, serialization_groups={}))
        relation = WG.bind_native_route_relation_v1(graph, canonical)
        collections = copy.deepcopy(SEED["collections"])
        native = collections["native_current"]["value"]
        native.update(schema=oe.NATIVE_CURRENT_SCHEMA, route_graph=graph,
            route_relation=relation, canonical_work_graph=canonical.decode(), route=summary(rec), native_episode=None)
        native["controller"]["id"] = rec["controller_id"]
        native["claim"]["id"] = rec["claim_id"]
        native["claim"].update(run_id="native-route-projection",
            run_root=".IMPLEMENTAUDIT/runs/native-route-projection")
        native["continuity"].update(generation=rec["continuity_generation"],
            source_epoch=rec["continuity_generation"], receipt=rec["continuity_receipt"])
        native["hot"].update(state_sha256=hashlib.sha256(graph["source_documents"]["STATE.md"].encode()).hexdigest(),
            roadmap_sha256=hashlib.sha256(graph["source_documents"]["ROADMAP.md"].encode()).hexdigest(),
            work_graph_sha256=hashlib.sha256(canonical).hexdigest(),
            work_graph_compiler_sha256=hashlib.sha256((PEERS / "compile-work-graph.py").read_bytes()).hexdigest())
        native["frontier"] = WG.compile_frontier_projection(canonical)
        return collections

    def payload(self, collections):
        native = collections["native_current"]["value"]
        native.pop("semantic_sha256", None)
        native["semantic_sha256"] = hashlib.sha256(oe.canonical_json_v1(native)).hexdigest()
        collections["native_current"]["sha256"] = hashlib.sha256(oe.canonical_json_v1(native)).hexdigest()
        built = oe._build_snapshot_material_v1(native, collections,
            (ROOT / "docs/operational-evidence-schema.json").read_bytes(),
            (ROOT / "scripts/operational-evidence.py").read_bytes())
        return json.loads(built["payload_raw"])

    def test_complete_mapping_reaches_query_why_and_self_diff(self):
        value = self.payload(self.material())
        self.assertEqual(oe.diff_snapshots(value, value)["counts"]["changed"], 0)
        rows = oe._snapshot_query_records_v1(value)
        relation, = [row for row in rows if row["record"]["record_type"] == "RouteAffectedNodes"]
        self.assertEqual(relation["record"]["observation"]["affected_nodes"],
            ["dependent", "root", "scoped", "scoped_two"])
        nodes = [row for row in rows if row["record"]["record_type"] == "GovernedWorkNode"]
        self.assertEqual(len(nodes), 6)
        state = {row["record"]["observation"]["id"]: row["record"]["observation"]["state"] for row in nodes}
        self.assertEqual(state["independent"], "READY")
        self.assertEqual(state["scoped"], "BLOCKED")
        oe.explain_history_why_v1(value, relation["record"]["id"])
        scoped = next(row for row in nodes if row["record"]["observation"]["id"] == "scoped")
        why = oe.explain_history_why_v1(value, scoped["record"]["id"])
        self.assertTrue(any(row["record_type"] == "RouteObligation" for row in why["chain"]))
        self.assertTrue(any(row.get("code") == "NATIVE_ROUTE_SCOPE_UNCOVERED"
            for row in oe.evaluate_currentness(value)["missing_or_omitted_state"]))

    def test_satisfaction_recomputes_only_governed_scope(self):
        before, after = self.payload(self.material()), self.payload(self.material(satisfied=True))
        def nodes(value):
            return {row["record"]["observation"]["id"]: row["record"]
                for row in oe._snapshot_query_records_v1(value)
                if row["record"]["record_type"] == "GovernedWorkNode"}
        left, right = nodes(before), nodes(after)
        self.assertEqual(left["independent"], right["independent"])
        self.assertEqual(left["scoped"]["observation"]["state"], "BLOCKED")
        self.assertEqual(right["scoped"]["observation"]["state"], "READY")
        self.assertEqual(right["scoped_two"]["observation"]["state"], "BLOCKED")
        self.assertIn("ROUTE_SCOPE_UNCOVERED", right["scoped_two"]["observation"]["blocked_reasons"])
        changed = oe.diff_snapshots(before, after)["changed"]
        self.assertFalse(any(row["before"].get("id") == left["independent"]["id"] for row in changed))

    def test_rehashed_wrong_mapping_is_refused(self):
        for field, replacement in (("affected_nodes", ["independent"]),
                ("node_population", ["scoped"]), ("route_transaction_id", "sha256:" + "0" * 64),
                ("receipt", "foreign"), ("scope", ident("foreign"))):
            collections = self.material()
            relation = collections["native_current"]["value"]["route_relation"]
            relation[field] = replacement
            relation.update(seal(relation))
            value = self.payload(collections)
            with self.subTest(field=field), self.assertRaises(oe.OperationalEvidenceError):
                oe.diff_snapshots(value, value)

    def test_changed_canonical_graph_cannot_keep_hot_identity(self):
        collections = self.material()
        native = collections["native_current"]["value"]
        native["canonical_work_graph"] += " "
        value = self.payload(collections)
        with self.assertRaises(oe.OperationalEvidenceError):
            oe.diff_snapshots(value, value)

    def rewrite_graph(self, collections, *, foreign_run=False, foreign_input=False, mixed_edges=False):
        native = collections["native_current"]["value"]
        graph = native["route_graph"]
        sources = {path: value.encode() for path, value in graph["source_documents"].items()}
        bound = {key: value for key, value in graph["binding"].items() if key != "source_digest"}
        scope = copy.deepcopy(graph["route_scope"])
        if foreign_run:
            scope["owner"]["explicit_run_root"] = "/foreign/.IMPLEMENTAUDIT/runs/native-route-projection"
        if foreign_input:
            bound["input_root_identity"] = "0" * 64
        if mixed_edges:
            spec = WG._native_document(sources["tasks/controls.md"], "tasks/controls.md", "implementaudit.native-spec.v1")
            next(n for n in spec["nodes"] if n["id"] == "root")["requires"] = ["scoped"]
            sources["tasks/controls.md"] = fenced(spec)
        observed = WG._RouteScopeObservation(seal(scope), WG._CAPTURED_ROUTE_REPLAY_KEY)
        graph = WG._compile_native_documents_v1(sources, bound, _route_observation=observed)
        cells = [dict(id=n["id"], deps=n["requires"], optional_deps=n["optional"],
            route_scopes=n["route_scopes"], state=n["state"]) for n in graph["nodes"]]
        source = oe.canonical_json_v1(dict(schema="implementaudit.work-graph.v1",
            population={"total_cells": len(cells)}, cells=cells, serialization_groups={}))
        native.update(route_graph=graph, route_relation=WG.bind_native_route_relation_v1(graph, source),
            canonical_work_graph=source.decode(), frontier=WG.compile_frontier_projection(source))
        native["hot"]["work_graph_sha256"] = hashlib.sha256(source).hexdigest()

    def test_resealed_foreign_run_or_input_root_refuses(self):
        for mutation in ({"foreign_run": True}, {"foreign_input": True}):
            collections = self.material()
            self.rewrite_graph(collections, **mutation)
            value = self.payload(collections)
            with self.subTest(mutation=mutation), self.assertRaises(oe.OperationalEvidenceError):
                oe.diff_snapshots(value, value)

    def test_dependency_and_containment_remain_distinct_in_why(self):
        collections = self.material()
        self.rewrite_graph(collections, mixed_edges=True)
        value = self.payload(collections)
        rows = oe.query_family(value, "EXECUTION")["rows"]
        for node in ("root", "scoped"):
            record = next(row["record"] for row in rows if row["record"]["record_type"] == "GovernedWorkNode"
                          and row["record"]["observation"]["id"] == node)
            why = oe.explain_history_why_v1(value, record["id"])
            self.assertEqual(why["status"], "FOUND")
            self.assertTrue({"DEPENDS_ON", "PART_OF"} <= {row["relation_type"] for row in why["relations"]})

    def test_frozen_consumers_never_acquire_native_graph(self):
        value = self.payload(self.material())
        # Load-time guard replaces only the owner's acquisition entry. Its pure
        # validation still runs against actual byte-bound source and operands.
        original = oe._native_module_from_bytes
        def load(*args):
            module = original(*args)
            module.read_native_run_v1 = lambda *a, **k: self.fail("frozen consumer acquired native state")
            return module
        with patch.object(oe, "_native_module_from_bytes", side_effect=load), \
                patch.object(oe, "collect_native_current", side_effect=AssertionError("native refresh")), \
                patch.object(oe.subprocess, "Popen", side_effect=AssertionError("subprocess")):
            oe.diff_snapshots(value, value)
            for family in oe.FAMILIES:
                oe.query_family(value, family)

    def test_c03_closing_file_fences_preserve_compiler_allocation(self):
        # Constructed C03 observation spanning both closing file fences with
        # current canonical and peer compilers; earns no native credit.
        def run_git(repo, *args):
            return subprocess.check_output(
                ["git", "--no-replace-objects", "-C", str(repo), *args],
                stderr=subprocess.PIPE,
            )

        def write_raw(path, raw):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

        def blob_oid(repo, raw):
            return subprocess.run(
                ["git", "--no-replace-objects", "-C", str(repo), "hash-object", "-w", "--stdin"],
                input=raw, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
            ).stdout.decode("ascii").strip()

        def cjson(obj):
            return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

        fixture = json.loads((ROOT / "fixtures/operational-evidence/native-current.json").read_bytes())
        oe_raw = (ROOT / "scripts/operational-evidence.py").read_bytes()
        qpolicy_raw = (ROOT / "scripts/operational_query_policy.py").read_bytes()
        schema_raw = (ROOT / "docs/operational-evidence-schema.json").read_bytes()
        route_raw = (PEERS / "route-transaction.py").read_bytes()
        route_policy_raw = (PEERS / "route_request_policy.py").read_bytes()
        claim_sh_raw = (ROOT / "skills/implementaudit/scripts/claim-run.sh").read_bytes()
        validate_sh_raw = (ROOT / "skills/implementaudit/scripts/validate-run-root.sh").read_bytes()
        canonical_comp = (ROOT / "skills/implementaudit/scripts/compile-work-graph.py").read_bytes()
        peer_comp = (PEERS / "compile-work-graph.py").read_bytes()
        self.assertGreater(len(canonical_comp), 262144)
        self.assertGreater(len(peer_comp), 262144)

        def build_repo(base, name, compiler_bytes):
            repo = (base / name).resolve()
            repo.mkdir(parents=True)
            run_git(repo, "init", "--quiet")
            run_git(repo, "config", "user.name", "Fixture")
            run_git(repo, "config", "user.email", "fixture@example.invalid")
            staged = [
                ("scripts/operational-evidence.py", oe_raw),
                ("scripts/operational_query_policy.py", qpolicy_raw),
                ("docs/operational-evidence-schema.json", schema_raw),
                ("skills/implementaudit/scripts/route-transaction.py", route_raw),
                ("skills/implementaudit/scripts/route_request_policy.py", route_policy_raw),
                ("skills/implementaudit/scripts/claim-run.sh", claim_sh_raw),
                ("skills/implementaudit/scripts/validate-run-root.sh", validate_sh_raw),
                ("skills/implementaudit/scripts/compile-work-graph.py", compiler_bytes),
                ("tracked.txt", b"c03-fence-control\n"),
                (fixture["route_request_input"]["path"], fixture["route_request_input"]["content"].encode("utf-8")),
            ]
            for rel, raw in staged:
                write_raw(repo / rel, raw)
            run_git(repo, "add", *[rel for rel, _ in staged])
            run_git(repo, "commit", "--quiet", "-m", "c03-fence-control")
            with (repo / ".git/info/exclude").open("a", encoding="utf-8") as handle:
                handle.write(".IMPLEMENTAUDIT/\n")
            repo_top = Path(run_git(repo, "rev-parse", "--path-format=absolute", "--show-toplevel").decode().strip()).resolve()
            head = run_git(repo, "rev-parse", "HEAD").decode().strip()
            tree = run_git(repo, "rev-parse", "HEAD^{tree}").decode().strip()
            common = run_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip()
            controller, claim, run_id, generation = (
                fixture["controller_id"], fixture["claim_id"], fixture["run_id"], fixture["generation"]
            )
            run_rel = f".IMPLEMENTAUDIT/runs/{run_id}"
            run_root = repo_top / run_rel
            run_root.mkdir(parents=True)
            for fname in ("STATE.md", "PROTOCOL.md", "ROADMAP.md", "THINKING.md", "sidecars.md", "tools.md", "context.md"):
                write_raw(run_root / fname, f"# {fname}\n".encode())
            write_raw(run_root / ".claimed", ("\n".join([
                "schema=implementaudit.run-claim.v2",
                f"claim_id={claim}",
                "claimed_at_utc=2026-08-20T00:00:00Z",
                "mode=full",
                "templates=STATE.md PROTOCOL.md ROADMAP.md THINKING.md sidecars.md tools.md context.md",
                f"repo_root={repo_top.as_posix()}",
                f"git_common_dir={common}",
                "run_base=.IMPLEMENTAUDIT/runs",
                f"run_root={run_rel}",
                f"run_name={run_id}",
            ]) + "\n").encode())
            write_raw(run_root / ".controller", f"controller_id={controller}\n".encode())
            instr = fixture["active_instruction"]
            state_raw = ("\n".join([
                "# Native current fixture", "", f"Current epoch: {generation}", "",
                "## Current phase", "", "| Field | Value |", "|---|---|",
                f"| Run root | `{run_rel}` |", "| Phase | native-current fixture |",
                "| Status | IN_PHASE |", f"| Andon state | {fixture['andon_state']} |",
                "| Audit object state | open |", f"| Next action | {fixture['next_action']} |", "",
                "## Instruction lifecycle", "",
                "| Instr | Reference | Kind | Authority | Subject | Issued epoch | Status | Status evidence | Supersedes/by | Scope end |",
                "|---|---|---|---|---|---|---|---|---|---|",
                "| {id} | {reference} | {kind} | {authority} | {subject} | {issued_epoch} | {status} | {status_evidence} | {supersedes_by} | {scope_end} |".format(**instr), "",
                "## Reconciliation", "",
                "| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |",
                "|---|---|---|---|---|---|",
                f"| {generation} | manual-resume | 2026-08-20T00:00:00Z | {head} {tree} | yes | constructed |", "",
            ])).encode("utf-8")
            roadmap_raw = b"# Native current roadmap\n\nConstructed fixture.\n"
            graph_raw = cjson(fixture["work_graph"])
            write_raw(run_root / "STATE.md", state_raw)
            write_raw(run_root / "ROADMAP.md", roadmap_raw)
            write_raw(run_root / "WORK_GRAPH.json", graph_raw)
            controller_oid = blob_oid(repo, f"implementaudit.controller-current.v1\t{controller}\t{claim}\t{run_root.as_posix()}\n".encode())
            run_git(repo, "update-ref", f"refs/implementaudit/controllers/{controller}", controller_oid)
            invalidation_oid = blob_oid(repo, f"implementaudit.continuity-invalidation.v1\t{controller}\t{controller_oid}\t{claim}\tmanual-resume\tfixture-boundary\n".encode())
            run_git(repo, "update-ref", f"refs/implementaudit/continuity-invalidations/{controller}", invalidation_oid)
            state_sha = hashlib.sha256(state_raw).hexdigest()
            roadmap_sha = hashlib.sha256(roadmap_raw).hexdigest()
            graph_sha = hashlib.sha256(graph_raw).hexdigest()
            manifest_raw = cjson({"schema": "implementaudit.state-generation-manifest.v1"})
            manifest_oid = blob_oid(repo, manifest_raw)
            manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
            pred_ref = f"refs/implementaudit/continuity-receipts/{controller}/G0001"
            pred_oid = blob_oid(repo, (
                f"implementaudit.continuity-receipt.v2\t{controller}\t{controller_oid}\t{claim}\t"
                f"{head}\t{tree}\t{state_sha}\t{roadmap_sha}\t{invalidation_oid}\tmanual-resume\tG0001\tfixture predecessor\n"
            ).encode())
            run_git(repo, "update-ref", pred_ref, pred_oid)
            pointer_body = {
                "schema_version": "implementaudit.state-generation-pointer.v1",
                "controller_id": controller, "claim_id": claim, "run_id": run_id,
                "generation_id": generation, "predecessor_pointer_oid": None,
                "predecessor_pointer_digest": None, "generation_manifest_oid": manifest_oid,
                "generation_manifest_digest": manifest_sha, "cold_high_water": "00000000000000000001",
                "hot_state_digest": state_sha, "hot_roadmap_digest": roadmap_sha,
                "work_graph_path": "WORK_GRAPH.json", "work_graph_digest": graph_sha,
                "query_contract_version": "implementaudit.history-query.v1",
                "source_epoch": generation, "degraded_state": "NONE",
            }
            pointer = {**pointer_body, "pointer_digest": hashlib.sha256(cjson(pointer_body)).hexdigest()}
            pointer_ref = f"refs/implementaudit/current-generations/{controller}"
            pointer_oid = blob_oid(repo, cjson(pointer))
            run_git(repo, "update-ref", pointer_ref, pointer_oid)
            receipt_ref = f"refs/implementaudit/continuity-receipts/{controller}/{generation}"
            receipt_oid = blob_oid(repo, (
                f"implementaudit.continuity-receipt.v3\t{controller}\t{claim}\t{run_id}\t{generation}\t"
                f"{invalidation_oid}\t{pointer_ref}\t{pointer_oid}\t{pointer['pointer_digest']}\t"
                f"{state_sha}\t{roadmap_sha}\tWORK_GRAPH.json\t{graph_sha}\t{manifest_oid}\t{manifest_sha}\t"
                f"00000000000000000001\t{fixture['next_action']}\t{pred_ref}@{pred_oid}\n"
            ).encode())
            run_git(repo, "update-ref", receipt_ref, receipt_oid)
            marker_oid = blob_oid(repo, (
                f"implementaudit.current-generation-migration.v1\t{controller}\t{claim}\t{run_id}\t{generation}\t"
                f"{pointer_ref}\timplementaudit.state-generation-pointer.v1\t{receipt_ref}\t{receipt_oid}\ttrue"
            ).encode())
            run_git(repo, "update-ref", f"refs/implementaudit/current-generation-migrations/{controller}", marker_oid)
            route_ref = f"refs/implementaudit/route-decisions/{controller}"
            route_oid = blob_oid(repo, cjson({"schema": "constructed-route-sentinel", "controller": controller}) + b"\n")
            run_git(repo, "update-ref", route_ref, route_oid)
            route_summary = {
                "controller_id": controller, "controller_record_oid": controller_oid,
                "ref": route_ref, "record_oid": route_oid, "record_identity": "sha256:" + "a" * 64,
                "decision": "NOT_REQUIRED", "classification": "PURE_BOUNDED_READ_OR_VALIDATION",
                "route_transaction_id": "sha256:" + "b" * 64, "obligation_id": None, "route_state": None,
            }
            return repo_top, run_root, route_summary

        def load_oe(repo, tag):
            mod_spec = importlib.util.spec_from_file_location(tag, repo / "scripts/operational-evidence.py")
            mod = importlib.util.module_from_spec(mod_spec)
            mod_spec.loader.exec_module(mod)
            return mod

        def flip_one_byte(raw):
            last = b"#" if raw[-1:] != b"#" else b" "
            return raw[:-1] + last

        pad_512k = canonical_comp + b"\n# " + b"p" * (524288 - len(canonical_comp) - 4) + b"\n"
        self.assertEqual(len(pad_512k), 524288)
        over_512k = pad_512k + b"x"
        self.assertEqual(len(over_512k), 524289)

        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            # Positive controls across both real fences: current canonical, current peer, and exact 524,288 bytes.
            for idx, (label, comp_bytes) in enumerate((
                ("canonical", canonical_comp),
                ("peer", peer_comp),
                ("exact-524288", pad_512k),
            )):
                with self.subTest(positive=label):
                    repo, run_root, route_summary = build_repo(base, f"pos-{idx}-{label}", comp_bytes)
                    mod = load_oe(repo, f"oe_c03_pos_{idx}")

                    @contextlib.contextmanager
                    def stub_obs(*args, **kwargs):
                        yield route_summary, None

                    with patch.object(mod, "_native_current_observation_v1", side_effect=stub_obs):
                        result = mod.collect_native_current()
                    self.assertEqual(result["hot"]["work_graph_compiler_sha256"], hashlib.sha256(comp_bytes).hexdigest())

            # Opening overflow at 524,289 bytes must fail closed.
            with self.subTest(negative="opening-524289"):
                repo, _, route_summary = build_repo(base, "neg-open-524289", over_512k)
                mod = load_oe(repo, "oe_c03_open_over")

                @contextlib.contextmanager
                def stub_obs(*args, **kwargs):
                    yield route_summary, None

                with patch.object(mod, "_native_current_observation_v1", side_effect=stub_obs), \
                        self.assertRaises(mod.OperationalEvidenceError) as err:
                    mod.collect_native_current()
                self.assertEqual(err.exception.code, "OE_NATIVE_CURRENT_FILE")

            # Drift and bound enforcement independently at BOTH closing fences for both compilers and generic hot files.
            for idx, (label, comp_bytes) in enumerate((("canonical", canonical_comp), ("peer", peer_comp))):
                repo, run_root, route_summary = build_repo(base, f"fences-{idx}-{label}", comp_bytes)
                mod = load_oe(repo, f"oe_c03_fences_{idx}")
                comp_path = repo / "skills/implementaudit/scripts/compile-work-graph.py"
                route_path = repo / "skills/implementaudit/scripts/route-transaction.py"
                state_path = run_root / "STATE.md"
                orig_state = state_path.read_bytes()
                real_refs_match = mod._native_refs_match_v1

                @contextlib.contextmanager
                def stub_obs(*args, **kwargs):
                    yield route_summary, None

                for target_path, mutated, expected_code, expected_path, sublabel in (
                    (comp_path, flip_one_byte(comp_bytes), "OE_NATIVE_CURRENT_CHANGED", "$native.hot", "same-size-drift"),
                    (comp_path, over_512k, "OE_NATIVE_CURRENT_FILE", "$native.final_file_fence", "compiler-524289"),
                    (route_path, over_512k, "OE_NATIVE_CURRENT_FILE", "$native.final_file_fence", "route-524289"),
                    (state_path, b"x" * 262145, "OE_NATIVE_CURRENT_FILE", "$native.final_file_fence", "generic-262145"),
                ):
                    with self.subTest(fence="final", subject=label, case=sublabel):
                        comp_path.write_bytes(comp_bytes)
                        route_path.write_bytes(route_raw)
                        state_path.write_bytes(orig_state)
                        calls = [0]

                        def refs_then_mutate(*a, **kw):
                            calls[0] += 1
                            ok = real_refs_match(*a, **kw)
                            if calls[0] == 1:
                                target_path.write_bytes(mutated)
                            return ok

                        yielded = False
                        with patch.object(mod, "_native_current_observation_v1", side_effect=stub_obs), \
                                patch.object(mod, "_native_refs_match_v1", side_effect=refs_then_mutate), \
                                self.assertRaises(mod.OperationalEvidenceError) as err:
                            with mod._observe_native_current_v1():
                                yielded = True
                        self.assertFalse(yielded)
                        self.assertEqual(err.exception.code, expected_code)
                        self.assertEqual(err.exception.path, expected_path)

                for target_path, mutated, expected_code, expected_path, sublabel in (
                    (comp_path, flip_one_byte(comp_bytes), "OE_NATIVE_CURRENT_CHANGED", "$native.hot", "same-size-drift"),
                    (comp_path, over_512k, "OE_NATIVE_CURRENT_FILE", "$native.closed_file_fence", "compiler-524289"),
                    (route_path, over_512k, "OE_NATIVE_CURRENT_FILE", "$native.closed_file_fence", "route-524289"),
                    (state_path, b"x" * 262145, "OE_NATIVE_CURRENT_FILE", "$native.closed_file_fence", "generic-262145"),
                ):
                    with self.subTest(fence="closed", subject=label, case=sublabel):
                        comp_path.write_bytes(comp_bytes)
                        route_path.write_bytes(route_raw)
                        state_path.write_bytes(orig_state)
                        yielded = False
                        with patch.object(mod, "_native_current_observation_v1", side_effect=stub_obs), \
                                self.assertRaises(mod.OperationalEvidenceError) as err:
                            with mod._observe_native_current_v1():
                                yielded = True
                                target_path.write_bytes(mutated)
                        self.assertTrue(yielded)
                        self.assertEqual(err.exception.code, expected_code)
                        self.assertEqual(err.exception.path, expected_path)

            # Direct helper boundary proof for non-256 KiB members (.claimed 16 KiB, .controller 1 KiB).
            for name, limit in (("claimed", 16 * 1024), ("controller", 1024)):
                with self.subTest(helper_bound=name, limit=limit):
                    probe = base / f"fence-{name}"
                    exact = b"a" * limit
                    probe.write_bytes(exact)
                    oe._native_check_file_fence_v1({probe: (exact, limit)}, "$native.closed_file_fence", "changed")
                    probe.write_bytes(exact + b"b")
                    with self.assertRaises(oe.OperationalEvidenceError) as err:
                        oe._native_check_file_fence_v1({probe: (exact, limit)}, "$native.closed_file_fence", "changed")
                    self.assertEqual(err.exception.code, "OE_NATIVE_CURRENT_FILE")
                    self.assertEqual(err.exception.path, "$native.closed_file_fence")

    def test_legacy_native_facts_preserve_mandatory_mapping_omission(self):
        collections = copy.deepcopy(SEED["collections"])
        native = collections["native_current"]["value"]
        material = oe._build_snapshot_material_v1(native, collections,
            (ROOT / "docs/operational-evidence-schema.json").read_bytes(),
            (ROOT / "scripts/operational-evidence.py").read_bytes())
        payload = json.loads(material["payload_raw"])
        status = oe.evaluate_currentness(payload)
        rows = [row for row in status["missing_or_omitted_state"]
                if row.get("code") == "NATIVE_ROUTE_NODE_MAPPING_UNAVAILABLE"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["state"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
