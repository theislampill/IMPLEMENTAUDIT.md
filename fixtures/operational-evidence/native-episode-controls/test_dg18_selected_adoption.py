#!/usr/bin/env python3
"""Exact selected-adoption receiver controls; no governor or native award.

The actual CAP module, CSO selector/template normalization, closed JSON, file
bytes and opening/closing source checks run. Existing fixture source placement
is reused. Canonical subject and independent prestart issuer are constructed
nominations; POSIX held-file custody is the explicit substitute for Windows
handle custody. No effect gate is replaced, and every effect remains refused
without the missing admitted non-Codex transcript/census profile.
"""
from __future__ import annotations
import argparse,contextlib,copy,hashlib,importlib.util,json,os,pickle,resource,sys,tempfile,threading,time,unittest
from pathlib import Path
sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root',type=Path,required=True)
parser.add_argument('--pending-source',type=Path,required=True)
parser.add_argument('--source-owner',type=Path,required=True)
parser.add_argument('--json-out',type=Path,required=True)
ARGS,REST=parser.parse_known_args();ROOT=ARGS.repo_root.resolve()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):
    path=Path(path).resolve();raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}

SUPPORT_PATH=ROOT/'fixtures/operational-evidence/native-episode-controls/native_test_support.py'
SUPPORT=load('_dg18_adoption_existing_support',SUPPORT_PATH)
SOURCES=[pin(path) for path in (ARGS.pending_source,ARGS.source_owner,Path(__file__),SUPPORT_PATH)]
ACTUAL=[]

class PosixHeldCustody:
    """Explicit constructed POSIX custody; not a Windows API qualification."""
    @staticmethod
    @contextlib.contextmanager
    def held_file(path,*,allow_append=True):
        if allow_append:raise AssertionError('adoption must hold immutable bytes')
        path=Path(path);before=path.lstat()
        if path.resolve(strict=True)!=path or before.st_nlink!=1:raise ValueError('ordinary physical fixture required')
        with path.open('rb') as stream:
            opened=os.fstat(stream.fileno())
            if (opened.st_dev,opened.st_ino)!=(before.st_dev,before.st_ino):raise ValueError('opening identity differs')
            yield stream
            after=path.lstat()
            if (after.st_dev,after.st_ino)!=(before.st_dev,before.st_ino):raise ValueError('closing identity differs')

