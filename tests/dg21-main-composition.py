"""Reconcile both qualified lineages against the composed working source."""
from pathlib import Path
import hashlib, runpy, subprocess, types
ROOT=Path(__file__).resolve().parents[1]
MAIN='4023939bb23e7e1712f431b64750bd8149bb6d51'
DG='c76652192d5bd0d4d19232ff2391b86b0f6d7be1'
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse',DG+'^{tree}']).decode().strip()=='9e33d50b575500b2c35f8a6d927bcab95df17477'
CORE='skills/implementaudit/scripts/'
C=CORE+'compile-work-graph.py'
def blob(rev,path):return subprocess.check_output(['git','--no-replace-objects','-C',str(ROOT),'show',rev+':'+path])
def load(path,rev=None):
    module=types.ModuleType('dg21_check')
    module.__file__=str(ROOT/path)
    raw=blob(rev,path) if rev else (ROOT/path).read_bytes()
    exec(compile(raw,module.__file__,'exec'),module.__dict__)
    return module
def main():
    tr='scripts/work-graph-continuity-transport.py'; oe='scripts/operational-evidence.py'
    lt='scripts/load-work-graph-c5-executor.py'
    transport=load(tr);owner=load(oe);loader=load(lt)
    expected={}
    for rev in (MAIN,DG):
        old=load(tr,rev)
        for name,profile in old.SOURCE_PROFILES_V1.items():
            assert name not in expected or expected[name]==profile
            expected[name]=profile
        old_loader=load(lt,rev)
        for key,value in vars(old_loader).items():
            if key.startswith('R5_') and key.endswith('_SOURCE_REVISION'):
                assert getattr(loader,key)==value,key
                try: expected_selection=old_loader._selection(old_loader.R5_HOSTED_PROFILE,value)
                except ValueError as previous:
                    try:loader._selection(loader.R5_HOSTED_PROFILE,value)
                    except ValueError as current:assert str(current)==str(previous)
                    else:raise AssertionError(key)
                else:assert loader._selection(loader.R5_HOSTED_PROFILE,value)==expected_selection,key
        for path in (C,'source-peers/route-graph/'+C):
            old_comp=load(path,rev);new_comp=load(path)
            for field in ('_NATIVE_STATIC_OWNER_PROFILES_V1','_NATIVE_ROUTE_PRODUCER_PROFILES_V1'):
                assert getattr(old_comp,field).items()<=getattr(new_comp,field).items(),(rev,path,field)
    selected = dict(transport.SOURCE_PROFILES_V1)
    successor = selected.pop('dg18-strict-reader-v1')
    record_structure = selected.pop('dg18-record-structure-v10')
    assert record_structure == load(tr, "d3b5e689b868dae41ff417910a00e4d6dd182de1").SOURCE_PROFILES_V1['dg18-record-structure-v10']
    assert record_structure in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_structure,)) == 1305225
    record_receiving = selected.pop('dg18-record-receiving-v1')
    assert record_receiving == load(tr, "060eeb1fce4ff8f4719c729120f6f911be2eff93").SOURCE_PROFILES_V1['dg18-record-receiving-v1']
    assert record_receiving in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_receiving,)) == 1246424
    record_grammar = selected.pop('dg18-record-grammar-v1')
    assert record_grammar == load(tr, "614be0eb73ca1f8e2b6ec23694fc163fef6aa451").SOURCE_PROFILES_V1['dg18-record-grammar-v1']
    assert record_grammar in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_grammar,)) == 1245066
    record_narrow = selected.pop('dg18-record-narrow-v1')
    assert record_narrow == load(tr, "be1b6e59b2b9bde7a74c5ffc8f2d8e88337d0128").SOURCE_PROFILES_V1['dg18-record-narrow-v1']
    assert record_narrow in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_narrow,)) == 1240372
    record_input = selected.pop('dg18-record-input-v1')
    assert record_input == load(tr, "30692f64fff3f9c9cc935e51401c4af17d50378a").SOURCE_PROFILES_V1['dg18-record-input-v1']
    assert record_input in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_input,)) == 1236003
    record_domain = selected.pop('dg18-record-domain-v1')
    assert record_domain == load(tr, "4201a69f075725b750c7062cb0524b31ccda5991").SOURCE_PROFILES_V1['dg18-record-domain-v1']
    assert record_domain in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_domain,)) == 1235500
    chain_scope = selected.pop('dg18-chain-scope-v1')
    assert chain_scope == load(tr, "a822c944e6ed99d80ffebb9afb3fc085ad70efff").SOURCE_PROFILES_V1['dg18-chain-scope-v1']
    assert chain_scope in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((chain_scope,)) == 1235132
    lesson_proof = selected.pop('dg18-lesson-proof-v1')
    assert lesson_proof == load(tr, "8a903a8b083da23c73e06e3aa0a4404685ecda4c").SOURCE_PROFILES_V1['dg18-lesson-proof-v1']
    assert lesson_proof in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((lesson_proof,)) == 1234386
    record_owner = selected.pop('dg18-record-owner-v1')
    assert record_owner == load(tr, "fde341c67374b379e016ce024e24a0346461eaba").SOURCE_PROFILES_V1['dg18-record-owner-v1']
    assert record_owner in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_owner,)) == 1233445
    record_binding = selected.pop('dg18-record-binding-v1')
    assert record_binding == load(tr, "c9b60ebd8454ba5e1f55524486262b5624251f2f").SOURCE_PROFILES_V1['dg18-record-binding-v1']
    assert record_binding in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_binding,)) == 1232479
    live_line = selected.pop('dg18-live-line-v1')
    assert live_line == load(tr, "65cb432b33af455206e2fb68ed897c8204ff571c").SOURCE_PROFILES_V1['dg18-live-line-v1']
    assert live_line in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((live_line,)) == 1230557
    andon_layout = selected.pop('dg18-andon-layout-v1')
    assert andon_layout == load(tr, "fc46cafc77d38c4acd87a28bc06dc97149aad437").SOURCE_PROFILES_V1['dg18-andon-layout-v1']
    assert andon_layout in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((andon_layout,)) == 1229833
    phase_record = selected.pop('dg18-phase-record-v1')
    assert phase_record == load(tr, "5a760db68b3eb3e16b438b0f2f0c75a5789a5867").SOURCE_PROFILES_V1['dg18-phase-record-v1']
    assert phase_record in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_record,)) == 1228336
    selector_scope = selected.pop('dg18-selector-scope-v1')
    assert selector_scope == load(tr, "0596476f88f40287741589510939ec8609908dcb").SOURCE_PROFILES_V1['dg18-selector-scope-v1']
    assert selector_scope in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((selector_scope,)) == 1227271
    live_phase = selected.pop('dg18-live-phase-v1')
    assert live_phase == load(tr, "113847b59b3f5e7e19d4f66ddb8e445b9236fee1").SOURCE_PROFILES_V1['dg18-live-phase-v1']
    assert live_phase in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((live_phase,)) == 1224576
    physical_member = selected.pop('dg18-physical-member-v1')
    assert physical_member == load(tr, "d17dff308c177b926a0614587caf797b149ce642").SOURCE_PROFILES_V1['dg18-physical-member-v1']
    assert physical_member in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((physical_member,)) == 1222512
    retained_identity = selected.pop('dg18-retained-identity-v1')
    assert retained_identity == load(tr, "bb6c7d484c4cbd8fe4478d39c571ca05e3071c5a").SOURCE_PROFILES_V1['dg18-retained-identity-v1']
    assert retained_identity in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((retained_identity,)) == 1220177
    bank_discovery = selected.pop('dg18-bank-discovery-v1')
    assert bank_discovery == load(tr, "b417c92a0d7dcc74767083fc65ec77a976a15975").SOURCE_PROFILES_V1['dg18-bank-discovery-v1']
    assert bank_discovery in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((bank_discovery,)) == 1217924
    phase_custody = selected.pop('dg18-phase-custody-v1')
    assert phase_custody == load(tr, "9580d3bf91137cd6edc111a1e14ddc2a387811f7").SOURCE_PROFILES_V1['dg18-phase-custody-v1']
    assert phase_custody in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_custody,)) == 1216919
    battery_corrective = selected.pop('dg18-battery-corrective-v1')
    assert battery_corrective == load(tr, "a33d080cbf5f3e204de44627f0c3fbb29f615cf3").SOURCE_PROFILES_V1['dg18-battery-corrective-v1']
    assert battery_corrective in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((battery_corrective,)) == 1216620
    scalar_producer = selected.pop('dg18-scalar-producer-v1')
    assert scalar_producer == load(tr, "2999bf9ff0b51eee49074962e94c9c17daf9aee1").SOURCE_PROFILES_V1['dg18-scalar-producer-v1']
    assert scalar_producer in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((scalar_producer,)) == 1216350
    apostrophe_alias = selected.pop('dg18-apostrophe-alias-v1')
    assert apostrophe_alias == load(tr, "3f52149b9601380ef639750016bf11831ffc3a23").SOURCE_PROFILES_V1['dg18-apostrophe-alias-v1']
    assert apostrophe_alias in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((apostrophe_alias,)) == 1216209
    alias_boundary = selected.pop('dg18-alias-boundary-v1')
    assert alias_boundary == load(tr, "7d08e648e86e2bf86644446fab0fd2bb48c7a989").SOURCE_PROFILES_V1['dg18-alias-boundary-v1']
    assert alias_boundary in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((alias_boundary,)) == 1213607
    quote_wrapper = selected.pop('dg18-quote-wrapper-v1')
    assert quote_wrapper == load(tr, "fd14654980df0caeda3e416f5e9c6dfb8c8f07bf").SOURCE_PROFILES_V1['dg18-quote-wrapper-v1']
    assert quote_wrapper in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((quote_wrapper,)) == 1212956
    stage_reading = selected.pop('dg18-stage-reading-v1')
    assert stage_reading == load(tr, "9400bdfe91bdae8e35f024d1f235571234598cf1").SOURCE_PROFILES_V1['dg18-stage-reading-v1']
    assert stage_reading in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((stage_reading,)) == 1206906
    positive_domain = selected.pop('dg18-positive-domain-v1')
    assert positive_domain == load(tr, "d518b977abcb29e4ef07824eb29aa65cbef33e10").SOURCE_PROFILES_V1['dg18-positive-domain-v1']
    assert positive_domain in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((positive_domain,)) == 1201230
    field_ownership = selected.pop('dg18-field-ownership-v1')
    assert field_ownership == load(tr, "062dc0d85ffe0c497f5ce5b80a9b50df950d2090").SOURCE_PROFILES_V1['dg18-field-ownership-v1']
    assert field_ownership in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((field_ownership,)) == 1196343
    writer_effects = selected.pop('dg18-writer-effects-v1')
    assert writer_effects == load(tr, "5fbd393e4663ac841ca145b1b12c147a95a6b18d").SOURCE_PROFILES_V1['dg18-writer-effects-v1']
    assert writer_effects in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((writer_effects,)) == 1192061
    invocation_roles = selected.pop('dg18-invocation-roles-v1')
    assert invocation_roles == load(tr, "695ea3309e8e06a82d07c280a2da3c59fe1b1e43").SOURCE_PROFILES_V1['dg18-invocation-roles-v1']
    assert invocation_roles in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((invocation_roles,)) == 1189203
    expansion_extent = selected.pop('dg18-expansion-extent-v1')
    assert expansion_extent == load(tr, "5f6aa2e75c29733c89b16cc5a7aa3b552016e3c4").SOURCE_PROFILES_V1['dg18-expansion-extent-v1']
    assert expansion_extent in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((expansion_extent,)) == 1183958
    comment_boundary = selected.pop('dg18-comment-boundary-v1')
    assert comment_boundary == load(tr, "7161f266307b6e8e1de594e8ada46216b7a86b82").SOURCE_PROFILES_V1['dg18-comment-boundary-v1']
    assert comment_boundary in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((comment_boundary,)) == 1183595
    declaration_syntax = selected.pop('dg18-declaration-syntax-v1')
    assert declaration_syntax == load(tr, "7833f924356b9dddefa28de6c4a70cd6edbf3000").SOURCE_PROFILES_V1['dg18-declaration-syntax-v1']
    assert declaration_syntax in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((declaration_syntax,)) == 1183541
    stream_identity = selected.pop('dg18-stream-identity-v1')
    assert stream_identity == load(tr, "52ad8719025ddb03ccc461f97a8c350f9ed941ae").SOURCE_PROFILES_V1['dg18-stream-identity-v1']
    assert stream_identity in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((stream_identity,)) == 1177303
    capture_bank = selected.pop('dg18-capture-bank-v1')
    assert capture_bank == load(tr, "12168958252264dc9ca907521d0feb27fb13a669").SOURCE_PROFILES_V1['dg18-capture-bank-v1']
    assert capture_bank in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((capture_bank,)) == 1176540
    fence_boundary = selected.pop('dg18-fence-boundary-v1')
    assert fence_boundary == load(tr, "a737b5042e3345751c8ff046038407dfccc4a996").SOURCE_PROFILES_V1['dg18-fence-boundary-v1']
    assert fence_boundary in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((fence_boundary,)) == 1176225
    handoff_exclusive = selected.pop('dg18-handoff-exclusive-v1')
    assert handoff_exclusive == load(tr, "4dafd1fddab129522e32291844d658201cac4540").SOURCE_PROFILES_V1['dg18-handoff-exclusive-v1']
    assert handoff_exclusive in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((handoff_exclusive,)) == 1163504
    phase_observation = selected.pop('dg18-phase-observation-v1')
    assert phase_observation == load(tr, "0277aa0579ed3e2b365e01c5efb97e0ebdf572e3").SOURCE_PROFILES_V1['dg18-phase-observation-v1']
    assert phase_observation in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_observation,)) == 1163335
    discovery = selected.pop('dg18-discovery-v1')
    assert discovery == load(tr, "269998f7867afc7594469b2c92732a55dff840e8").SOURCE_PROFILES_V1['dg18-discovery-v1']
    assert discovery in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((discovery,)) == 1163254
    epoch_scope = selected.pop('dg18-epoch-scope-v1')
    assert epoch_scope == load(tr, "b9fa68861c0740a9b70743d4e24c6ef51b9f462d").SOURCE_PROFILES_V1['dg18-epoch-scope-v1']
    assert epoch_scope in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((epoch_scope,)) == 1161971
    record_selection = selected.pop('dg18-record-selection-v1')
    assert record_selection == load(tr, "85e119a360f5bce9af672370de90cb477e64b2ea").SOURCE_PROFILES_V1['dg18-record-selection-v1']
    assert record_selection in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((record_selection,)) == 1161768
    phase_membership = selected.pop('dg18-phase-membership-v1')
    assert phase_membership == load(tr, "39202cb6464775ba75e55e7001f357e2c6abac9e").SOURCE_PROFILES_V1['dg18-phase-membership-v1']
    assert phase_membership in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_membership,)) == 1155995
    phase_selection = selected.pop('dg18-phase-selection-v1')
    assert phase_selection == load(tr, "64fec00f4143bec31af95ce1126a12f984d3f00b").SOURCE_PROFILES_V1['dg18-phase-selection-v1']
    assert phase_selection in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_selection,)) == 1156383
    phase_scope = selected.pop('dg18-phase-scope-v1')
    assert phase_scope == load(tr, "cb11b6df30c978aa96521e0463edee7d005c9e0b").SOURCE_PROFILES_V1['dg18-phase-scope-v1']
    assert phase_scope in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_scope,)) == 1156291
    phase_receiving = selected.pop('dg18-phase-receiving-v1')
    assert phase_receiving == load(tr, "478c177830ac51552fba802883a71d5acc71a4b9").SOURCE_PROFILES_V1['dg18-phase-receiving-v1']
    assert phase_receiving in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_receiving,)) == 1156163
    phase_boundary = selected.pop('dg18-phase-boundary-v1')
    assert phase_boundary == load(tr, "eebaeab6bc4160c622b5e0b2e31acdadf7261e2a").SOURCE_PROFILES_V1['dg18-phase-boundary-v1']
    assert phase_boundary in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_boundary,)) == 1155908
    phase_declaration = selected.pop('dg18-phase-declaration-v1')
    assert phase_declaration == load(tr, "203d09655f52f6250b672481cea93f115ae1f5da").SOURCE_PROFILES_V1['dg18-phase-declaration-v1']
    assert phase_declaration in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_declaration,)) == 1153870
    phase_physical = selected.pop('dg18-phase-physical-v1')
    assert phase_physical == load(tr, "e34bd2d730f59781731bb0299dd159cb9c0f813a").SOURCE_PROFILES_V1['dg18-phase-physical-v1']
    assert phase_physical in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_physical,)) == 1153935
    phase_live = selected.pop('dg18-phase-live-v1')
    assert phase_live == load(tr, "20cffbc208ff835efc2f6b4ce628ce367dd05cb1").SOURCE_PROFILES_V1['dg18-phase-live-v1']
    assert phase_live in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_live,)) == 1153033
    phase_interval = selected.pop('dg18-phase-interval-v1')
    assert phase_interval == load(tr, "b529b30d779a948555442b32b2d647c48a69bba1").SOURCE_PROFILES_V1['dg18-phase-interval-v1']
    assert phase_interval in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_interval,)) == 1154563
    phase_outcome = selected.pop('dg18-phase-outcome-v1')
    assert phase_outcome == load(tr, "450c0d7fa333056b966fda6303e03dfc5c209dfd").SOURCE_PROFILES_V1['dg18-phase-outcome-v1']
    assert phase_outcome in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_outcome,)) == 1155444
    phase_admission = selected.pop('dg18-phase-admission-v1')
    assert phase_admission == load(tr, "32ea55fb7e061a27635f1f19e7851c4545922d94").SOURCE_PROFILES_V1['dg18-phase-admission-v1']
    assert phase_admission in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_admission,)) == 1158324
    phase_status = selected.pop('dg18-phase-status-v1')
    assert phase_status == load(tr, "2494cda3cc642da3453aea71630b537b26ff2a1b").SOURCE_PROFILES_V1['dg18-phase-status-v1']
    assert phase_status in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_status,)) == 1158353
    phase_fields = selected.pop('dg18-phase-fields-v1')
    assert phase_fields == load(tr, "836859f57974756e2f0389203ba8dfeb1993eb22").SOURCE_PROFILES_V1['dg18-phase-fields-v1']
    assert phase_fields in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_fields,)) == 1158839
    phase_evidence = selected.pop('dg18-phase-evidence-v1')
    assert phase_evidence == load(tr, "09d9a8de20a03dfb31bba9eaad9208008c5ecb51").SOURCE_PROFILES_V1['dg18-phase-evidence-v1']
    assert phase_evidence in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((phase_evidence,)) == 1158261
    reuse = selected.pop('dg18-join-reuse-v1')
    assert reuse == load(tr, "192983efb0a22a07648d1b427a7f6f1bc37c2818").SOURCE_PROFILES_V1['dg18-join-reuse-v1']
    assert reuse in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((reuse,)) == 1158624
    recovery = selected.pop('dg18-recovery-fence-v1')
    assert recovery == load(tr, "2d564c2703d046fb400efc19784f3cd10414719f").SOURCE_PROFILES_V1['dg18-recovery-fence-v1']
    assert recovery in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((recovery,)) == 1158765
    heap = selected.pop('dg18-owner-heap-v1')
    assert heap == load(tr, "e4b18d00fd0d95390508a4f6036596ded6bc5040").SOURCE_PROFILES_V1['dg18-owner-heap-v1']
    assert heap in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((heap,)) == 1158542
    closing = selected.pop('dg18-retention-close-v1')
    assert closing == load(tr, "70be4b6ed8c878eda0bf92cb1913d722476fc0b7").SOURCE_PROFILES_V1['dg18-retention-close-v1']
    assert closing in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((closing,)) == 1158273
    review = selected.pop('dg18-review-binding-v1')
    assert review == load(tr, "a73d7d896f1827ee682413f94a25dfb9bed48f96").SOURCE_PROFILES_V1['dg18-review-binding-v1']
    assert review in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((review,)) == 1158133
    counter = selected.pop('dg18-counter-v1')
    assert counter == load(tr, "e9fe4a916b65cf777771c676158a15436fd70137").SOURCE_PROFILES_V1['dg18-counter-v1']
    assert counter in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((counter,)) == 1157959
    bracket = selected.pop('dg18-bracket-v1')
    assert bracket == load(tr, "6d7acdf66f1d04f02350eb7ffab1b8fb512eda32").SOURCE_PROFILES_V1['dg18-bracket-v1']
    assert bracket in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((bracket,)) == 1154901
    discharge = selected.pop('dg18-discharge-v1')
    assert discharge == load(tr, "4134a6bcb2cfd50e628cf2d61c079382d8aa5037").SOURCE_PROFILES_V1['dg18-discharge-v1']
    assert discharge in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((discharge,)) == 1153751
    previous = selected.pop('dg18-window-v2-projection-v1')
    assert previous == load(tr, "7fcd279cf87e888d7fb509db05697452882876b9").SOURCE_PROFILES_V1['dg18-window-v2-projection-v1']
    assert previous in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1 and transport.source_budget_v1((previous,)) == 1153585
    assert selected==expected
    assert successor in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1
    assert len(successor)==9 and transport.source_budget_v1((successor,))==sum(row[1] for row in successor)==1270559
    for name, size, digest, mode in successor:
        data=(ROOT/CORE/name).read_bytes()
        assert len(data)==size and hashlib.sha256(data).hexdigest()==digest
    for rev,version in ((MAIN,loader.R5_COMMISSION03_EVENT_WAIT_SOURCE_REVISION),
                        ('cfd7a65',loader.R5_COMMISSION03_POSIX_POPULATION_SOURCE_REVISION),
                        (DG,loader.R5_DG18_LIFECYCLE_SOURCE_REVISION)):
        retained=loader._Engine(loader.R5_HOSTED_PROFILE,source_revision=version).load()
        assert retained.Q.LOADED_COMPILER==blob(rev,C)
        retained.CHECK()
        try:loader._selection('foreign',version)
        except ValueError:pass
        else:raise AssertionError('foreign profile admitted')
    for rev in (MAIN,'cfd7a65'):
        claim,validate=(blob(rev,CORE+n) for n in ('claim-run.sh','validate-run-root.sh'))
        profiles=transport.source_profiles_for_helpers_v1(claim,validate)
        assert len(profiles)==1 and profiles[0] in owner._NATIVE_CONTINUITY_SOURCE_PROFILES_V1
        assert transport._windows_core_profile_v1(profiles[0])
        assert not transport.source_profiles_for_helpers_v1(claim+b' ',validate)
    current=load('scripts/qualify-work-graph-c5-setup.py').hosted_current_owner(ROOT)
    assert current.Q.LOADED_COMPILER==(ROOT/C).read_bytes()
    current.CHECK()
    assert current.SPEC['selection_origins']==dict(loader.R5_DG18_BUDGET11_ORIGINS)
    budget8=loader._Engine(loader.R5_HOSTED_PROFILE,source_revision=loader.R5_DG18_RECEIVING95_SOURCE_REVISION).load()
    assert budget8.SPEC['selection_origins']==dict(loader.R5_DG18_BUDGET8_ORIGINS)
    builder='scripts/package-contract.py'
    previous_programs=budget8.B.SPEC['programs']
    assert previous_programs[builder]=='b21ca35ff020d2b458a49fa529744116d8aa7251705cad52417571bf7723e684'
    assert current.B.SPEC['programs']=={**previous_programs,builder:hashlib.sha256((ROOT/builder).read_bytes()).hexdigest()}
    assert current.B.SPEC['programs']!=previous_programs
    assert set(current.SOURCES)=={loader.LOADER,*loader.R5_DG18_STRUCTURE96_PINS}
    assert hashlib.sha256(current.Q.LOADED_COMPILER).hexdigest()==loader.R5_DG18_STRUCTURE96_PINS[loader.COMPILER]
    print('Both parent profile populations, actual V44/V45/V54/V96 receiving and mixed-source refusal passed')
if __name__=='__main__':main()
