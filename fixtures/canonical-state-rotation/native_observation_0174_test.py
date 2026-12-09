#!/usr/bin/env python3
"""Constructed 0.174 observation controls, never a native Codex qualification.

The composed controls run one Python JSON-lines transport over real pipes and
the actual source factory, bounded producer, loop, transfer and health owner.
The Windows process-identity call, selected acquisition and canonical pre-OPEN
read are explicit fixture seams. No Codex/model process, governor, accepting
publication, Windows API, authentic canary or rollout scanner is exercised.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT
RECEIPT = None
REL = 'source-peers/native-runtime/prospective-or/'
HELPER = 'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'
OWNER = LOOP = NATIVE = LEGACY = START = HEALTH = None
THREAD, TURN = 'constructed-0174-thread', 'constructed-0174-turn'
IMAGE = {'bytes':377832240, 'sha256':'943ad74573ce3d54e8d052600ce1a43e2aeeba8b9622743915ec4505c94409c4'}
DESCRIPTORS = []
EVIDENCE = []

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def pin(path):
    raw = path.read_bytes()
    return {'path':str(path.resolve()), 'bytes':len(raw), 'sha256':sha(raw)}

def notification(method, **params):
    return {'method':method, 'params':params}

def turn(status='inProgress', items=None):
    return {'id':TURN, 'rootTurnId':TURN, 'status':status, 'items':items or [],
            'itemsView':'summary' if items else 'notLoaded', 'startedAt':1,
            'completedAt':2 if status == 'completed' else None,
            'durationMs':1000 if status == 'completed' else None, 'error':None}

def event(method, **params):
    return notification(method, threadId=THREAD, turnId=TURN, **params)

def item_event(kind, *, complete=False, identity='item-1', **body):
    clock = 'completedAtMs' if complete else 'startedAtMs'
    params = {'item':dict(type=kind, id=identity, **body), clock:2000 if complete else 1000}
    if complete:
        params['contentTokenCount'] = None
    return event('item/completed' if complete else 'item/started', **params)

def exact():
    return event('rawResponse/completed', responseId='resp_constructed0174', usage={
        'inputTokens':26683, 'outputTokens':5, 'totalTokens':26688,
        'cachedInputTokens':0, 'cacheWriteInputTokens':0, 'reasoningOutputTokens':0}, usageMetadata=None)

def reported_window():
    usage = exact()['params']['usage']
    return event('thread/tokenUsage/updated', tokenUsage={
        'last':dict(usage), 'total':dict(usage), 'modelContextWindow':475000})

def terminal():
    return notification('turn/completed', threadId=THREAD,
                        turn=turn('completed', [{'id':'agent-1','type':'agentMessage','text':'fixture output',
                                                 'phase':'final_answer','completedAtMs':2000}]))

def frames():
    result = [
        item_event('contextCompaction', identity='compact-1'),
        event('rawResponseItem/completed', item={'type':'context_compaction','id':None,
            'encrypted_content':None,'internal_chat_message_metadata_passthrough':{'turn_id':TURN}}),
        item_event('contextCompaction', complete=True, identity='compact-1'),
        item_event('reasoning', identity='reason-1', summary=[], content=[]),
        event('item/reasoning/summaryPartAdded', itemId='reason-1', summaryIndex=0),
        event('item/reasoning/summaryTextDelta', itemId='reason-1', summaryIndex=0, delta='fixture'),
        event('item/reasoning/textDelta', itemId='reason-1', contentIndex=0, delta='fixture'),
        event('rawResponseItem/completed', item={'type':'reasoning','id':None,
            'summary':[{'type':'summary_text','text':'fixture'}], 'content':None,
            'encrypted_content':'opaque fixture','internal_chat_message_metadata_passthrough':{'turn_id':TURN}}),
        item_event('reasoning', complete=True, identity='reason-1', summary=['fixture'], content=[]),
        item_event('agentMessage', identity='agent-1', text='', phase='partial_answer',
                   moderation=None, memoryCitation=None, delivery=None, questions=None),
        event('item/agentMessage/delta', itemId='agent-1', delta='fixture output'),
        item_event('agentMessage', complete=True, identity='agent-1', text='fixture output', phase='final_answer'),
        event('rawResponseItem/completed', item={'type':'message','role':'assistant','content':[
            {'type':'output_text','text':'fixture output'}], 'status':'completed', 'id':None,
            'encrypted_content':None,'phase':'final_answer','internal_chat_message_metadata_passthrough':{'turn_id':TURN}}),
        exact(), reported_window(), terminal(),
    ]
    result[11]['params']['contentTokenCount'] = 5
    return result

def binding():
    return {'issuer':'EXPLICIT-CONSTRUCTED-OWNER-NO-NATIVE-AUTHORITY', 'grant_sha256':'5'*64,
        'producer_sha256':'6'*64, 'semantic_contract_sha256':'7'*64, 'activation_sha256':'9'*64,
        'channel':'app-server', 'host':{'name':'codex','version':'0.174.0','binary_sha256':IMAGE['sha256'],
            'effective_config_sha256':'8'*64, 'model':'CONSTRUCTED-NO-MODEL-DISPATCH'},
        'budget_policy':{'id':'R2-NATIVE-REMAINING-WINDOW','maximum_age_ms':30000},
        'tokenizer':{'name':'CONSTRUCTED-NO-TOKENIZER-CALL','implementation':'fixture','version':'1','encoding_sha256':'a'*64},
        'subject':{'controller':'fixture-0174','claim_id':'1'*32,'run_root_identity':'.IMPLEMENTAUDIT/runs/fixture-Ab12Cd',
            'receipt_token':'refs/implementaudit/continuity-receipts/fixture-0174/G0001@'+'2'*40,
            'state_sha256':'3'*64,'roadmap_sha256':'4'*64},
        'source_bytes':1000,'source_tokens':200,'thread_id':THREAD,'turn_id':TURN}

def compat_record(release='0.174.0', image=IMAGE):
    """Constructed compatibility data (as native_compatibility_test): synthetic review, no authority."""
    def digest(value):
        return sha(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii'))
    ref={'locator':'constructed-fixture:no-native-observation','sha256':'b'*64}
    record={'schema':'implementaudit.codex-owned-stdio-compatibility.v1',
        'artifact':{'release':release,'platform':'windows-x86_64','bytes':image['bytes'],'sha256':image['sha256']},
        'origin':{'repository':'openai/codex','tag':'rust-v'+release,'asset':'codex-x86_64-pc-windows-msvc.exe',
                  'asset_sha256':image['sha256'],'evidence':[dict(ref)]},
        'interface':{'surface':'DG18-OWNED-STDIO-SURFACE-V1','experimental':True,'projection_sha256':'c'*64,
                     'fingerprint_sha256':'d'*64,'evidence':[dict(ref)]},
        'observation':{'grammar_id':'codex-app-server-0.174.0-windows-owned-stdio-v1',
                       'config_contract':'DG18-OWNED-STDIO-CONFIG-V1','source_contract':'DG18-OWNED-STDIO-SOURCE-V1'},
        'properties':{name:{'status':'ESTABLISHED','basis':'CARRYOVER','evidence':[dict(ref)],
                            'premises':['CONSTRUCTED premise only'],'limits':['No actual native evidence']}
                      for name in ('protocol','configuration','startup','source_identity','turn_usage','quiescence',
                                   'native_boundaries','tool_lifecycle')},
        'receiving':{'author':'fixture-author','receiver':'fixture-receiver','disposition':'SUPPORTED',
                     'purposes':['startup','health','maintenance'],'decision':dict(ref),'record_body_sha256':'',
                     'limits':['Constructed identities only']},
        'authority_ceiling':'NONE'}
    record['receiving']['record_body_sha256']=digest({k:v for k,v in record.items() if k!='receiving'})
    return record

def legacy_selection(version='0.174.0', image=None):
    return {'schema':'implementaudit.codex-owned-stdio-provider-selection.v2',
            'profile_id':'codex-app-server-stable-owned-stdio-window-v2','root_thread_id':THREAD,
            'cli_version':version,'native_version':'codex-cli '+version,
            'native_executable':dict(IMAGE if image is None else image)}

def initialized(module= None, *, profile=True, active=True):
    module = module or OWNER
    kwargs = {'observation_profile':module.OWNED_STDIO_OBSERVATION_0174} if profile else {}
    ledger = module.OwnedStdioQuiescenceV1(queue.Queue(), **kwargs)
    ledger.before_send({'id':1,'method':'initialize','params':{}})
    ledger.after_record({'id':1,'result':{}})
    ledger.before_send({'method':'initialized'})
    ledger.before_send({'id':2,'method':'thread/start','params':{}})
    ledger.after_record({'id':2,'result':{'thread':{'id':THREAD}}})
    if active:
        ledger.before_send({'id':3,'method':'turn/start','params':{'threadId':THREAD}})
        value = turn() if profile else {'id':TURN}
        ledger.after_record({'id':3,'result':{'turn':value}})
    return ledger

class ProfileMechanics(unittest.TestCase):
    def test_formal_config_uses_parsed_tables_and_preserves_model_and_effort(self):
        allowed = [b'', b'model="gpt-6-astra"\nmodel_reasoning_effort="xhigh"\n',
                   b'profile="formal"\n[profiles.formal]\nmodel="gpt-6-astra"\nmodel_reasoning_effort="max"\n[profiles.formal.features]\nhooks=false\nplugins=false\n',
                   b'hooks={}\nmcp_servers={}\nnotify=[]\n[features]\ncodex_hooks=false\nmcp_2026_07_28=false\n']
        for raw in allowed:
            with self.subTest(raw=raw):
                before=bytes(raw)
                START._conservative_config(raw)
                self.assertEqual(raw,before)
        forbidden=[b'mcp_servers={server={command="command"}}',
                   b'[hooks.SessionStart]\ncommand="command"',
                   b'notify=["command"]', b'plugins={extension={enabled=true}}',
                   b'profile="formal"\n[profiles.formal.features]\nhooks=true',
                   b'profiles={formal={features={codex_hooks=true}}}',
                   b'[features]\napps=true', b'[features]\nplugin_hooks="false"',
                   b'[features]\nskill_mcp_dependency_install=true',
                   b'[agents.fixture]\nconfig_file="external.toml"', b'features=[]',
                   b'profile="absent"',b'model="one"\nmodel="two"',b'\xff',b'x'*(128*1024+1)]
        for raw in forbidden:
            with self.subTest(raw=raw[:100]),self.assertRaisesRegex(ValueError,'OBSERVATION_0174_'):
                START._conservative_config(raw)
        # No launch path skips the parser any more: historical grants refuse before launch and every
        # selected successor descriptor is checked (native_compatibility_start_test).
        self.assertFalse(hasattr(START,'_observation_config_0174'))
        with self.assertRaisesRegex(ValueError,'OBSERVATION_0174_CONFIG_PARSE'):
            START._conservative_config(b'not parsed for historical dialect')

    def test_selector_requires_exact_official_version_and_release_image(self):
        self.assertEqual(OWNER.owned_stdio_observation_profile_v1('0.174.0', IMAGE), OWNER.OWNED_STDIO_OBSERVATION_0174)
        for version in ('0.172.0','0.174.1','0.174.0-preview','latest','codex-cli 0.174.0',None):
            with self.subTest(version=version):
                self.assertIsNone(OWNER.owned_stdio_observation_profile_v1(version, IMAGE))
        for image in (None, {}, dict(IMAGE, bytes=True), dict(IMAGE, bytes=IMAGE['bytes']-1), dict(IMAGE, sha256='0'*64)):
            with self.subTest(image=image), self.assertRaisesRegex(ValueError, 'RELEASE_IMAGE_REQUIRED'):
                OWNER.owned_stdio_observation_profile_v1('0.174.0', image)
        for value in ('0.174.0','latest',False,{}):
            with self.subTest(value=value), self.assertRaises(OWNER.QuiescenceRefusal):
                OWNER.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=value)

    def test_historical_default_valid_and_refused_forms_match_retained_owner(self):
        records = [
            item_event('reasoning', identity='r'),
            item_event('reasoning', complete=True, identity='r'),
            event('rawResponseItem/completed', item={'type':'message','id':'raw-1','role':'assistant','content':[]}),
            notification('turn/completed', threadId=THREAD, turn={'id':TURN,'status':'completed','items':[]}),
        ]
        del records[1]['params']['contentTokenCount']
        variants = [records, [terminal()], [item_event('contextCompaction')],
                    [event('item/reasoning/textDelta', itemId='absent',contentIndex=0,delta='x')],
                    [notification('mcpServer/startupStatus/updated',threadId=THREAD,name='old-server',status='starting')],
                    [notification('account/rateLimits/updated', rateLimits={'normalModelSlug':None})]]
        expected=[('accepted',TURN,[],[]),('refused','UNKNOWN_NATIVE_NOTIFICATION_SHAPE'),
                  ('refused','TOOLS_OR_UNKNOWN_ITEM_NOT_ADMITTED'),
                  ('refused','UNKNOWN_NATIVE_EVENT_REQUIRES_PROFILE_REVIEW'),
                  ('accepted',None,[],[('old-server','starting')]),
                  ('refused','UNKNOWN_NATIVE_NOTIFICATION_SHAPE')]
        def outcome(module, seq):
            q = initialized(module, profile=False)
            try:
                for msg in seq: q.after_record(copy.deepcopy(msg))
                return ('accepted', q._last_completed, sorted(q._items.items()), sorted(q._mcp.items()))
            except module.QuiescenceRefusal as error:
                return ('refused', str(error))
        for n, seq in enumerate(variants):
            with self.subTest(variant=n):
                self.assertEqual(outcome(OWNER,seq), expected[n])
                self.assertEqual(outcome(LEGACY,seq), expected[n])

    def test_complete_new_dialect_reaches_fence_without_mutating_records(self):
        ledger = initialized()
        records = frames(); before = copy.deepcopy(records)
        for message in records: ledger.after_record(message)
        ledger.before_send({'id':4,'method':'thread/read','params':{'threadId':THREAD}})
        ledger.after_record({'id':4,'result':{'thread':{'id':THREAD}}})
        receipt = ledger.acquire(); receipt.verify()
        self.assertEqual((receipt.thread_id,receipt.turn_id),(THREAD,TURN))
        self.assertEqual(records,before)
        self.assertFalse(ledger._lifecycle)
        self.assertEqual(ledger._children,set())

    def test_boundary_wire_observation_is_retained_but_not_health_for_that_turn(self):
        ledger=initialized()
        for message in frames(): ledger.after_record(message)
        ledger.before_send({'id':4,'method':'thread/read','params':{'threadId':THREAD}})
        ledger.after_record({'id':4,'result':{'thread':{'id':THREAD}}})
        ledger.acquire().verify()
        with self.assertRaisesRegex(OWNER.QuiescenceRefusal,'COMPACTION_DURING_HEALTH'):
            ledger.native_observation_record_v1(terminal())
        # An observation of a different turn is not falsely equated with the
        # nominated health turn. No received turn identity is rewritten here.
        other=initialized()
        for message in frames(): other.after_record(message)
        other.before_send({'id':4,'method':'thread/read','params':{'threadId':THREAD}})
        other.after_record({'id':4,'result':{'thread':{'id':THREAD}}})
        other.acquire().verify()
        other.before_send({'id':5,'method':'turn/start','params':{'threadId':THREAD}})
        next_turn=dict(turn(),id='different-turn',rootTurnId='different-turn')
        other.after_record({'id':5,'result':{'turn':next_turn}})
        later_frames=copy.deepcopy(frames()[3:])
        for msg in later_frames:
            params=msg['params']
            if 'turnId' in params: params['turnId']='different-turn'
            if 'turn' in params: params['turn'].update(id='different-turn',rootTurnId='different-turn')
            metadata=params.get('item',{}).get('internal_chat_message_metadata_passthrough')
            if type(metadata) is dict: metadata['turn_id']='different-turn'
            other.after_record(msg)
        later=later_frames[-1]
        self.assertEqual(other.native_observation_record_v1(later)['params']['turn']['id'],'different-turn')
        self.assertIsNone(other._failure)

    def test_new_turn_field_refuses_missing_foreign_and_unknown_authority(self):
        variants = [dict(turn(),rootTurnId='other'),dict(turn(),rootTurnId=None),dict(turn(),rootTurnId=True),
                    dict(turn(),governor=True),dict(turn(),startedAt=True),dict(turn(),error={}),
                    dict(turn(),status='failed'),dict(turn(),items=[{'type':'hookPrompt','id':'x','fragments':[]}])]
        missing = turn(); del missing['rootTurnId']; variants.append(missing)
        for value in variants:
            with self.subTest(value=value), self.assertRaises(OWNER.QuiescenceRefusal):
                initialized().after_record(notification('turn/started',threadId=THREAD,turn=value))

    def test_item_completion_count_and_lifecycle_controls(self):
        for count in (None,0,5,2**64-1):
            ledger = initialized(); ledger.after_record(item_event('contextCompaction'))
            msg = item_event('contextCompaction',complete=True); msg['params']['contentTokenCount']=count
            ledger.after_record(msg)
            self.assertFalse(ledger._items)
        for count in (True,-1,2**64,'5',{},[]):
            with self.subTest(count=count):
                ledger = initialized(); ledger.after_record(item_event('contextCompaction'))
                msg = item_event('contextCompaction',complete=True); msg['params']['contentTokenCount']=count
                with self.assertRaises(OWNER.QuiescenceRefusal): ledger.after_record(msg)
        for changed in ('foreign-thread','foreign-turn','wrong-id','wrong-kind','no-clock','unknown-field','pending-terminal','duplicate'):
            with self.subTest(changed=changed):
                ledger = initialized(); ledger.after_record(item_event('contextCompaction'))
                msg = item_event('contextCompaction',complete=True)
                if changed=='foreign-thread': msg['params']['threadId']='other'
                elif changed=='foreign-turn': msg['params']['turnId']='other'
                elif changed=='wrong-id': msg['params']['item']['id']='other'
                elif changed=='wrong-kind': msg['params']['item']={'type':'agentMessage','id':'item-1','text':'x'}
                elif changed=='no-clock': del msg['params']['completedAtMs']
                elif changed=='unknown-field': msg['params']['authority']=True
                elif changed=='pending-terminal': msg=terminal()
                elif changed=='duplicate': msg=item_event('contextCompaction')
                with self.assertRaises(OWNER.QuiescenceRefusal): ledger.after_record(msg)

    def test_reasoning_delta_requires_known_active_matching_item(self):
        for change in ('missing','wrong-kind','negative-index','bool-index','extra','foreign','after-completion','turn-type','item-type'):
            with self.subTest(change=change):
                ledger=initialized()
                if change!='missing': ledger.after_record(item_event('agentMessage' if change=='wrong-kind' else 'reasoning',identity='r',**({'text':''} if change=='wrong-kind' else {})))
                if change=='after-completion': ledger.after_record(item_event('reasoning',identity='r',complete=True))
                msg=event('item/reasoning/textDelta',itemId='r',contentIndex=0,delta='x')
                if change=='negative-index':msg['params']['contentIndex']=-1
                if change=='bool-index':msg['params']['contentIndex']=True
                if change=='extra':msg['params']['unknown']=0
                if change=='foreign':msg['params']['turnId']='other'
                if change=='turn-type':msg['params']['turnId']=[]
                if change=='item-type':msg['params']['itemId']=[]
                with self.assertRaises(OWNER.QuiescenceRefusal):ledger.after_record(msg)

    def test_raw_grammar_closes_unknown_tools_and_foreign_metadata(self):
        good = frames()[7]
        variants=[]
        for field,value in (('summary',[{'type':'not_summary','text':'x'}]),('content',[{'type':'tool','text':'x'}]),
                            ('id',False),('encrypted_content',3),('unknown',None),
                            ('internal_chat_message_metadata_passthrough',{'turn_id':'foreign'}),
                            ('internal_chat_message_metadata_passthrough',{'governor':True}),('type','function_call')):
            msg=copy.deepcopy(good);msg['params']['item'][field]=value;variants.append(msg)
        for msg in variants:
            with self.subTest(item=msg['params']['item']),self.assertRaises(OWNER.QuiescenceRefusal):
                initialized().after_record(msg)
        for kind in ('compaction','context_compaction'):
            initialized().after_record(event('rawResponseItem/completed',item={'type':kind,'encrypted_content':'opaque'}))

    def test_new_raw_message_fields_are_typed_and_version_scoped(self):
        base={'type':'message','role':'assistant','content':[]}
        for fields in ({}, {'id':None,'status':None,'phase':None,'encrypted_content':None},
                       {'id':'raw-id','status':'completed','phase':'partial_answer','encrypted_content':'opaque',
                        'internal_chat_message_metadata_passthrough':{'turn_id':TURN}}):
            initialized().after_record(event('rawResponseItem/completed',item=dict(base,**fields)))
        for key,value in (('id',False),('status',True),('phase','future'),('encrypted_content',{}),('future',0)):
            with self.subTest(key=key),self.assertRaises(OWNER.QuiescenceRefusal):
                initialized().after_record(event('rawResponseItem/completed',item=dict(base,**{key:value})))

    def test_formal_profile_refuses_hooks_mcp_warnings_and_unknown_frames(self):
        for msg in (notification('hook/started',threadId=THREAD),notification('hooks/notification',threadId=THREAD),
                    notification('mcpServer/startupStatus/updated',threadId=THREAD,name='server',status='starting'),
                    notification('warning',threadId=THREAD,message='x'),notification('future/event',threadId=THREAD,turnId=TURN),
                    item_event('hookPrompt',fragments=[]),item_event('mcpToolCall',server='server',tool='x')):
            with self.subTest(method=msg['method']),self.assertRaises(OWNER.QuiescenceRefusal):initialized().after_record(msg)

    def test_rate_limit_new_metadata_is_versioned_and_closed(self):
        for slug in (None,'model-identifier'):
            msg=notification('account/rateLimits/updated',rateLimits={'normalModelSlug':slug})
            initialized().after_record(msg)
        for limits in ({'normalModelSlug':True},{'normalModelSlug':{}},{'normalModelSlug':None,'future':None}):
            with self.subTest(limits=limits),self.assertRaises(OWNER.QuiescenceRefusal):
                initialized().after_record(notification('account/rateLimits/updated',rateLimits=limits))

    def test_health_projection_revalidates_and_preserves_original(self):
        ledger=initialized(); original=terminal(); retained=copy.deepcopy(original)
        ledger.after_record(original)
        projected=ledger.native_observation_record_v1(original)
        self.assertNotIn('rootTurnId',projected['params']['turn'])
        projected['params']['turn']['items'][0]['text']='changed copy'
        self.assertEqual(original,retained)
        for changed in ('root','unknown','foreign','missing','compaction'):
            with self.subTest(changed=changed):
                current=initialized(); msg=terminal();current.after_record(msg)
                if changed=='root':msg['params']['turn']['rootTurnId']='foreign'
                elif changed=='unknown':msg['params']['turn']['unknown']=0
                elif changed=='foreign':msg['params']['threadId']='foreign'
                elif changed=='compaction':msg['params']['turn']['items'].append({'id':'late-summary-compaction','type':'contextCompaction'})
                else:del msg['params']['turn']['rootTurnId']
                with self.assertRaises(OWNER.QuiescenceRefusal):current.native_observation_record_v1(msg)


CHILD = r'''
import json,sys,time
from pathlib import Path
wire, advance = map(Path,sys.argv[1:3])
frames=json.loads(Path(sys.argv[3]).read_text()); mode=sys.argv[4]
thread,turn=frames[-1]['params']['threadId'],frames[-1]['params']['turn']
def send(value):
    raw=value if isinstance(value,str) else json.dumps(value,separators=(',',':'))
    frame=(raw+'\n').encode('utf-8')
    with wire.open('ab') as out:out.write(frame)
    sys.stdout.buffer.write(frame);sys.stdout.buffer.flush()
for line in sys.stdin:
    request=json.loads(line); method=request['method']
    if method=='initialized':continue
    result={}
    if method in ('thread/start','thread/resume','thread/read'):
        result={'thread':{'id':thread,'path':sys.argv[5]}}
    if method=='turn/start':
        active=dict(turn,rootTurnId=turn['id'],status='inProgress',items=[],itemsView='notLoaded',completedAt=None,durationMs=None)
        result={'turn':active}
        send({'method':'turn/started','params':{'threadId':thread,'turn':active}})
    send({'id':request['id'],'result':result})
    if method=='turn/start':
        for frame in frames:
            if mode=='duplicate' and frame.get('method')=='turn/completed':
                raw=json.dumps(frame,separators=(',',':'))
                raw=raw.replace('"rootTurnId":','"rootTurnId":"foreign","rootTurnId":',1)
                send(raw)
            else:send(frame)
    if method=='thread/read' and request['params'].get('fixtureAdvance'):
        while not advance.exists():time.sleep(.005)
        send(frames[0])
'''

class ComposedOwner(unittest.TestCase):
    @contextlib.contextmanager
    def composed(self, *, mode='positive', profile=True, through_start=False, startup_wrapper=False):
        with tempfile.TemporaryDirectory(prefix='dg18-0174-owner-') as directory:
            work=Path(directory); colocated=work/'owners';colocated.mkdir()
            repo=work/'repo';repo.mkdir()
            profile_dir=work/'profile';profile_dir.mkdir()
            sessions=profile_dir/'sessions';sessions.mkdir()
            rollout=sessions/('rollout-'+THREAD+'.jsonl');rollout.write_bytes(b'CONSTRUCTED NO AUTHENTIC ROLLOUT\n')
            config=profile_dir/'config.toml';config.write_bytes(b'model="CONSTRUCTED-NO-MODEL-DISPATCH"\n')
            image=work/'inert-official-image.exe';image.write_bytes(b'INERT FIXTURE, NEVER EXECUTED\n')
            copies={
                'source_owner':ROOT/(REL+'compaction-source-owner-codex-app.py'),
                'loop':ROOT/(REL+'owned_stdio_loop.py'),'runner':ROOT/(REL+'owned_stdio_or_start.py'),
                'helper':ROOT/HELPER,'claim':BASE/'skills/implementaudit/scripts/claim-run-rotation.py'}
            for path in (*copies.values(),BASE/'skills/implementaudit/scripts/canonical_custody.py'):
                shutil.copy2(path,colocated/path.name)
            pins={key:pin(colocated/path.name) for key,path in copies.items()}
            driver=None;stage_owner=None;grant=None
            if through_start:
                stage_owner=load('constructed_start_claim_'+sha(str(work).encode()),colocated/'claim-run-rotation.py')
                old={'pointer':'CONSTRUCTED-PREIMAGE','marker':'CONSTRUCTED-MARKER'}
                stage_owner.managed=lambda context:dict(old)
                stage_owner.native_process_identity_v1=lambda pid:{'pid':pid,'creation_filetime':1,'image':str(image)}
                template=(colocated/'owned_stdio_or_start.py').read_bytes()
                record=compat_record()
                grant={'schema':'implementaudit.or-owned-stdio-stage-a.v3','operation':'constructed-start',
                    'native_compatibility':record,
                    'expected_old':old,'binary':dict(IMAGE,path=str(image)),'profile':str(profile_dir),
                    'profile_config':pin(config),'runner_template':{'bytes':len(template),'sha256':sha(template)},
                    'producer_pins':{k:v for k,v in pins.items() if k!='runner'},'initialize':{},
                    'thread_start':{'cwd':str(repo),'experimentalRawEvents':True},
                    'expires_at_ms':time.time_ns()//1000000+20000,'maximum_seconds':19}
                grant_path=work/'constructed-grant.json';grant_path.write_bytes(stage_owner.canonical(grant))
                selected=template.replace(b'OR_STAGE_A_GRANT_PIN = None',
                    ('OR_STAGE_A_GRANT_PIN = '+repr(pin(grant_path))).encode(),1)
                self.assertNotEqual(selected,template)
                (colocated/'owned_stdio_or_start.py').write_bytes(selected)
                pins['runner']=pin(colocated/'owned_stdio_or_start.py')
                driver=load('constructed_start_'+sha(str(work).encode()),colocated/'owned_stdio_or_start.py')
            source=load('composed_owner_'+sha(str(work).encode()),colocated/'compaction-source-owner-codex-app.py')
            original_loader=source._np_module;helpers=[]
            def instrument_claim(pin_value, basename, custody=None):
                helper=original_loader(pin_value,basename,custody)
                if basename=='bounded_source_owner.py':
                    original_claim=helper.load_live_claim_v1
                    def claim_with_constructed_windows_identity(*args):
                        claim=original_claim(*args)
                        claim.native_process_identity_v1=lambda pid:{'pid':pid,'creation_filetime':1,'image':str(image)}
                        return claim
                    helper.load_live_claim_v1=claim_with_constructed_windows_identity
                    helpers.append(helper)
                return helper
            # Boundary wire fixtures deliberately contain compaction. The
            # health subject contains none; adverse modes insert actual wire
            # forms into that same nominated health turn through real pipes.
            sequence=frames()[3:]
            if mode == 'health-typed-compaction': sequence=frames()[:3]+sequence
            if mode == 'health-typed-start': sequence=[frames()[0]]+sequence
            if mode == 'health-typed-completion': sequence=[frames()[2]]+sequence
            if mode == 'health-raw-compaction': sequence=[event('rawResponseItem/completed',item={'type':'compaction','encrypted_content':'opaque'})]+sequence
            if mode == 'health-raw-context-compaction': sequence=[frames()[1]]+sequence
            if mode == 'health-legacy-compaction': sequence=[event('thread/compacted')]+sequence
            if mode == 'health-summary-compaction': sequence[-1]['params']['turn']['items'].append({'id':'summary-compact','type':'contextCompaction'})
            if mode=='foreign-root':sequence[-1]['params']['turn']['rootTurnId']='foreign'
            if mode=='wrong-usage':sequence[-2]['params']['tokenUsage']['last']['totalTokens']+=1
            if mode=='oversize':sequence[0]=notification('future/event',threadId=THREAD,turnId=TURN,padding='x'*(256*1024))
            if not profile:
                for msg in sequence:
                    if msg.get('method')=='turn/completed':msg['params']['turn'].pop('rootTurnId')
            wire,advance=work/'wire.jsonl',work/'advance'
            stimuli=work/'stimuli.json';stimuli.write_bytes(json.dumps(sequence).encode())
            with subprocess.Popen([sys.executable,'-I','-B','-c',CHILD,str(wire),str(advance),str(stimuli),mode,str(rollout)],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as process:
                producer=None
                try:
                    with contextlib.ExitStack() as stack:
                        stack.enter_context(mock.patch.object(source,'_np_module',side_effect=instrument_claim))
                        if through_start:
                            # Windows image/release/grant authority are constructed
                            # seams. START's selection, config parser, marker,
                            # startup exchange, namespace and cleanup execute.
                            held_pin=driver._held_pin
                            def constructed_image_pin(owner,stack,pin_value,maximum,*,image=False):
                                if image:
                                    return stack.enter_context(owner.PinnedFile(Path(pin_value['path']),max_bytes=maximum)),None
                                return held_pin(owner,stack,pin_value,maximum,image=image)
                            launches=[]
                            def supplied_python_transport(argv,**kwargs):
                                self.assertEqual(argv,[str(image),'app-server','--listen','stdio://'])
                                launches.append(argv)
                                return process
                            stack.enter_context(mock.patch.object(driver,'_held_pin',side_effect=constructed_image_pin))
                            stack.enter_context(mock.patch.object(driver,'_validate_scope',return_value=None))
                            stack.enter_context(mock.patch.object(driver,'_release_read',return_value=({
                                'tag_name':'rust-v0.174.0','draft':False,'prerelease':False,'assets':[{
                                'name':'codex-x86_64-pc-windows-msvc.exe','digest':'sha256:'+IMAGE['sha256'],
                                'size':IMAGE['bytes']}]},'e'*64)))
                            stack.enter_context(mock.patch.object(driver,'os',types.SimpleNamespace(
                                name='nt',environ={},getpid=os.getpid,fsync=os.fsync)))
                            stack.enter_context(mock.patch.object(driver,'subprocess',types.SimpleNamespace(
                                Popen=supplied_python_transport,PIPE=subprocess.PIPE,DEVNULL=subprocess.DEVNULL,CREATE_NO_WINDOW=0)))
                            observer=HEALTH.StartupObserverV1() if startup_wrapper else None
                            wrapped=HEALTH.StageAOnlySourceV1(source,observer,stage_owner.native_process_identity_v1) if observer else source
                            producer,facts=stack.enter_context(driver.open_owned_or_stage_a_v1(
                                stage_owner,wrapped,{'repo':repo},emit=lambda x:None))
                            self.assertEqual(facts['source_path'],str(rollout))
                            self.assertEqual(len(launches),1)
                            producer._fixture_startup_observer=observer
                            producer._fixture_record=record
                        else:
                            selected=source.owned_stdio_observation_profile_v1('0.174.0',IMAGE) if profile else None
                            producer=source.own_live_stdio_process_v1(process,pins,emit=lambda x:None,observation_profile=selected)
                            loop=producer.loop;deadline=time.monotonic()+10
                            loop.call('initialize',{},deadline);loop.notify('initialized',{},deadline)
                            loop.call('thread/start',{'experimentalRawEvents':True},deadline)
                            loop.call('thread/read',{'threadId':THREAD},deadline)
                        yield source,helpers[0],producer,wire,advance
                finally:
                    if producer is not None and not through_start:
                        producer.loop.close(time.monotonic()+5)
                        for held in reversed(producer.held):held.close()
                    elif process.poll() is None:
                        process.terminate();process.wait(5)
                    if process.stderr:process.stderr.close()

    def transfer(self, source, helper, producer, *, version='0.174.0', image=None):
        record=getattr(producer,'_fixture_record',None)
        if record is None:  # Direct factory with the retained 0.174 string profile: the legacy v2 selection.
            selected=legacy_selection(version,image)
        else:  # Launched through START with a successor grant: the provider-v3 selection of the same record.
            selected=dict(legacy_selection(),schema='implementaudit.codex-owned-stdio-provider-selection.v3',
                          native_compatibility=copy.deepcopy(record))
        captured={'schema':'CONSTRUCTED-UNADMITTED-ACQUISITION-NO-NATIVE-CREDIT'}
        producer._sealed=captured
        runtime=(selected,None,None,helper,None)
        # The constructed capture carries no version label. The real CSO classifies an unlabeled, unselected
        # capture as unknown and refuses (covered in native_compatibility_bso_test), where the old literal check
        # returned None. That gate is therefore a seam for this producer (the same None as before, for every
        # later exchange); the transfer's own selected-profile comparison stays real.
        producer.dg18_maintenance_gate_v1=lambda *,deadline=None:None
        with mock.patch.object(source,'_as_capture_v1',return_value=captured), \
             mock.patch.object(helper,'read_preopen_route_v1',return_value=b'CONSTRUCTED-CURRENT-PREOPEN'):
            return helper.transfer_live_interval_v1(runtime,producer,source,None)

    def begin_observation(self, loop):
        nomination=binding();del nomination['turn_id']
        params={'threadId':THREAD,'model':'CONSTRUCTED-NO-MODEL-DISPATCH','input':[]}
        loop.arm_next_rotation_observation_v1(params,nomination,NATIVE.WindowStateV2)
        loop.call('turn/start',params,time.monotonic()+10)
        return loop.native_state

    def test_actual_factory_transfer_and_window_health_reach_same_pipe_fence(self):
        with self.composed(through_start=True) as (source,helper,producer,wire,advance):
            loop=producer.loop;original=loop.ledger;pipes=(loop._input,loop._output);process=loop.process
            before=loop.live_acquisition_facts_v1()
            self.assertEqual(before['wire_prefix_sha256'],sha(wire.read_bytes()))
            retained=self.transfer(source,helper,producer)
            self.assertEqual(retained['authority_ceiling'],'NONE')
            self.assertIs(loop._retired_intervals[0][0],original)
            self.assertEqual(loop.ledger._observation_profile,
                             source.require_owned_stdio_release_v1(IMAGE,producer._fixture_record)['observation_profile'])
            self.assertIs(loop.process,process);self.assertEqual((loop._input,loop._output),pipes)
            self.assertIsNone(loop.ledger._thread)
            loop.call('thread/resume',{'threadId':THREAD},time.monotonic()+10)
            state=self.begin_observation(loop)
            loop.wait_terminal(TURN,time.monotonic()+10)
            self.assertEqual(state._snapshot['usage'],exact()['params']['usage'])
            self.assertEqual(state._reported_window['model_context_window'],475000)
            loop.call('thread/read',{'threadId':THREAD,'fixtureAdvance':True},time.monotonic()+10)
            receipt=loop.rotation_observation_fence_v1(state);receipt.verify()
            self.assertEqual(state._health(),9439)
            self.assertEqual(loop._wire.hexdigest(),sha(wire.read_bytes()))
            self.assertIn(b'"rootTurnId"',wire.read_bytes())
            reservation=mock.Mock(spec=['cancel_now'])
            loop.bind_rotation_reservation_v1(state,receipt,reservation)
            EVIDENCE.append({'scope':'CONSTRUCTED_START_REAL_PIPE_FACTORY_TRANSFER_HEALTH','native_qualification':False,
                'wire_bytes':loop._wire_bytes,'wire_sha256':loop._wire.hexdigest(),'frames':loop._ordinal,
                'window':475000,'usage':dict(state._snapshot['usage']),'retired_intervals':len(loop._retired_intervals),
                'health_bp':state._health(),'same_process_and_pipes':True})
            advance.touch()
            with loop._condition:self.assertTrue(loop._condition.wait_for(lambda:loop._failure is not None,timeout=5))
            with self.assertRaises(source.QuiescenceRefusal):receipt.verify()
            reservation.cancel_now.assert_called()
            self.assertIsNotNone(state._problem)

    def test_actual_startup_wrapper_keeps_profile_and_refuses_model_dispatch(self):
        with self.composed(through_start=True,startup_wrapper=True) as (source,helper,producer,wire,advance):
            observer=producer._fixture_startup_observer
            self.assertEqual(producer.loop.ledger._observation_profile,
                             source.require_owned_stdio_release_v1(IMAGE,producer._fixture_record)['observation_profile'])
            self.assertEqual(observer.installed_at_revision,0)
            self.assertEqual(observer.requests_by_method(),{'initialize':1,'initialized':1,'thread/start':1,'thread/read':1})
            self.assertEqual(observer.model_turns,0)
            before=wire.read_bytes()
            with self.assertRaisesRegex(source.QuiescenceRefusal,'STAGE_A_ONLY_SCOPE_REFUSES_REQUEST'):
                producer.loop.ledger.before_send({'id':99,'method':'turn/start','params':{'threadId':THREAD}})
            self.assertEqual(wire.read_bytes(),before)
            self.assertEqual(observer.requests_refused,['turn/start'])
            self.assertFalse(producer.loop._retired_intervals)
            EVIDENCE.append({'scope':'CONSTRUCTED_START_REAL_STARTUP_WRAPPER','native_qualification':False,
                'requests':observer.requests_by_method(),'model_turns':0,'model_request_refused_before_wire':True})
        self.assertIsNotNone(producer.process.poll())
        self.assertTrue(producer.process.stdin.closed and producer.process.stdout.closed)

    def test_transfer_rejects_profile_or_tuple_change_before_ledger_replacement(self):
        for version,image,profile in (('0.172.0',None,True),('0.174.0',dict(IMAGE,bytes=1),True),
                                      ('0.174.0',dict(IMAGE,sha256='0'*64),True),('0.174.0',None,False)):
            with self.subTest(version=version,image=image,profile=profile),self.composed(profile=profile) as (source,helper,producer,_,__):
                original=producer.loop.ledger
                with self.assertRaises(ValueError):self.transfer(source,helper,producer,version=version,image=image)
                self.assertIs(producer.loop.ledger,original)
                self.assertEqual(producer.loop._retired_intervals,[])
                self.assertEqual(producer.loop._transfer_stage,'CAPTURE')

    def test_transfer_bookend_rejects_profile_change_during_current_owner_read(self):
        with self.composed() as (source,helper,producer,_,__):
            selected=legacy_selection()
            capture={'schema':'CONSTRUCTED-UNADMITTED'};producer._sealed=capture
            original=producer.loop.ledger;reads=[]
            def current_route(*args):
                reads.append(1)
                if len(reads)==2:selected['native_executable']['sha256']='0'*64
                return b'CONSTRUCTED-CURRENT-PREOPEN'
            with mock.patch.object(source,'_as_capture_v1',return_value=capture), \
                 mock.patch.object(producer,'dg18_maintenance_gate_v1',return_value=None), \
                 mock.patch.object(helper,'read_preopen_route_v1',side_effect=current_route), \
                 self.assertRaisesRegex(ValueError,'RELEASE_IMAGE_REQUIRED'):
                helper.transfer_live_interval_v1((selected,None,None,helper,None),producer,source,None)
            self.assertIs(producer.loop.ledger,original)
            self.assertEqual(producer.loop._retired_intervals,[])

    def test_real_transport_rejects_root_duplicate_keys_usage_mismatch_and_frame_overflow(self):
        for mode in ('foreign-root','duplicate','wrong-usage','oversize'):
            with self.subTest(mode=mode),self.composed(mode=mode) as (source,helper,producer,_,__):
                loop=producer.loop
                self.transfer(source,helper,producer)
                loop.call('thread/resume',{'threadId':THREAD},time.monotonic()+10)
                try:
                    self.begin_observation(loop)
                    loop.wait_terminal(TURN,time.monotonic()+10)
                except (ValueError,source.QuiescenceRefusal):pass
                with loop._condition:self.assertTrue(loop._condition.wait_for(lambda:loop._failure is not None,timeout=5))
                expected={'foreign-root':'TURN_SCOPE','duplicate':'duplicate native field',
                          'wrong-usage':'LAST_MISMATCH','oversize':'frame exceeds'}[mode]
                self.assertIn(expected,str(loop._failure))
                self.assertIsNotNone(loop.native_state._problem)
                with self.assertRaises((ValueError,source.QuiescenceRefusal,NATIVE.NativeInputError)):
                    loop.rotation_observation_fence_v1(loop.native_state)

    def test_actual_health_rejects_each_compaction_wire_form(self):
        modes=('health-typed-compaction','health-typed-start','health-typed-completion',
               'health-raw-compaction','health-raw-context-compaction',
               'health-legacy-compaction','health-summary-compaction')
        for mode in modes:
            with self.subTest(mode=mode),self.composed(mode=mode) as (source,helper,producer,wire,_):
                loop=producer.loop
                self.transfer(source,helper,producer)
                loop.call('thread/resume',{'threadId':THREAD},time.monotonic()+10)
                try:
                    self.begin_observation(loop)
                    loop.wait_terminal(TURN,time.monotonic()+10)
                except (ValueError,source.QuiescenceRefusal): pass
                with loop._condition:
                    failed=loop._condition.wait_for(lambda:loop._failure is not None,timeout=2)
                self.assertTrue(failed,mode+' was accepted as an exact health candidate')
                wanted='UNKNOWN_ITEM_COMPLETION' if mode=='health-typed-completion' else (
                    'LEGACY_COMPACTION' if mode=='health-legacy-compaction' else 'COMPACTION_DURING_HEALTH')
                self.assertIn(wanted,str(loop._failure))
                self.assertIsNotNone(loop.native_state._problem)
                with self.assertRaises((ValueError,source.QuiescenceRefusal,NATIVE.NativeInputError)):
                    loop.rotation_observation_fence_v1(loop.native_state)
                EVIDENCE.append({'scope':'REAL_PIPE_EXACT_HEALTH_COMPACTION_REFUSAL',
                    'mode':mode,'wire_sha256':sha(wire.read_bytes()),'native_qualification':False,
                    'failure':str(loop._failure),'receiving_fence_available':False})

    def test_fixed_transport_resource_ceiling_and_historical_owner_exclusion(self):
        self.assertEqual((LOOP.MAX_FRAME,LOOP.MAX_WIRE_PREFIX),(262144,2097152))
        historical='source-peers/native-runtime/skills/implementaudit/scripts/compaction-source-owner-codex-app.py'
        if (ROOT/historical).exists():self.assertEqual((ROOT/historical).read_bytes(),(BASE/historical).read_bytes())


def main():
    global ROOT,BASE,RECEIPT,OWNER,LOOP,NATIVE,LEGACY,START,HEALTH,DESCRIPTORS
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--baseline-root',type=Path,help='Optional retained prepatch tree for the historical differential control')
    parser.add_argument('--json-out',type=Path)
    parser.add_argument('--health-entry-source',type=Path,help='Composed native-health-entry.py, including observation profile forwarding')
    args,rest=parser.parse_known_args()
    ROOT=args.source_root.resolve();BASE=(args.baseline_root or ROOT).resolve();RECEIPT=args.json_out
    paths=[ROOT/(REL+name) for name in ('compaction-source-owner-codex-app.py','owned_stdio_loop.py','owned_stdio_or_start.py')]
    paths += [ROOT/HELPER,BASE/(REL+'compaction-source-owner-codex-app.py')]
    paths += [BASE/'skills/implementaudit/scripts'/name for name in ('canonical_rotation_inputs.py','claim-run-rotation.py','canonical_custody.py')]
    paths += [Path(__file__).resolve()]
    health_path=(args.health_entry_source or ROOT/'scripts/native-health-entry.py').resolve()
    paths += [health_path]
    DESCRIPTORS=[pin(path) for path in paths]
    OWNER=load('observation0174_under_test',paths[0]);LOOP=load('observation0174_loop',paths[1])
    START=load('observation0174_start',paths[2])
    LEGACY=load('observation0174_legacy',BASE/(REL+'compaction-source-owner-codex-app.py'))
    NATIVE=load('observation0174_native_inputs',BASE/'skills/implementaudit/scripts/canonical_rotation_inputs.py')
    HEALTH=load('observation0174_health_entry',health_path)
    program=unittest.main(argv=[sys.argv[0],*rest],exit=False)
    unchanged=DESCRIPTORS==[pin(path) for path in paths]
    result={'schema':'dg18.observation-0174-constructed-controls.v1','passed':program.result.wasSuccessful() and unchanged,
            'tests':program.result.testsRun,'failures':len(program.result.failures),'errors':len(program.result.errors),
            'native_qualification':False,'source_unchanged':unchanged,'sources':DESCRIPTORS,'evidence':EVIDENCE,
            'historical_comparison':'independent supplied baseline' if BASE!=ROOT else 'explicit retained historical outcomes',
            'seams':['Windows native_process_identity_v1 returns constructed identity',
                     'selected acquisition and canonical pre-OPEN record are constructed',
                     'START grant validation, tag-bound release read and Windows image identity are constructed',
                     'compatibility records are constructed synthetic data, not received support',
                     'START Windows launch boundary returns the real fixture Python transport; no Windows API qualification',
                     'Python JSON-lines child replaces Codex; no model or accepting publication']}
    if RECEIPT:
        RECEIPT.parent.mkdir(parents=True,exist_ok=True)
        RECEIPT.write_bytes((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
