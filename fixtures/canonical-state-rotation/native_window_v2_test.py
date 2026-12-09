#!/usr/bin/env python3
"""Constructed current v5 receiver/source controls; no native selection or publication.

Exact modules are loaded from repository-relative source paths. The actual v5
receiver controls require supported POSIX retained-file descriptors. Their only
authority seam is an injected private held-profile tuple with constructed bytes;
process identity and clocks are also injected. Their actual receiver, selection,
provider/release/entitlement, preparation, measurement, image-file and clock
validators execute unchanged. The binary is inert fixture bytes, never launched.
Pure shape, state and schema controls use constructed bindings without loading
the claim/custody owner on unsupported hosts. Prospective source-boundary
controls additionally construct the canonical episode, request storage and
measurement seams while executing the actual issuer/reservation/receiver.
No native token measurement, real grant or Windows custody is qualified.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import ctypes  # Standard-library bootstrap before the no-external-effect fence.
import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'skills/implementaudit/scripts'
PROSPECTIVE_SOURCE = ROOT/'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
_WORK_DIRECTORY = tempfile.TemporaryDirectory(prefix='r0039-current-v5-')
WORK = Path(_WORK_DIRECTORY.name).resolve()
RECORDS = []
EFFECT_ATTEMPTS = []
WALL = int(datetime.datetime(2026,12,4,12,0,tzinfo=datetime.timezone.utc).timestamp()*1000)
MONO = 100_000_000_000
POSIX_DESCRIPTOR_SCOPE = (
    os.name == 'posix'
    and all(hasattr(os,name) for name in ('O_DIRECTORY','O_NOFOLLOW','getuid'))
    and all(operation in os.supports_dir_fd for operation in (os.open,os.stat,os.mkdir)))
POSIX_SKIP_REASON = (
    'Constructed v5 receiver controls require POSIX retained descriptors '
    '(O_DIRECTORY, O_NOFOLLOW, getuid and open/stat/mkdir dir_fd); '
    'this fixture does not execute or qualify Windows native custody')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n'

def effect_fence(event,args):
    if event.startswith(('subprocess.','socket.','ctypes.')) or event in {
            'os.fork','os.exec','os.posix_spawn','os.system','os.kill','os.killpg'}:
        EFFECT_ATTEMPTS.append(event)
        raise AssertionError('CONSTRUCTED_V5_CONTROL_FORBIDS_EXTERNAL_EFFECT:'+event)

if __name__ == '__main__':
    sys.addaudithook(effect_fence)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module

# Bind the actual source of this invocation, never an assumed commit.
MANIFEST={'scope':'Exact repository source bytes and modes for this fixture invocation', 'paths':[]}
for path in (*(SOURCE/name for name in ('claim-run-rotation.py','canonical_rotation_inputs.py','canonical_custody.py')),
             PROSPECTIVE_SOURCE, Path(__file__).with_name('native_compatibility_provision_test.py')):
    raw=path.read_bytes()
    MANIFEST['paths'].append({'path':path.relative_to(ROOT).as_posix(),
        'bytes':len(raw),'sha256':sha(raw),'mode':'100755' if path.stat().st_mode&0o111 else '100644'})
OWNER=(load('constructed_current_v5_claim',SOURCE/'claim-run-rotation.py')
       if POSIX_DESCRIPTOR_SCOPE else None)
NATIVE=load('constructed_current_v2_inputs',SOURCE/'canonical_rotation_inputs.py')
PRODUCT_REFUSALS=((OWNER.RotationError,) if OWNER is not None else ())+(NATIVE.NativeInputError,)
SOURCE_PATHS={str(SOURCE/'claim-run-rotation.py'),str(SOURCE/'canonical_rotation_inputs.py'),str(PROSPECTIVE_SOURCE)}

@contextlib.contextmanager
def actual_trace():
    calls=[]
    def profile(frame,event,arg):
        if event=='call' and frame.f_code.co_filename in SOURCE_PATHS:
            calls.append(frame.f_code.co_name)
    prior=sys.getprofile()
    sys.setprofile(profile)
    try:
        yield calls
    finally:
        sys.setprofile(prior)

def exact_message(binding,*,omit_cache_write=False):
    usage={'inputTokens':72,'outputTokens':3,'totalTokens':75,
           'cachedInputTokens':1,'cacheWriteInputTokens':0,'reasoningOutputTokens':1}
    if omit_cache_write:
        usage.pop('cacheWriteInputTokens')
    return {'method':'rawResponse/completed','params':{
        'threadId':binding['thread_id'],'turnId':binding['turn_id'],
        'responseId':'resp_constructed_v5','usage':usage}}

def window_message(binding):
    usage=exact_message(binding)['params']['usage']
    return {'method':'thread/tokenUsage/updated','params':{
        'threadId':binding['thread_id'],'turnId':binding['turn_id'],
        'tokenUsage':{'last':dict(usage),'total':dict(usage),'modelContextWindow':100}}}

def terminal_message(binding):
    return {'method':'turn/completed','params':{'threadId':binding['thread_id'],
        'turn':{'id':binding['turn_id'],'status':'completed','items':[]}}}

class ConstructedCase(unittest.TestCase):
    producer_template = None

    def setUp(self):
        self.stack=contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.tmp=Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix='case-',dir=WORK))).resolve()
        self.context={'repo':self.tmp,'controller':'constructed-v5','claim_id':'1'*32,
                      'run_root_identity':'.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
        self.stack.enter_context(mock.patch.object(time,'time_ns',return_value=WALL*1_000_000))
        self.stack.enter_context(mock.patch.object(time,'time',return_value=WALL/1000))
        self.stack.enter_context(mock.patch.object(time,'monotonic_ns',return_value=MONO))
        image=self.tmp/'inert-native-image.bin'
        image.write_bytes(b'CONSTRUCTED INERT BYTES; NEVER EXECUTED.\n')
        self.image=image
        self.host={'name':'codex','version':'0.174.0','binary_sha256':sha(image.read_bytes()),
                   'effective_config_sha256':'8'*64,'model':'constructed-no-model-dispatch'}
        self.subject={k:self.context[k] for k in ('controller','claim_id','run_root_identity')}
        self.subject.update(receipt_token='refs/implementaudit/continuity-receipts/constructed-v5/G0001@'+'2'*40,
                            state_sha256='3'*64,roadmap_sha256='4'*64)
        self.policy={'id':'R2-NATIVE-REMAINING-WINDOW','maximum_age_ms':30000}
        self.tokenizer={'name':'CONSTRUCTED_NO_TOKENIZER_CALL','implementation':'fixture',
                        'version':'1','encoding_sha256':'a'*64}
        release={'utc':datetime.datetime.fromtimestamp((WALL-10000)/1000,datetime.timezone.utc).isoformat(),
                 'scope':'FRESH_CODEX_CLI_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT',
                 'release':'https://github.com/openai/codex/releases/tag/rust-v0.174.0','stable':'0.174.0',
                 'windows_path':str(image),'sha256':self.host['binary_sha256'],
                 'observed':['codex-cli 0.174.0']*4,'controls':'older and prerelease refused'}
        if self.producer_template is not None:
            # Use the runtime selection contract for an inert fixture. The
            # historical 0.174 image has a fixed digest and cannot be invented.
            fixture = load('constructed_provision', Path(__file__).with_name('native_compatibility_provision_test.py'))
            binary = dict(path=str(image), bytes=image.stat().st_size, sha256=self.host['binary_sha256'])
            receipt = fixture.installation_receipt(binary)
            receipt_path = self.tmp/'constructed-installation.json'
            body = fixture.record_bytes(receipt)
            receipt_path.write_bytes(body)
            compatible = fixture.compatibility(receipt, dict(path=str(receipt_path), bytes=len(body), sha256=sha(body)))
            version = receipt['artifact']['release']
            self.host['version'] = version
            release.update(schema='implementaudit.codex-runtime-release-selection.v1',
                scope='FRESH_CODEX_IMAGE_SELECTION_FOR_RUNTIME_ADMISSION_NO_HOST_OR_ROTATION_GRANT',
                release='https://github.com/openai/codex/releases/tag/rust-v'+version, stable=version,
                observed=['codex-cli '+version]*4, compatibility_sha256=sha(fixture.record_bytes(compatible)),
                controls='unreceived images and prerelease refused; runtime compatibility checked at use')
        # Constructed bytes imitate the exact retained readback shape; they are
        # never evidence of an actual release query, Windows process or issuer.
        release_raw=json.dumps(release,indent=2).encode('ascii')
        self.activation={'schema':'implementaudit.selected-native-window.v2',
            'issuer':'EXPLICIT-CONSTRUCTED-OWNER-NO-AUTHORITY','thread_id':'constructed-thread',
            'host':copy.deepcopy(self.host),'budget_policy':copy.deepcopy(self.policy),
            'tokenizer':copy.deepcopy(self.tokenizer),'channel':'app-server',
            'semantic_contract_sha256':'b'*64,'release_evidence_sha256':sha(release_raw),
            **{k:self.context[k] for k in ('controller','claim_id','run_root_identity')}}
        self.provider={'schema':'implementaudit.codex-owned-stdio-provider-selection.v2',
            'root_thread_id':'constructed-thread','cli_version':'0.174.0','native_version':'codex-cli 0.174.0',
            'native_executable':{'path':str(image),'sha256':self.host['binary_sha256']},
            'window_activation':copy.deepcopy(self.activation)}
        if self.producer_template is not None:
            self.provider.update(schema='implementaudit.codex-owned-stdio-provider-selection.v3',
                profile_id='codex-app-server-stable-owned-stdio-window-v2', native_compatibility=compatible,
                cli_version=version, native_version='codex-cli '+version, native_executable=binary)
        producer_raw=(self.producer_template.read_bytes() if self.producer_template is not None
                      else b'# CONSTRUCTED PRIVATE PROFILE PLACEHOLDER; NEVER IMPORTED\n')
        provider_raw=OWNER.canonical(self.provider)
        self.selected={**{k:self.context[k] for k in ('controller','claim_id','run_root_identity')},
            'repo':str(self.tmp),'issuer':self.activation['issuer'],'source_owner':'codex-owned-stdio-window-v2',
            'source_contract_sha256':'b'*64,'provider_selection_sha256':sha(provider_raw),
            'producer_sha256':sha(producer_raw),'owner_decision_locator':'unfilled'}
        self.consumer=sha(OWNER._verify_claim_load_identity_v1())
        entitlement={'schema':'implementaudit.window-issuer-entitlement.v2',
            'effect':'ISSUE_FOR_CURRENT_ACCEPTED_PREPARATION_ONLY','issuer':self.selected['issuer'],
            'activation_sha256':sha(OWNER.canonical(self.activation)),
            'source_contract_sha256':self.selected['source_contract_sha256'],
            'template_sha256':OWNER._NATIVE_WINDOW_TEMPLATE_SHA256,'consumer_sha256':self.consumer,
            **{k:self.selected[k] for k in ('repo','controller','claim_id','run_root_identity')}}
        entitlement_raw=OWNER.canonical(entitlement)
        self.selected['owner_decision_locator']='sha256:'+sha(entitlement_raw)
        paths=[]
        for name,raw in [('constructed-producer.py.txt',producer_raw),('provider.json',provider_raw),
                         ('selected-stable-release.json',release_raw),('window-issuer-decision.json',entitlement_raw)]:
            path=self.tmp/name;path.write_bytes(raw);paths.append(path)
        self.held=tuple(self.stack.enter_context(OWNER.PinnedFile(p,max_bytes=512*1024 if p == paths[0] else 16384))
                        for p in paths)
        self.stack.enter_context(mock.patch.object(OWNER,'_NATIVE_PRIVATE_PROFILE_V1',(self.tmp,self.selected,self.held)))
        self.stack.enter_context(mock.patch.object(OWNER,'_NATIVE_INPUT_BINARY_PIN_V1',None))
        self.stack.callback(self.close_image)
        self.processes={pid:{'pid':pid,'creation_filetime':1000+pid,'image':str(image)} for pid in (41,42,os.getpid())}
        def identity(pid):
            if pid not in self.processes:
                raise OWNER.RotationError('CONSTRUCTED_PROCESS_ABSENT')
            return dict(self.processes[pid])
        self.identity_mock=self.stack.enter_context(mock.patch.object(OWNER,'native_process_identity_v1',side_effect=identity))
        self.grant={'schema':'implementaudit.native-rotation-owner-grant.v2','status':'ACTIVE',
            'episode_binding_sha256':'c'*64,'request_oid':'d'*40,'consumer_sha256':self.consumer,
            'activation_sha256':entitlement['activation_sha256'],'subject':copy.deepcopy(self.subject),
            'not_before_unix_ms':WALL-9,'expires_at_unix_ms':WALL+10000,
            **{k:copy.deepcopy(self.activation[k]) for k in ('thread_id','host','budget_policy','tokenizer')},
            **{k:self.selected[k] for k in ('issuer','source_owner','source_contract_sha256',
                'provider_selection_sha256','producer_sha256','owner_decision_locator')}}
        self.binding={'issuer':self.selected['issuer'],'grant_sha256':sha(OWNER.canonical(self.grant)),
            'producer_sha256':self.selected['producer_sha256'],'semantic_contract_sha256':'b'*64,
            'host':copy.deepcopy(self.host),'budget_policy':copy.deepcopy(self.policy),
            'tokenizer':copy.deepcopy(self.tokenizer),'subject':copy.deepcopy(self.subject),
            'source_bytes':100000,'source_tokens':30000,'thread_id':'constructed-thread','turn_id':'constructed-turn',
            'activation_sha256':entitlement['activation_sha256'],'channel':'app-server'}
        self.state=self.complete_state()
        obs=NATIVE._RotationInputLease(self.state).observation
        self.source={'schema':'implementaudit.native-rotation-source.v5','phase':'READY',
            'binding':copy.deepcopy(self.binding),'observed_monotonic_ns':obs['first_mono_ns'],
            **{k:copy.deepcopy(obs[k]) for k in ('exact_usage','reported_window','cutoff_revision',
                'terminal_receipt','context_health_bp','authority_ceiling','health_semantics')},
            'reservation_id':'e'*32,'producer_process':dict(self.processes[41]),'host_process':dict(self.processes[42]),
            'cancellation':{'schema':'implementaudit.native-cancellation.v1','producer_process':dict(self.processes[41]),
                            'event_handle':99,'reservation_id':'e'*32},
            'episode_binding_sha256':self.grant['episode_binding_sha256'],
            **{k:self.selected[k] for k in ('source_owner','source_contract_sha256','provider_selection_sha256')},
            'preparation':{'registration_oid':'f'*40,'request_oid':'d'*40,'executor':dict(self.processes[os.getpid()]),
                'consumer_sha256':self.consumer,'prepared_wall_ms':WALL-10,'prepared_monotonic_ns':MONO-10_000_000,
                'observation_after_wall_ms':WALL-9,'observation_after_monotonic_ns':MONO-9_000_000,
                'previous_response_id':None}}

    def close_image(self):
        pin=OWNER._NATIVE_INPUT_BINARY_PIN_V1
        if pin is not None:
            pin.close()
        OWNER._NATIVE_INPUT_BINARY_PIN_V1=None

    def complete_state(self):
        state=NATIVE.WindowStateV2(self.binding)
        for event,offset in [(exact_message(self.binding),-3),(window_message(self.binding),-2),(terminal_message(self.binding),-1)]:
            state.observe(event,received_at_unix_ms=WALL+offset,received_monotonic_ns=MONO+offset*1_000_000)
        return state

    def record(self,name,call,*,refusal=None,required_calls=()):
        reason=None;result=None;outcome='PASS'
        with actual_trace() as trace:
            try:
                result=call()
            except PRODUCT_REFUSALS as exc:
                reason=str(exc)
                if refusal is None or (refusal is not True and refusal not in reason):
                    outcome='UNEXPECTED_REFUSAL'
                else:
                    outcome='EXPECTED_REFUSAL'
            except BaseException as exc:
                RECORDS.append({'test':self.id(),'case':name,'outcome':'ERROR','error_type':type(exc).__name__,
                                'reason':str(exc),'actual_calls':trace})
                raise
        missing=sorted(set(required_calls)-set(trace))
        if reason is None and refusal is not None:
            outcome='UNEXPECTED_ACCEPTANCE'
        row={'test':self.id(),'case':name,'outcome':outcome,'reason':reason,'actual_calls':trace,
             'missing_required_calls':missing,'returned':result if isinstance(result,(str,int,float,bool,list,tuple,dict)) or result is None else type(result).__name__}
        RECORDS.append(row)
        self.assertIn(outcome,('PASS','EXPECTED_REFUSAL'),row)
        self.assertFalse(missing,row)
        return row

    def receive(self,source=None,grant=None,*,claimed=False):
        return OWNER._validate_native_revision_v1(self.context,self.source if source is None else source,
            self.grant if grant is None else grant,NATIVE,claimed=claimed)


@unittest.skipUnless(POSIX_DESCRIPTOR_SCOPE,POSIX_SKIP_REASON)
class ActualV5Receiver(ConstructedCase):
    REQUIRED=('_validate_native_revision_v1','_native_selection_v1','_private_native_input_selection_v1',
        '_held_window_activation_v2','_verify_selected_release_v2','_match_window_activation_v2',
        '_require_window_entitlement_v2','_window_entitlement_v2','_native_preparation_source_v1',
        '_restore_window_state_v2','validate_window_shape_v2','verify_frozen_codex_window_v2',
        'recheck_window_v2','verify_window_cutoff_v2','_hold_native_input_image_v1','native_held_image_sha256_v1')

    def test_positive_READY_and_CLAIMED_traverse_actual_v5_owner(self):
        self.assertEqual(self.source['context_health_bp'],2500)
        self.record('READY',self.receive,required_calls=self.REQUIRED)
        self.assertIsNotNone(OWNER._NATIVE_INPUT_BINARY_PIN_V1)
        source=copy.deepcopy(self.source)
        source.update(phase='CLAIMED',executor=dict(self.processes[os.getpid()]),transaction_id='1'*32,ready_oid='2'*40)
        self.record('CLAIMED',lambda:self.receive(source,claimed=True),required_calls=self.REQUIRED[:-1])

    def test_current_window_wall_boundaries_use_actual_v5_branch(self):
        for delta in (-1,0,1,60000):
            source=copy.deepcopy(self.source)
            source['reported_window']['received_at_unix_ms']=WALL+delta
            source['terminal_receipt']['wall']=WALL+max(0,delta)
            with self.subTest(delta=delta):
                self.record('window_wall_'+str(delta),lambda:self.receive(source),
                    refusal=None if delta<=0 else 'FROZEN_NATIVE_WINDOW_MISMATCH',
                    required_calls=('_restore_window_state_v2','verify_frozen_codex_window_v2'))

    def test_stale_future_and_reordered_clocks_refuse(self):
        for kind in ('stale-raw-wall','future-raw-wall','stale-raw-mono','future-raw-mono',
                     'future-window-mono','window-mono-before-raw','window-wall-before-raw',
                     'future-terminal-wall','future-terminal-mono','terminal-mono-before-window'):
            source=copy.deepcopy(self.source)
            if kind=='stale-raw-wall':source['exact_usage']['received_at_unix_ms']=WALL-30001
            elif kind=='future-raw-wall':source['exact_usage']['received_at_unix_ms']=WALL+1
            elif kind=='stale-raw-mono':source['observed_monotonic_ns']=MONO-30_000_000_001
            elif kind=='future-raw-mono':source['observed_monotonic_ns']=MONO+1
            elif kind=='future-window-mono':source['reported_window']['received_monotonic_ns']=MONO+1
            elif kind=='window-mono-before-raw':source['reported_window']['received_monotonic_ns']=MONO-4_000_000
            elif kind=='window-wall-before-raw':source['reported_window']['received_at_unix_ms']=WALL-4
            elif kind=='future-terminal-wall':source['terminal_receipt']['wall']=WALL+1
            elif kind=='future-terminal-mono':source['terminal_receipt']['monotonic_ns']=MONO+1
            else:source['terminal_receipt']['monotonic_ns']=MONO-4_000_000
            with self.subTest(kind=kind):
                self.record(kind,lambda:self.receive(source),refusal=True,
                            required_calls=('_validate_native_revision_v1','_native_preparation_source_v1'))

    def test_terminal_revision_identity_and_health_are_recomputed(self):
        for kind in ('missing-terminal','foreign-terminal-thread','foreign-terminal-turn','same-window-terminal-revision',
                     'cutoff-not-terminal','reported-used','reported-last','health','health-semantics','authority-ceiling'):
            source=copy.deepcopy(self.source)
            if kind=='missing-terminal':source.pop('terminal_receipt')
            elif kind=='foreign-terminal-thread':source['terminal_receipt']['thread']='foreign'
            elif kind=='foreign-terminal-turn':source['terminal_receipt']['turn']='foreign'
            elif kind=='same-window-terminal-revision':source['terminal_receipt']['revision']=source['reported_window']['stream_revision']
            elif kind=='cutoff-not-terminal':source['cutoff_revision']+=1
            elif kind=='reported-used':source['reported_window']['reported_used']-=1
            elif kind=='reported-last':source['reported_window']['last']['cacheWriteInputTokens']=1
            elif kind=='health':source['context_health_bp']-=1
            elif kind=='health-semantics':source['health_semantics']='CONFIGURED_HEADROOM'
            else:source['authority_ceiling']='CURRENTNESS'
            with self.subTest(kind=kind):
                self.record(kind,lambda:self.receive(source),refusal=True,
                            required_calls=('_validate_native_revision_v1',))

    def test_request_grant_preparation_and_source_substitutions_refuse(self):
        for kind in ('grant-request','grant-activation','grant-consumer','grant-issuer','grant-revoked','grant-future',
                     'grant-expired','grant-extended','preparation-request','previous-response','not-after-request',
                     'source-provider','source-owner','source-episode','source-phase','source-extra','foreign-host-process'):
            source,grant=copy.deepcopy((self.source,self.grant))
            if kind=='grant-request':grant['request_oid']='a'*40
            elif kind=='grant-activation':grant['activation_sha256']='0'*64
            elif kind=='grant-consumer':grant['consumer_sha256']='0'*64
            elif kind=='grant-issuer':grant['issuer']='FOREIGN'
            elif kind=='grant-revoked':grant['status']='REVOKED'
            elif kind=='grant-future':grant['not_before_unix_ms']=WALL+1
            elif kind=='grant-expired':grant['expires_at_unix_ms']=WALL-1
            elif kind=='grant-extended':grant['expires_at_unix_ms']=grant['not_before_unix_ms']+30001
            elif kind=='preparation-request':source['preparation']['request_oid']='a'*40
            elif kind=='previous-response':source['preparation']['previous_response_id']=source['exact_usage']['response_id']
            elif kind=='not-after-request':source['preparation']['observation_after_wall_ms']=source['exact_usage']['received_at_unix_ms']
            elif kind=='source-provider':source['provider_selection_sha256']='0'*64
            elif kind=='source-owner':source['source_owner']='FOREIGN'
            elif kind=='source-episode':source['episode_binding_sha256']='0'*64
            elif kind=='source-phase':source['phase']='CLOSED'
            elif kind=='source-extra':source['trusted']=True
            else:source['host_process']['creation_filetime']+=1
            source['binding']['grant_sha256']=sha(OWNER.canonical(grant))
            with self.subTest(kind=kind):
                self.record(kind,lambda:self.receive(source,grant),refusal=True,
                            required_calls=('_validate_native_revision_v1',))

    def test_cross_version_sources_and_absent_selection_refuse(self):
        for schema in ('v3','v4'):
            source=dict(self.source,schema='implementaudit.native-rotation-source.'+schema)
            self.record('window-owner-with-'+schema,lambda:self.receive(source),
                        refusal='native window provider downgrade or cross-version source')
        self.selected['source_owner']='constructed-legacy-owner'
        self.record('legacy-owner-with-v5',self.receive,refusal='native window provider downgrade or cross-version source')
        self.selected['source_owner']='codex-owned-stdio-window-v2'
        with mock.patch.object(OWNER,'_NATIVE_PRIVATE_PROFILE_V1',None):
            self.record('no-selected-owner',self.receive,refusal='NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')

    def test_actual_held_activation_and_entitlement_require_exact_bytes(self):
        original=OWNER._NATIVE_PRIVATE_PROFILE_V1
        with mock.patch.object(OWNER,'_NATIVE_PRIVATE_PROFILE_V1',(self.tmp,self.selected,self.held[:3])):
            self.record('missing-issuer-decision',self.receive,refusal='window source lacks held issuer decision',
                        required_calls=('_require_window_entitlement_v2',))
        # Keep the held bytes unchanged, mutate only the selected identity so
        # the actual selected-byte comparison supplies the refusal.
        self.selected['owner_decision_locator']='sha256:'+'0'*64
        self.record('unselected-issuer-decision',self.receive,refusal='window issuer decision is not selected',
                    required_calls=('_window_entitlement_v2',))
        self.selected['owner_decision_locator']=self.grant['owner_decision_locator']
        source=copy.deepcopy(self.source);source['binding']['activation_sha256']='0'*64
        self.record('binding-activation-drift',lambda:self.receive(source),refusal='native window differs from held activation',
                    required_calls=('_match_window_activation_v2',))
        self.selected['provider_selection_sha256']='0'*64
        self.record('held-provider-drift',self.receive,refusal='native window provider changed',
                    required_calls=('_held_window_activation_v2',))
        self.selected['provider_selection_sha256']=self.source['provider_selection_sha256']
        self.assertEqual(OWNER._NATIVE_PRIVATE_PROFILE_V1,original)

    def test_claimed_executor_transaction_and_ready_binding_refuse(self):
        for kind in ('executor','transaction','ready'):
            source=copy.deepcopy(self.source)
            source.update(phase='CLAIMED',executor=dict(self.processes[os.getpid()]),transaction_id='1'*32,ready_oid='2'*40)
            if kind=='executor':source['executor']['creation_filetime']+=1
            elif kind=='transaction':source['transaction_id']='invalid'
            else:source['ready_oid']='invalid'
            self.record('claimed-'+kind,lambda:self.receive(source,claimed=True),
                        refusal='native input consumption belongs to a different or interrupted executor',
                        required_calls=('_restore_window_state_v2','_hold_native_input_image_v1'))


@unittest.skipUnless(POSIX_DESCRIPTOR_SCOPE, POSIX_SKIP_REASON)
class ActualWindowSourceBoundary(ConstructedCase):
    """Real issuer/reservation/receiver with constructed custody and no native IO.

    Reuse held provider, release and entitlement bytes. Request storage and
    independent measurement are explicit seams; no token measurement, real
    grant, process, canonical mutation or publication is established here.
    """
    producer_template = PROSPECTIVE_SOURCE

    def setUp(self):
        super().setUp()
        self.prospective = load('constructed_window_source_boundary', PROSPECTIVE_SOURCE)
        self.episode = dict(binding_digest='sha256:' + 'c' * 64,
                            host_and_scope={'host_session_id': self.binding['thread_id']})
        self.runtime = (dict(self.provider, profile_id=self.prospective.WINDOW_PROFILE_V2,
                             root_source=str(self.tmp / 'constructed-rollout.jsonl')),)
        self.stack.enter_context(mock.patch.object(self.prospective, 'OWNED_STDIO_SELECTION_PIN',
            {'sha256': self.selected['provider_selection_sha256']}))
        self.stack.enter_context(mock.patch.object(self.prospective, '_np_selection', return_value=self.runtime[0]))
        self.stack.enter_context(mock.patch.object(self.prospective, '_np_episode',
            side_effect=lambda *a: copy.deepcopy(self.episode)))
        self.stack.enter_context(mock.patch.object(OWNER.projection_helper(), 'native_inputs_module_v1', return_value=NATIVE))
        # Construct valid relative release/process times, never OS identities.
        release_ticks = (WALL - 10000) * 10000 + 116444736000000000
        for pid, identity in self.processes.items():
            identity['creation_filetime'] = release_ticks + (100 if pid == 42 else -100)
        self.process = object.__new__(subprocess.Popen)
        self.process._child_created = False
        self.process.stdin, self.process.stdout = io.BytesIO(), io.BytesIO()
        self.process.poll = lambda: None
        self.process.pid = 42
        self.process.args = [str(self.image), '--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps',
                             '-c', 'notify=[]', 'app-server', '--strict-config', '--listen', 'stdio://']
        self.stack.callback(self.process.stdin.close)
        self.stack.callback(self.process.stdout.close)
        self.spawn = self.stack.enter_context(mock.patch.object(subprocess.Popen, '__init__',
            side_effect=AssertionError('constructed source boundary must not start a process')))
        descriptor = dict(schema='implementaudit.native-cancellation.v1',
            producer_process=dict(self.processes[os.getpid()]), event_handle=99, reservation_id='e' * 32)
        self.signal = types.SimpleNamespace(descriptor=descriptor, handle=99,
            check=mock.Mock(), signal=mock.Mock(), close=mock.Mock())
        wait = OWNER._NATIVE_PREPARATION_WAIT_MS
        registration = dict(schema=OWNER._NATIVE_PREPARATION_SCHEMA_V1, phase='REGISTERED',
            reservation_id='e' * 32, selection=copy.deepcopy(self.selected), consumer_sha256=self.consumer,
            producer_process=dict(self.processes[os.getpid()]), host_process=dict(self.processes[42]),
            cancellation=descriptor, created_wall_ms=WALL-20, created_monotonic_ns=MONO-20000000,
            deadline_wall_ms=WALL-20+wait, deadline_monotonic_ns=MONO-20000000+wait*1000000,
            prior_grant_oid=None, previous_response_id=None)
        self.request = dict(registration, phase='REQUESTED', registration_oid='f' * 40,
            executor=dict(self.processes[os.getpid()]), subject=copy.deepcopy(self.subject),
            source_bytes=self.binding['source_bytes'], source_tokens=self.binding['source_tokens'],
            prepared_wall_ms=WALL-10, prepared_monotonic_ns=MONO-10000000)
        self.preparation = object.__new__(OWNER.NativeInputPreparationV1)
        self.preparation.__dict__.update(context=self.context, selected=copy.deepcopy(self.selected),
            producer=dict(self.processes[os.getpid()]), host=dict(self.processes[42]), cancellation=self.signal,
            reservation_id='e' * 32, registration=registration, registration_oid='f' * 40,
            request=self.request, request_oid='d' * 40, accepted_at=(WALL-9, MONO-9000000),
            _closed=False, _bound=False, _bound_source=None, _owned_observation=True,
            _window_attempted=False, _window_issued=None, _lock=threading.RLock())
        self.arm_loop = types.SimpleNamespace(_state_lock=threading.RLock(),
            ledger=types.SimpleNamespace(_lock=threading.RLock()),
            verify_selected_window_v2=mock.Mock(), arm_next_rotation_observation_v1=mock.Mock())
        self.producer = types.SimpleNamespace(source_owner=self.prospective, claim=OWNER,
            process=self.process, loop=self.arm_loop, check=mock.Mock())
        self.arm_loop._live_producer = self.producer
        self.preparation._producer = self.producer
        self.stack.enter_context(mock.patch.object(OWNER, '_NATIVE_PREPARATION_PRODUCER_V1', self.preparation))
        refs = OWNER.native_input_revision_refs_v1(self.context)
        self.heads = self.stack.enter_context(mock.patch.object(OWNER, '_native_preparation_heads_v1',
            return_value={refs['source']: self.preparation.request_oid, refs['grant']: None}))
        self.stack.enter_context(mock.patch.object(OWNER, '_native_preparation_read_v1',
            side_effect=lambda *a: copy.deepcopy(self.request)))
        self.measure = self.stack.enter_context(mock.patch.object(OWNER, '_measure_window_request_v2'))

    def arm_source(self):
        params = dict(threadId=self.binding['thread_id'], model=self.host['model'], input=[])
        with mock.patch.object(time, 'time_ns', return_value=(WALL-5)*1000000), \
                mock.patch.object(time, 'monotonic_ns', return_value=MONO-5000000):
            self.prospective.arm_next_prepared_rotation_input_v1(
                self.runtime, self.producer, OWNER, self.preparation, params)
        nomination = self.arm_loop.arm_next_rotation_observation_v1.call_args.args[1]
        self.grant = OWNER.decode_json(self.preparation._window_issued)
        self.binding = dict(nomination, turn_id='constructed-turn')
        self.state = self.complete_state()
        return nomination

    def reserve(self, grant=None):
        return self.prospective.OwnedStdioRotationReservationV1(
            self.runtime, self.state, self.process, OWNER, self.context, self.grant if grant is None else grant)

    def test_actual_issuer_reservation_and_receiver_share_one_digest(self):
        def compose():
            self.arm_source()
            self.reservation = self.reserve()
            return {'canonical': self.reservation.episode_binding,
                    'grant': self.grant['episode_binding_sha256'],
                    'source': self.reservation.snapshot['episode_binding_sha256']}
        row = self.record('actual-source-issuer-reservation-receiver', compose, required_calls=(
            'arm_next_prepared_rotation_input_v1', '_canonical_episode_sha256_v1', '_issue_prepared_window_v2',
            '_window_entitlement_v2', 'check_publish', '_native_preparation_validate_v1',
            'native_rotation_parts_v1', '_source_parts', 'bind_native_preparation_v1',
            '_validate_native_revision_v1', '_restore_window_state_v2'))
        self.assertEqual(row['returned'], dict(canonical='sha256:'+'c'*64, grant='c'*64, source='c'*64))
        self.assertEqual(self.reservation.ready_outcome, 'NOT_ATTEMPTED')
        self.record('retained-canonical-currentness', self.reservation._check_source,
                    required_calls=('_check_source', '_validate_native_revision_v1'))
        self.measure.assert_called_once_with(self.context, self.request, self.held[1].path.with_name('cl100k_base.tiktoken'))
        with self.assertRaisesRegex(OWNER.RotationError, 'no unused selected window request'):
            self.arm_source()
        self.arm_loop.arm_next_rotation_observation_v1.assert_called_once()
        self.spawn.assert_not_called()

    def test_reservation_keeps_strict_canonical_and_issuer_bindings(self):
        self.arm_source()
        canonical = self.episode['binding_digest']
        for bad in (canonical[7:], 'SHA256:' + canonical[7:], 'sha256:' + 'A'*64, canonical + '\n'):
            with self.subTest(canonical=bad), mock.patch.dict(self.episode, binding_digest=bad):
                with self.assertRaisesRegex(ValueError, 'CANONICAL_EPISODE_DIGEST_REQUIRED'):
                    self.reserve()
                self.assertFalse(self.preparation._bound)
        for bad in (canonical, 'd'*64):
            with self.subTest(grant=bad):
                with self.assertRaisesRegex(ValueError, 'ROTATION_SOURCE_CODE_PROFILE_OR_ISSUER_EPISODE_DIFFERS'):
                    self.reserve(dict(self.grant, episode_binding_sha256=bad))
                self.assertFalse(self.preparation._bound)
        reservation = self.reserve()
        for bad in (canonical[7:], 'sha256:' + 'd'*64):
            with self.subTest(reread=bad), mock.patch.dict(self.episode, binding_digest=bad):
                with self.assertRaisesRegex(ValueError, 'ROTATION_CANONICAL_EPISODE_CHANGED'):
                    reservation._check_source()
        self.spawn.assert_not_called()

    def test_receiver_keeps_hex_only_and_exact_grant_source_agreement(self):
        self.arm_source()
        reservation = self.reserve()
        for case in ('tagged-both', 'foreign-grant', 'foreign-source'):
            source, grant = copy.deepcopy((reservation.snapshot, self.grant))
            if case == 'tagged-both':
                source['episode_binding_sha256'] = grant['episode_binding_sha256'] = self.episode['binding_digest']
            elif case == 'foreign-grant': grant['episode_binding_sha256'] = 'd'*64
            else: source['episode_binding_sha256'] = 'd'*64
            source['binding']['grant_sha256'] = sha(OWNER.canonical(grant))
            self.record(case, lambda: OWNER._validate_native_revision_v1(self.context, source, grant, NATIVE),
                refusal='actual native source, issuer grant, semantics, or consumer code differ',
                required_calls=('_validate_native_revision_v1',))
        self.spawn.assert_not_called()

    def test_actual_issuer_keeps_independent_entitlement_and_request_vetoes(self):
        for case in ('missing-entitlement', 'changed-request'):
            with self.subTest(case=case), mock.patch.object(self.preparation, '_window_attempted', False):
                if case == 'missing-entitlement':
                    seam = mock.patch.object(OWNER, '_NATIVE_PRIVATE_PROFILE_V1', (self.tmp, self.selected, self.held[:3]))
                    reason = 'window issuance requires independent operator entitlement'
                else:
                    seam = mock.patch.object(self.heads, 'return_value', {})
                    reason = 'native preparation request changed before READY'
                with seam, self.assertRaisesRegex(OWNER.RotationError, reason):
                    self.arm_source()
                self.assertIsNone(self.preparation._window_issued)
        self.measure.assert_not_called()
        self.arm_loop.arm_next_rotation_observation_v1.assert_not_called()
        self.spawn.assert_not_called()

    def test_inert_image_and_crossed_dialect_cannot_claim_historical_launch(self):
        selected = dict(self.runtime[0], schema='implementaudit.codex-owned-stdio-provider-selection.v2',
                        cli_version='0.174.0', native_version='codex-cli 0.174.0')
        selected.pop('native_compatibility')
        with self.assertRaisesRegex(ValueError, 'OBSERVATION_0174_RELEASE_IMAGE_REQUIRED'):
            self.prospective.owned_stdio_launch_argv_v1(selected)
        selected['profile_id'] = self.prospective.OWNED_STDIO_PROFILE
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_UNSUPPORTED_CURRENT_ROUTE'):
            self.prospective.owned_stdio_launch_argv_v1(selected)
        self.spawn.assert_not_called()

    def test_shared_legacy_profile_reaches_existing_reservation_boundary(self):
        legacy = load('constructed_window_legacy_binding',
                      ROOT/'fixtures/canonical-state-rotation/native_input_adapter_test.py')
        state = NATIVE.NativeInputState(legacy.binding())
        self.episode['host_and_scope']['host_session_id'] = state._binding['thread_id']
        selected = dict(self.runtime[0], profile_id=self.prospective.OWNED_STDIO_PROFILE,
                        schema='implementaudit.codex-owned-stdio-provider-selection.v1',
                        cli_version='0.153.4', native_version='codex-cli 0.153.4')
        selected.pop('native_compatibility')
        self.process.args = [str(self.image), 'app-server', '--listen', 'stdio://']
        grant = {'episode_binding_sha256': self.episode['binding_digest'][7:]}
        with mock.patch.dict(self.selected, source_owner='codex-owned-stdio-canonical-episode-public-source-v1'), \
                mock.patch.object(OWNER, 'native_rotation_parts_v1',
                    side_effect=LookupError('existing legacy reservation boundary')) as parts:
            with self.assertRaisesRegex(LookupError, 'existing legacy reservation boundary'):
                self.prospective.OwnedStdioRotationReservationV1(
                    (selected,), state, self.process, OWNER, self.context, grant)
            parts.assert_called_once_with(self.context, state, grant)
            parts.reset_mock()
            with mock.patch.dict(self.episode, binding_digest=grant['episode_binding_sha256']):
                with self.assertRaisesRegex(ValueError, 'CANONICAL_EPISODE_DIGEST_REQUIRED'):
                    self.prospective.OwnedStdioRotationReservationV1(
                        (selected,), state, self.process, OWNER, self.context, grant)
            parts.assert_not_called()
        self.spawn.assert_not_called()


class PureWindowCase(ConstructedCase):
    """Construct only parser/state inputs; no held profile or claim-owner call."""
    def setUp(self):
        self.stack=contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(mock.patch.object(time,'time_ns',return_value=WALL*1_000_000))
        self.stack.enter_context(mock.patch.object(time,'time',return_value=WALL/1000))
        self.stack.enter_context(mock.patch.object(time,'monotonic_ns',return_value=MONO))
        self.binding={
            'issuer':'EXPLICIT-CONSTRUCTED-OWNER-NO-AUTHORITY',
            'grant_sha256':'c'*64,'producer_sha256':'d'*64,
            'semantic_contract_sha256':'b'*64,'activation_sha256':'e'*64,
            'host':{'name':'codex','version':'0.174.0','binary_sha256':'7'*64,
                    'effective_config_sha256':'8'*64,'model':'constructed-no-model-dispatch'},
            'budget_policy':{'id':'R2-NATIVE-REMAINING-WINDOW','maximum_age_ms':30000},
            'tokenizer':{'name':'CONSTRUCTED_NO_TOKENIZER_CALL','implementation':'fixture',
                         'version':'1','encoding_sha256':'a'*64},
            'subject':{'controller':'constructed-v5','claim_id':'1'*32,
                       'run_root_identity':'.IMPLEMENTAUDIT/runs/fixture-Ab12Cd',
                       'receipt_token':'refs/implementaudit/continuity-receipts/constructed-v5/G0001@'+'2'*40,
                       'state_sha256':'3'*64,'roadmap_sha256':'4'*64},
            'source_bytes':100000,'source_tokens':30000,
            'thread_id':'constructed-thread','turn_id':'constructed-turn','channel':'app-server'}
        self.grant={'not_before_unix_ms':WALL-9,'expires_at_unix_ms':WALL+10000}


class StructuralWindowProfile(PureWindowCase):
    def test_positive_host_channel_pairs_are_only_structural(self):
        self.record('codex-app-server',lambda:NATIVE.validate_window_shape_v2(self.binding))
        binding=copy.deepcopy(self.binding);binding['host']['name']='claude';binding['channel']='protected-stream-json'
        self.record('claude-protected-stream-json',lambda:NATIVE.validate_window_shape_v2(binding))

    def test_closed_bindings_host_policy_subject_and_source_shapes_refuse(self):
        kinds=('missing-field','extra-authority','boolean-bytes','negative-tokens','future-policy','boolean-age',
               'overlong-age','wrong-policy','configured-budget','host-channel','unknown-host','canary-binary',
               'canary-model','prerelease-version','foreign-controller-receipt','malformed-claim','wrong-state-hash',
               'missing-tokenizer','boolean-hash','unknown-subject')
        for kind in kinds:
            binding=copy.deepcopy(self.binding)
            if kind=='missing-field':binding.pop('activation_sha256')
            elif kind=='extra-authority':binding['trusted']=True
            elif kind=='boolean-bytes':binding['source_bytes']=True
            elif kind=='negative-tokens':binding['source_tokens']=-1
            elif kind=='future-policy':binding['budget_policy']['future']=1
            elif kind=='boolean-age':binding['budget_policy']['maximum_age_ms']=True
            elif kind=='overlong-age':binding['budget_policy']['maximum_age_ms']=30001
            elif kind=='wrong-policy':binding['budget_policy']['id']='CONFIGURED_HEADROOM'
            elif kind=='configured-budget':binding['budget_policy']['configured_usable_tokens']=100
            elif kind=='host-channel':binding['channel']='protected-stream-json'
            elif kind=='unknown-host':binding['host']['name']='unknown'
            elif kind=='canary-binary':binding['host']['binary_sha256']=NATIVE.FRESH_CANARY_BINARY_SHA256
            elif kind=='canary-model':binding['host']['model']='dg18-emulated-model'
            elif kind=='prerelease-version':binding['host']['version']='0.174.0-alpha'
            elif kind=='foreign-controller-receipt':binding['subject']['controller']='foreign'
            elif kind=='malformed-claim':binding['subject']['claim_id']='claim'
            elif kind=='wrong-state-hash':binding['subject']['state_sha256']='bad'
            elif kind=='missing-tokenizer':binding['tokenizer'].pop('encoding_sha256')
            elif kind=='boolean-hash':binding['grant_sha256']=True
            else:binding['subject']['extra']='unknown'
            self.record(kind,lambda:NATIVE.validate_window_shape_v2(binding),refusal=True,
                        required_calls=('validate_window_shape_v2',))


class CurrentWindowStateRefusals(PureWindowCase):
    def test_missing_foreign_duplicate_and_postterminal_records_refuse(self):
        for kind in ('window-before-raw','terminal-before-window','foreign-thread','foreign-turn','duplicate-raw',
                     'duplicate-window','postterminal-raw','postterminal-account','future-receipt','reordered-receipt'):
            state=NATIVE.WindowStateV2(self.binding)
            raw,window,terminal=exact_message(self.binding),window_message(self.binding),terminal_message(self.binding)
            def observe(event,offset):
                state.observe(event,received_at_unix_ms=WALL+offset,received_monotonic_ns=MONO+offset*1_000_000)
            def invoke():
                if kind=='window-before-raw':return observe(window,-2)
                if kind=='foreign-thread':raw['params']['threadId']='foreign'
                if kind=='foreign-turn':raw['params']['turnId']='foreign'
                observe(raw,1 if kind=='future-receipt' else -3)
                if kind=='terminal-before-window':return observe(terminal,-1)
                if kind=='duplicate-raw':return observe(raw,-2)
                observe(window,-4 if kind=='reordered-receipt' else -2)
                if kind=='duplicate-window':return observe(window,-1)
                observe(terminal,-1)
                if kind=='postterminal-raw':return observe(raw,0)
                if kind=='postterminal-account':return observe({'method':'account/rateLimits/updated','params':{'rateLimits':{}}},0)
            self.record(kind,invoke,refusal=True,required_calls=('observe',))
            self.assertIsNotNone(state._problem)

    def test_invalidated_disconnected_withdrawn_and_changed_state_cannot_recheck(self):
        for kind in ('invalidated','disconnected','withdrawn','revision','changed-subject','changed-count'):
            state=self.complete_state();observation=NATIVE._RotationInputLease(state).observation
            if kind=='invalidated':state.invalidate('constructed superseding context')
            elif kind=='disconnected':state.disconnect()
            elif kind=='withdrawn':state.withdraw_admission()
            elif kind=='revision':state._revision+=1
            elif kind=='changed-subject':observation['subject']['state_sha256']='0'*64
            else:observation['source_tokens']+=1
            def invoke():
                with state._signal_lock:
                    return NATIVE.recheck_window_v2(state,observation,self.grant['not_before_unix_ms'],self.grant['expires_at_unix_ms'])
            self.record(kind,invoke,refusal=True,required_calls=('recheck_window_v2',))


class SchemaInputCompatibility(PureWindowCase):
    def test_explicit_zero_at_2500_and_raw_omission_keep_strict_last(self):
        for raw_omitted in (False,True):
            parsed=NATIVE.parse_exact_usage_v1(exact_message(self.binding,omit_cache_write=raw_omitted),
                self.binding['thread_id'],self.binding['turn_id'],WALL-3,1)
            update=window_message(self.binding)['params']['tokenUsage']
            row=self.record('raw-omitted-'+str(raw_omitted)+'-last-explicit-zero',
                lambda:NATIVE.codex_window_v2(parsed['usage'],update),required_calls=('codex_window_v2',))
            self.assertEqual(row['returned'],(100,75,2500))
        for kind in ('omitted','mismatch','bool','missing-total'):
            parsed=NATIVE.parse_exact_usage_v1(exact_message(self.binding),self.binding['thread_id'],self.binding['turn_id'],WALL-3,1)
            update=window_message(self.binding)['params']['tokenUsage']
            if kind=='omitted':update['last'].pop('cacheWriteInputTokens')
            elif kind=='mismatch':update['last']['cacheWriteInputTokens']=2
            elif kind=='bool':update['last']['cacheWriteInputTokens']=False
            else:update['last'].pop('totalTokens')
            self.record('strict-last-'+kind,lambda:NATIVE.codex_window_v2(parsed['usage'],update),
                        refusal='NATIVE_CODEX_LAST_MISMATCH',required_calls=('codex_window_v2',))


if __name__=='__main__':
    arguments=argparse.ArgumentParser(add_help=False)
    arguments.add_argument('--evidence-json',type=Path,help='Optional full constructed outcome/trace output; no source override')
    options,remaining=arguments.parse_known_args()
    program=unittest.main(argv=[sys.argv[0],*remaining],verbosity=2,exit=False)
    source_after=[]
    for row in MANIFEST['paths']:
        path=ROOT/row['path'];raw=path.read_bytes()
        mode='100755' if path.stat().st_mode&0o111 else '100644'
        source_after.append({'path':row['path'],'bytes':len(raw),'sha256':sha(raw),'mode':mode,
            'unchanged':sha(raw)==row['sha256'] and len(raw)==row['bytes'] and mode==row['mode']})
    image_custody_observed=any(row['outcome']=='PASS'
        and {'_hold_native_input_image_v1','native_held_image_sha256_v1'}<=set(row['actual_calls'])
        for row in RECORDS)
    result={'schema':'dg18.constructed-current-v5-controls.v1',
        'scope':'Constructed portable actual-owner controls only; no selected issuer, native process, model, provider, grant or publication authority.',
        'source_manifest':MANIFEST,'source_manifest_sha256':sha(canonical(MANIFEST)),
        'fixture_sha256':sha(Path(__file__).read_bytes()),'tests_run':program.result.testsRun,
        'failures':len(program.result.failures),'errors':len(program.result.errors),'skipped':len(program.result.skipped),
        'skipped_tests':[{'test':case.id(),'reason':reason} for case,reason in program.result.skipped],
        'platform_scope':{'os_name':os.name,'supported_posix_descriptors':POSIX_DESCRIPTOR_SCOPE,
            'claim_custody_owner_loaded':OWNER is not None,'windows_native_custody_qualified':False},
        'controls':RECORDS,'source_after':source_after,'effect_attempts':EFFECT_ATTEMPTS,
        'synthetic_seams':['Private held-profile tuple with constructed provider/release/issuer bytes',
            'native_process_identity_v1 returns constructed identities','wall and monotonic clock'],
        'actual_image_hash_and_file_custody':image_custody_observed,
        'success':program.result.wasSuccessful() and not EFFECT_ATTEMPTS and all(x['unchanged'] for x in source_after)}
    if options.evidence_json is not None:
        options.evidence_json.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'tests_run':result['tests_run'],'controls':len(RECORDS),
        'pass':sum(r['outcome']=='PASS' for r in RECORDS),'expected_refusals':sum(r['outcome']=='EXPECTED_REFUSAL' for r in RECORDS),
        'failures':result['failures'],'errors':result['errors'],'skipped':result['skipped'],
        'skipped_tests':result['skipped_tests'],'platform_scope':result['platform_scope'],
        'actual_image_hash_and_file_custody':image_custody_observed,
        'effect_attempts':EFFECT_ATTEMPTS,'success':result['success'],
        'source_sha256':{row['path']:row['sha256'] for row in MANIFEST['paths']},
        'outcomes':[{key:row[key] for key in ('test','case','outcome','reason')} for row in RECORDS]},sort_keys=True))
    _WORK_DIRECTORY.cleanup()
    raise SystemExit(0 if result['success'] else 1)