class SelectedAdoption(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='dg18-selected-adoption-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);SUPPORT.configure(ROOT,self.root)
        _,self.scripts=SUPPORT.canonical_unbound_fixture(self.root/'product')
        (self.scripts/'route-transaction.py').write_bytes(SUPPORT.bounded_bytes(SUPPORT.source_path('route-transaction.py')))
        self.cap_path=self.scripts/'compaction-audit-pending.py'
        self.cap_path.write_bytes(ARGS.pending_source.read_bytes())
        self.source_path=self.scripts/'compaction-source-owner-codex-app.py'
        self.template=ARGS.source_owner.read_bytes();self.source_path.write_bytes(self.template)
        self.P=load('_actual_adoption_cap_'+self._testMethodName,self.cap_path)
        self.repo=self.root/'repo';self.repo.mkdir();self.run=self.repo/'runs'/'fixture';self.run.mkdir(parents=True)
        self.home=self.root/'codex-home';(self.home/'sessions').mkdir(parents=True)
        self.session='11111111-1111-1111-1111-111111111111'
        self.rollout=self.home/'sessions'/('rollout-'+self.session+'.jsonl');self.rollout.write_bytes(b'{}\n')
        self.capture=self.root/'capture.json';self.capture.write_bytes(b'{}\n')
        self.claim_path=self.root/'claim-run-rotation.py';self.claim_path.write_bytes(b'# constructed selected companion; not executed\n')
        self.binary=self.root/'constructed-codex-image';self.binary.write_bytes(b'NO NATIVE IMAGE\n')
        self.selection_path=self.root/'selection.json';self.decision=self.root/'dg18-owner-decision.json'
        self.canonical_owner={'repo':self.repo,'controller':'fixture-controller','claim_id':'a'*32,
            'run_root_identity':'runs/fixture','run_root':self.run}
        self.selected={'schema':'implementaudit.codex-owned-stdio-provider-selection.v2',
            'profile_id':'codex-app-server-stable-owned-stdio-window-v2','root_thread_id':self.session,
            'root_agent_path':'/root','root_source':str(self.rollout),'session_root':str(self.home/'sessions'),
            'cwd':str(self.repo),'cli_version':'0.174.0','native_version':'codex-cli 0.174.0',
            'native_executable':pin(self.binary),'codex_home':str(self.home),
            'runtime_helpers':{name:pin(self.scripts/name) for name in
                ('bounded_native_reader.py','bounded_source_owner.py','bounded_file_custody.py')},
            'episode_owner':{'module_pin':pin(self.capture),'repository':str(self.repo),'controller':'fixture-controller'},
            'pending_owner':{'store':str(self.root/'store'),'session_id':self.session,'owner_id':'constructed-store-owner'},
            'producer_capture_pin':pin(self.capture),'capture_producer_pin':pin(self.capture),
            'tool_evidence_contract':'EXACT_ORIGINAL_CUSTOM_EXEC_AND_COLLABORATION_V1',
            'window_activation':{'thread_id':self.session,'host':{'name':'codex','version':'0.174.0',
                'binary_sha256':pin(self.binary)['sha256']}},
            'rotation_input_owner':{},'producer_dependencies':{'claim-run-rotation.py':pin(self.claim_path)}}
        self.issuer='CONSTRUCTED_PRESTART_ISSUER_NO_OWNER_AUTHORITY'
        key='implementaudit/scripts/compaction-source-owner-codex-app.py'
        code=self.P.nonprotected_code_identity()
        source_binding={'source_owner_template_sha256':sha(self.template),
            'native_code_sha256':{k:v for k,v in code.items() if k!=key},'claim_source_pin':pin(self.claim_path)}
        now=time.time_ns()//1000000
        self.value={'schema':self.P._DG18_ADOPTION_SCHEMA_V1,'decision':'ADOPTED',
            'effect':'ADOPT_EXACT_STAGED_DG18_RULES_ONLY','issuer':self.issuer,
            'documents':copy.deepcopy(self.P._DG18_ADOPTION_DOCUMENTS_V1),
            'source_binding':source_binding,'subject':{'repository':str(self.repo),'controller':'fixture-controller',
                'claim_id':'a'*32,'run_root_identity':'runs/fixture','explicit_run_root':str(self.run)},
            'governor':{'host_id':'constructed-non-codex-host','host_session_id':'constructed-governor-session',
                'transcript_admissibility':'ADMITTED_FOR_IDENTIFIED_ROOT_SESSION_ONLY','record_profile':None},
            'rules':copy.deepcopy(self.P._DG18_ADOPTION_RULES_V1),
            'not_before_unix_ms':now-1000,'expires_unix_ms':now+60000}
        self.bind(self.value)

    def bind(self,value,*,raw=None):
        self.decision.write_bytes(self.P.canonical(value) if raw is None else raw)
        self.selected['dg18_maintenance_adoption']={'issuer':self.issuer,'decision_pin':pin(self.decision)}
        self.selection_path.write_bytes(self.P.canonical(self.selected));chosen=pin(self.selection_path)
        needle=b'OWNED_STDIO_SELECTION_PIN = None';self.assertEqual(self.template.count(needle),1)
        self.source_path.write_bytes(self.template.replace(needle,b'OWNED_STDIO_SELECTION_PIN = '+repr(chosen).encode()))
        self.source=load('_actual_adoption_source_'+self._testMethodName,self.source_path)
        # One declared native seam; actual fixed selection parsing and source
        # identity checks above/below are not replaced.
        self.source.selected_custody_v1=lambda selected:PosixHeldCustody()
        actual=self.source._np_selection();self.assertEqual(actual,self.selected)
        self.context=(self.root/'store',self.session,'constructed-store-owner',
            self.P.nonprotected_code_identity(),self.source,actual)

    def read(self):
        with self.P._dg18_hold_adoption_v1(self.context,self.canonical_owner) as view:
            value=json.loads(view.receipt_bytes_v1())
        return value,view

    def test_actual_fixed_pin_and_source_receive_readonly_adoption_then_close(self):
        value,closed=self.read()
        self.assertEqual(value['status'],'EXACT_SOURCE_BOUND_ADOPTION_RECEIVED_GOVERNOR_PROFILE_UNBOUND')
        self.assertEqual(value['authority_ceiling'],value['effect_entitlement'])
        self.assertEqual(value['effect_entitlement'],'NONE')
        self.assertEqual(value['native_requests_sent'],0);self.assertFalse(value['pending_changed'])
        with self.assertRaisesRegex(self.P.Refusal,'READ_CLOSED_OR_FOREIGN_THREAD'):closed.receipt_bytes_v1()
        ACTUAL.append({'control':self._testMethodName,'receipt':value})

    def test_adoption_never_promotes_old_unproved_operation_or_old_window_grant(self):
        for kind in ('B1','ROTATION','ROTATION_ARCHIVE','D_AUDIT','D_RELEASE'):
            with self.subTest(kind=kind),self.assertRaisesRegex(self.P.Refusal,'GOVERNOR_TRANSCRIPT_PROFILE_UNADMITTED'):
                self.P._dg18_require_effect_entitlement_v1(kind,self.context,self.canonical_owner,
                    {'governor_context_evidence':'UNPROVED','delegated_cause':'UNPROVED','effect_entitlement':'NONE'}, {})
        before=self.source._np_selection();del self.context[-1]['dg18_maintenance_adoption']
        for kind in ('B1','ROTATION','ROTATION_ARCHIVE','D_AUDIT','D_RELEASE'):
            with self.subTest(kind=kind),self.assertRaisesRegex(self.P.Refusal,'EFFECT_ENTITLEMENT_UNPROVED'):
                self.P._dg18_require_effect_entitlement_v1(kind,self.context,self.canonical_owner,{}, {})
        self.assertIn('dg18_maintenance_adoption',before)

    def test_unknown_issuer_text_scope_source_subject_expiry_and_governor_refuse(self):
        for change in ('issuer','unknown','document','rule','source','subject','expired','future',
                       'governor-participant','governor-codex','governor-profile','unadopted','boolean-time'):
            value=copy.deepcopy(self.value)
            if change=='issuer':value['issuer']='foreign-issuer'
            elif change=='unknown':value['proof']={'complete':True}
            elif change=='document':value['documents']['instrument_sha256']='0'*64
            elif change=='rule':value['rules']['health']='TWO_TURNS'
            elif change=='source':value['source_binding']['claim_source_pin']['sha256']='0'*64
            elif change=='subject':value['subject']['claim_id']='b'*32
            elif change=='expired':value['expires_unix_ms']=value['not_before_unix_ms']+1
            elif change=='future':value['not_before_unix_ms']=value['expires_unix_ms']-1
            elif change=='governor-participant':value['governor']['host_session_id']=self.session
            elif change=='governor-codex':value['governor']['host_id']='codex'
            elif change=='governor-profile':value['governor']['record_profile']={'complete':True}
            elif change=='unadopted':value['decision']='DRAFT'
            else:value['not_before_unix_ms']=False
            self.bind(value)
            with self.subTest(change=change),self.assertRaises(self.P.Refusal):self.read()

    def test_exact_bytes_duplicate_key_and_noncanonical_data_refuse(self):
        self.decision.write_bytes(self.decision.read_bytes()+b' ')
        with self.assertRaisesRegex(self.P.Refusal,'FIXED_BYTES_CHANGED'):self.read()
        for raw in (json.dumps(self.value,indent=2).encode(),b'{"schema":1,"schema":2}'):
            self.bind(self.value,raw=raw)
            with self.subTest(raw=raw[:30]),self.assertRaises((self.P.Refusal,ValueError)):self.read()

    def test_changed_held_decision_and_selected_source_refuse_on_close(self):
        with self.assertRaisesRegex(self.P.Refusal,'OWNER_OR_BYTES_CHANGED_DURING_READ'):
            with self.P._dg18_hold_adoption_v1(self.context,self.canonical_owner) as view:
                view.receipt_bytes_v1();self.decision.write_bytes(self.decision.read_bytes()+b' ')
        self.bind(self.value)
        with self.assertRaisesRegex(ValueError,'NONPROTECTED_PIN_PHYSICAL'):
            with self.P._dg18_hold_adoption_v1(self.context,self.canonical_owner) as view:
                view.receipt_bytes_v1();self.selection_path.write_bytes(self.selection_path.read_bytes()+b' ')
        self.bind(self.value)
        with self.assertRaisesRegex(self.P.Refusal,'OWNER_OR_BYTES_CHANGED_DURING_READ'):
            with self.P._dg18_hold_adoption_v1(self.context,self.canonical_owner) as view:
                view.receipt_bytes_v1();path=self.scripts/'compaction-prior-mcp.py';path.write_bytes(path.read_bytes()+b'\n')

    def test_open_lifetime_cannot_cross_thread_or_serialize(self):
        with self.P._dg18_hold_adoption_v1(self.context,self.canonical_owner) as view:
            errors=[]
            def cross():
                try:view.receipt_bytes_v1()
                except BaseException as error:errors.append(error)
            thread=threading.Thread(target=cross);thread.start();thread.join()
            self.assertEqual(len(errors),1);self.assertIn('FOREIGN_THREAD',str(errors[0]))
            for action in (lambda:pickle.dumps(view),lambda:copy.copy(view),lambda:copy.deepcopy(view)):
                with self.assertRaisesRegex(TypeError,'CANNOT_BE_SERIALIZED_OR_COPIED'):action()

    def test_optional_selection_extension_is_closed_and_historical_profile_unchanged(self):
        for change in ('unknown','issuer','pin-extra','pin-bool','pin-relative','pin-digest'):
            selected=copy.deepcopy(self.selected);adoption=selected['dg18_maintenance_adoption']
            if change=='unknown':adoption['proof']=True
            elif change=='issuer':adoption['issuer']=True
            elif change=='pin-extra':adoption['decision_pin']['override']=True
            elif change=='pin-bool':adoption['decision_pin']['bytes']=True
            elif change=='pin-relative':adoption['decision_pin']['path']='caller-selected.json'
            else:adoption['decision_pin']['sha256']='latest'
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'DG18_FIXED_ADOPTION_'):
                self.source.validate_owned_stdio_selection_shape_v1(selected)
        old=copy.deepcopy(self.selected);old.pop('window_activation')
        old.update(schema='implementaudit.codex-owned-stdio-provider-selection.v1',
            profile_id=self.source.OWNED_STDIO_PROFILE,cli_version='0.153.4',native_version='codex-cli 0.153.4')
        with self.assertRaisesRegex(ValueError,'OWNED_STDIO_FIXED_SELECTION_SHAPE'):
            self.source.validate_owned_stdio_selection_shape_v1(old)
        del old['dg18_maintenance_adoption']
        self.assertIs(self.source.validate_owned_stdio_selection_shape_v1(old),old)

if __name__=='__main__':
    if ARGS.json_out.exists():raise ValueError('fresh output required')
    begin=time.monotonic();program=unittest.main(argv=[sys.argv[0],*REST],exit=False)
    unchanged=SOURCES==[pin(row['path']) for row in SOURCES]
    result={'schema':'dg18.selected-adoption-component-controls.v1',
        'scope':'ACTUAL_FIXED_SELECTION_BYTES_AND_CLOSED_ADOPTION_RECEIVER_WITH_DECLARED_CONSTRUCTED_ISSUER_SUBJECT_AND_POSIX_CUSTODY',
        'tests':program.result.testsRun,'errors':len(program.result.errors),'failures':len(program.result.failures),
        'source_bookends_unchanged':unchanged,'sources':SOURCES,'receiving':ACTUAL,
        'seconds':time.monotonic()-begin,'raw_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'owner_adoption_issued':False,'governor_census_proved':False,'native_execution':False,
        'native_model_turns':0,'acceptance_awards':0,'resource_qualification':False}
    ARGS.json_out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    raise SystemExit(0 if program.result.wasSuccessful() and unchanged else 1)
