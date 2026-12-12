#!/usr/bin/env python3
"""Actual current JOIN controls for its private POSIX ref-census lifetime.

The existing producer constructs disposable real canonical generations. Every
Git answer and JOIN is actual. Named adverse controls change only those owned
subjects or the explicitly declared in-process lifetime. No native observation,
maintenance entitlement, model turn or acceptance award is created.
"""
from __future__ import annotations
import argparse,contextlib,contextvars,hashlib,importlib.util,json,os,stat,subprocess,sys,threading,time,unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode=True
PARSER=argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root',required=True,type=Path)
PARSER.add_argument('--evidence-directory',type=Path)
PARSER.add_argument('--tokenizer-encoding',type=Path)
PARSER.add_argument('--isolated-child',action='store_true')
OPTIONS,UNIT_ARGS=PARSER.parse_known_args()
ROOT=OPTIONS.repo_root.resolve(strict=True)
METHODS=(
 'test_actual_complete_joins_use_fresh_closed_censuses',
 'test_first_marker_cannot_substitute_an_earlier_receipt',
 'test_anchor_removed_after_opening_batch_refuses_before_return',
 'test_loaded_custody_before_and_during_plain_join_refuses',
 'test_selected_scope_identity_nested_reset_and_exception_close',
 'test_outside_join_expected_old_transaction_keeps_original_reader',
)
if OPTIONS.tokenizer_encoding is not None:
 os.environ['R0039_TOKENIZER_ENCODING']=str(OPTIONS.tokenizer_encoding.resolve(strict=True))
if __name__=='__main__' and not OPTIONS.isolated_child and not any(v.startswith('CurrentJoinRefBatch.') for v in UNIT_ARGS):
 failed=0
 for method in METHODS:
  argv=[sys.executable,'-B',str(Path(__file__).resolve()),'--repo-root',str(ROOT),'--isolated-child']
  if OPTIONS.evidence_directory is not None:argv+=['--evidence-directory',str(OPTIONS.evidence_directory)]
  if OPTIONS.tokenizer_encoding is not None:argv+=['--tokenizer-encoding',str(OPTIONS.tokenizer_encoding)]
  answer=subprocess.run([*argv,'CurrentJoinRefBatch.'+method,'-v'],check=False,timeout=180)
  failed+=answer.returncode!=0
 print(json.dumps({'scope':'DG18_CURRENT_JOIN_REF_BATCH_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                   'methods':len(METHODS),'failed_processes':failed},sort_keys=True),flush=True)
 raise SystemExit(1 if failed else 0)

def pin(path):
 raw=path.read_bytes();return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
 sys.modules[name]=module;spec.loader.exec_module(module);return module

if OPTIONS.evidence_directory is not None:
 subjects=OPTIONS.evidence_directory/'subjects';subjects.mkdir(parents=True,exist_ok=True)
 os.environ['R0039_CLAIM_EVIDENCE_DIR']=str(subjects)
F=load('_dg18_join_census_actual_claim_fixture',ROOT/'fixtures/canonical-state-rotation/claim_transaction_test.py')
F.BASE,F.POST=ROOT,ROOT/'skills/implementaudit/scripts'

@unittest.skipUnless(sys.platform=='linux','Constructed Linux current JOIN controls; no other host qualified')
class CurrentJoinRefBatch(unittest.TestCase):
 def setUp(self):
  self.started,self.events=time.monotonic(),[]
  self.sources={name:pin(ROOT/name) for name in (
   'skills/implementaudit/scripts/claim-run-rotation.py',
   'skills/implementaudit/scripts/rotate-canonical-state.py',
   'skills/implementaudit/scripts/canonical_hot_projection.py',
   'skills/implementaudit/scripts/canonical_custody.py',
   'fixtures/canonical-state-rotation/claim_transaction_test.py')}
  self.addCleanup(self.retain)
  self.case=F.RealHelperIntegration('runTest');self.case.setUp();self.addCleanup(self.case.doCleanups)
  self.C,self.context,self.subject=self.case.owner,self.case.context,self.case.fixture
  self.rotation=self.case.rotate();self.assertEqual(self.rotation['status'],'ROTATED')
  self.errors=(self.C.RotationError,self.C.CustodyError,OSError)
  self.assertIsNone(self.C._CURRENT_JOIN_REF_SCOPE_V1.get())

 def retain(self):
  import resource
  self.assertEqual({name:pin(ROOT/name) for name in self.sources},self.sources)
  peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  record={'schema':'dg18.current-join-ref-batch-control.v1','method':self._testMethodName,
   'scope':'ACTUAL_CLAIM_JOIN_AND_GIT_WITH_DECLARED_LIFETIME_ADVERSES',
   'sources':self.sources,'fixture':pin(Path(__file__)),'events':self.events,
   'seconds':time.monotonic()-self.started,'raw_peak_rss_kib':peak,'source_unchanged':True,
   'native_qualification':False,'model_turns':0,'acceptance_awards':0}
  print(json.dumps(record,sort_keys=True),flush=True)
  if OPTIONS.evidence_directory is not None:
   target=OPTIONS.evidence_directory/(self._testMethodName+'.json');self.assertFalse(target.exists())
   target.write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
  self.assertIs(type(peak),int);self.assertGreater(peak,0);self.assertLessEqual(peak,65536)

 def snapshot(self):
  return {'refs':self.subject.git('for-each-ref','--format=%(refname) %(objectname)'),
   'objects':self.subject.git('count-objects','-v'),
   'generation_files':{p.relative_to(self.subject.run_root).as_posix():
     [hashlib.sha256(p.read_bytes()).hexdigest(),stat.S_IMODE(p.stat().st_mode)]
     for p in self.subject.run_root.rglob('*') if p.is_file() and not p.is_symlink()}}

 def refuses(self,operation,label):
  with self.assertRaises(self.errors) as caught:operation()
  self.events.append({'control':label,'refusal':str(caught.exception)})

 @contextlib.contextmanager
 def git_scope(self):
  with self.C._CUSTODY.git_scope(self.context['repo'],self.C.fixed_git(),self.C.git_environment()) as selected:
   yield selected

 def test_actual_complete_joins_use_fresh_closed_censuses(self):
  C=self.C;before=self.snapshot();adapters=[];populations=[];selections=[];object_reads=[]
  cls=C._PosixCurrentGenerationRefScopeV1
  initialize,refs,close=cls.__init__,cls.refs,cls.close
  actual_object=C._CUSTODY.GitReadScope.object
  def construct(reader,scope):
   initialize(reader,scope);adapters.append(reader)
   selection=C._CURRENT_JOIN_REF_SCOPE_V1.get();self.assertIsNotNone(selection)
   if not any(selection is row for row in selections):selections.append(selection)
  def observe(reader,names):
   answer=refs(reader,names)
   populations.append({'adapter':adapters.index(reader),'names':list(names),'actual_return':answer})
   return answer
  def finish(reader):
   held=list(reader.native_handles);close(reader)
   self.assertEqual(reader.native_handles,[]);self.assertIsNone(reader.process)
   self.assertTrue(all(item.closed if isinstance(item,C.DirectoryPin)
                       else item.fd is None and item.directory.closed for item in held))
  def fresh_object(reader,oid,maximum):
   value=actual_object(reader,oid,maximum);object_reads.append(oid);return value
  with self.git_scope(),mock.patch.object(cls,'__init__',construct),mock.patch.object(cls,'refs',observe),\
       mock.patch.object(cls,'close',finish),mock.patch.object(C._CUSTODY.GitReadScope,'object',fresh_object):
   first=C.require_current_generation_join_v1(self.context)
   self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
   midpoint=len(object_reads)
   second=C.require_current_generation_join_v1(self.context)
   self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
  self.assertEqual(first,second);self.assertEqual(first['receipt_token'],self.rotation['receipt_token'])
  self.assertEqual(len(selections),2);self.assertEqual(len(adapters),10);self.assertEqual(len(populations),10)
  self.assertEqual(len({row['adapter'] for row in populations}),10)
  # Each JOIN adds one fresh census of the original retained identities.
  expected={C.anchor_ref(self.context,oid):oid for oid in (
      first['pointer_oid'],first['marker_oid'],first['pointer']['invalidation_oid'],
      first['receipt_token'].split('@')[1],first['epoch_oid'],
      first['pointer']['predecessor_receipt_ref_oid'].split('@')[1])}
  for start in (0,5):
   self.assertEqual(sum(row['actual_return']==expected for row in populations[start:start+5]),1)
  self.assertEqual(object_reads[:midpoint],object_reads[midpoint:]);self.assertGreater(midpoint,0)
  self.assertTrue(all(row[3].fd is None and row[3].directory.closed for row in selections))
  self.assertEqual(self.snapshot(),before)
  self.events.append({'actual_complete_join_count':2,'fresh_join_selections':len(selections),
   'fresh_ref_population_readers':len(adapters),'population_sizes':[len(row['names']) for row in populations],
   'fresh_object_read_count_per_join':midpoint,'exact_same_object_read_sequence_each_join':True,
   'receipt_token':first['receipt_token'],'refs_objects_generation_unchanged':True})

 def test_first_marker_cannot_substitute_an_earlier_receipt(self):
  C=self.C;ctx=self.context;repo=ctx['repo']
  first=C.require_current_generation_join_v1(ctx)
  old=first['marker_oid']
  row=C.tsv(C.read_blob(repo,old),10,terminal_lf=False)
  prior=first['pointer']['predecessor_receipt_ref_oid'].split('@')[1]
  self.assertNotEqual(row[8],prior)
  row[8]=prior
  changed=C.write_blob(ctx,'\t'.join(row).encode())
  self.subject.git('update-ref',C.anchor_ref(ctx,changed),changed,'0'*40)
  self.subject.git('update-ref',ctx['marker_ref'],changed,old)
  before=self.snapshot()
  with self.assertRaisesRegex(C.RotationError,'first terminal JOIN marker'):
   C.require_current_generation_join_v1(ctx)
  self.assertEqual(before,self.snapshot())
  self.subject.git('update-ref',ctx['marker_ref'],old,changed)
  self.assertEqual(C.require_current_generation_join_v1(ctx),first)
  self.events.append({'first_marker_substitution_refused':True,'original_join_restored':True})

 def test_anchor_removed_after_opening_batch_refuses_before_return(self):
  C=self.C;context=self.context
  before=self.snapshot()
  first=C.require_current_generation_join_v1(context)
  pointer=first['pointer_oid']
  ref=C.anchor_ref(context,pointer)
  publication=C.publication_ref(context,first['pointer']['continuity_epoch'])
  intent=C.read_ref(context['repo'],publication)
  epoch=C.epoch_ref(context,first['pointer']['continuity_epoch'])
  pred,prior=C.split_receipt_token(context,first['pointer']['predecessor_receipt_ref_oid'])
  for target,oid in ((ref,pointer),(C.anchor_ref(context,intent),intent),
                     (epoch,first['epoch_oid']),(publication,intent),(pred,prior)):
   observed=[]
   actual=C.refs_match
   def intervene(repo,expected):
    matched=actual(repo,expected)
    if ref in expected:
     observed.append((dict(expected),matched))
     if len(observed)==1 and matched:
      self.subject.git('update-ref','-d',target,oid)
    return matched
   with mock.patch.object(C,'refs_match',intervene):
    with self.assertRaisesRegex(C.RotationError,'currentness authorities changed'):
     C.require_current_generation_join_v1(context)
   self.assertEqual(len(observed),2)
   opening,closing=observed
   self.assertTrue(opening[1]);self.assertFalse(closing[1])
   self.assertLessEqual(opening[0].items(),closing[0].items())
   self.assertEqual(closing[0][target],oid)
   self.assertIsNone(C.read_ref(context['repo'],target))
   self.events.append({'removed_after_opening':target,'closing_refused':True})
   # Only restore this disposable control's injected absence, never a real subject.
   self.subject.git('update-ref',target,oid,'0'*40)
   self.assertEqual(C.require_current_generation_join_v1(context),first)
   self.assertEqual(self.snapshot(),before)

 def test_loaded_custody_before_and_during_plain_join_refuses(self):
  C=self.C;self.assertIs(C.projection_helper(),self.case.helper)
  path=self.subject.scripts/'canonical_custody.py';original=path.read_bytes();before=self.snapshot()
  try:
   path.write_bytes(original+b'\n# declared pre-JOIN custody source drift\n')
   self.refuses(lambda:C.require_current_generation_join_v1(self.context),'changed admitted custody before plain JOIN')
  finally:path.write_bytes(original)
  self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get());self.assertEqual(self.snapshot(),before)
  actual=C._PosixCurrentGenerationRefScopeV1.read_command;mutated=[];captured=[]
  def change_after_real_git(reader,*argv):
   answer=actual(reader,*argv)
   if argv[:2]==('show-ref','--verify') and not mutated:
    self.assertEqual(answer.returncode,0);captured.append(C._CURRENT_JOIN_REF_SCOPE_V1.get())
    path.write_bytes(original+b'\n# declared custody drift after real semantic ref read\n');mutated.append(True)
   return answer
  try:
   with mock.patch.object(C._PosixCurrentGenerationRefScopeV1,'read_command',change_after_real_git):
    self.refuses(lambda:C.require_current_generation_join_v1(self.context),'held custody changes within selected census')
  finally:path.write_bytes(original)
  self.assertEqual(mutated,[True]);self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
  self.assertTrue(all(row[3].fd is None and row[3].directory.closed for row in captured))
  self.assertEqual(self.snapshot(),before)
  joined=C.require_current_generation_join_v1(self.context);self.assertEqual(joined['receipt_token'],self.rotation['receipt_token'])
  self.assertEqual(self.snapshot(),before)
  self.events.append({'cached_actual_projection':True,'plain_join_source_admission_refused':True,
   'during_actual_git_readback_source_drift_refused':True,'exception_selection_reset_and_source_closed':True,
   'exact_restored_source_positive':True})

 def test_selected_scope_identity_nested_reset_and_exception_close(self):
  C=self.C;before=self.snapshot();ref=self.context['controller_ref'];selected=[];errors=[]
  with self.git_scope() as git_scope:
   with C._current_join_reference_scope_v1(self.context['repo']):
    outer=C._CURRENT_JOIN_REF_SCOPE_V1.get();selected.append(outer)
    with C._current_join_reference_scope_v1(self.context['repo']):
     inner=C._CURRENT_JOIN_REF_SCOPE_V1.get();selected.append(inner);self.assertIsNot(inner,outer)
     self.assertEqual(C.read_refs(self.context['repo'],[ref]),{ref:self.context['controller_oid']})
    self.assertIs(C._CURRENT_JOIN_REF_SCOPE_V1.get(),outer);self.assertIsNone(inner[3].fd)
    self.refuses(lambda:C.read_refs(self.context['repo'].parent,[ref]),'selected read changed exact repository')
    copied=contextvars.copy_context()
    def foreign_thread():
     try:copied.run(C.read_refs,self.context['repo'],[ref])
     except BaseException as exc:errors.append(exc)
    thread=threading.Thread(target=foreign_thread);thread.start();thread.join(10)
    self.assertFalse(thread.is_alive());self.assertEqual(len(errors),1);self.assertIsInstance(errors[0],self.errors)
    foreign=C._CUSTODY.GitReadScope(self.context['repo'],C.fixed_git(),C.git_environment())
    token=C._CUSTODY._GIT_SCOPE.set(foreign)
    try:self.refuses(lambda:C.read_refs(self.context['repo'],[ref]),'selected read changed exact Git scope')
    finally:C._CUSTODY._GIT_SCOPE.reset(token);foreign.close()
    token=C._CURRENT_JOIN_REF_SCOPE_V1.set([])
    try:self.refuses(lambda:C.read_refs(self.context['repo'],[ref]),'invalid present selection cannot fall back')
    finally:C._CURRENT_JOIN_REF_SCOPE_V1.reset(token)
    actual=C._PosixCurrentGenerationRefScopeV1.read_command;replaced=[]
    def replace_after_real_git(reader,*argv):
     answer=actual(reader,*argv)
     if argv[:2]==('show-ref','--verify') and not replaced:
      self.assertEqual(answer.returncode,0)
      replaced.append(C._CURRENT_JOIN_REF_SCOPE_V1.set(tuple(list(outer))))
     return answer
    try:
     with mock.patch.object(C._PosixCurrentGenerationRefScopeV1,'read_command',replace_after_real_git):
      self.refuses(lambda:C.read_refs(self.context['repo'],[ref]),'selection identity changed within actual readback')
    finally:
     if replaced:C._CURRENT_JOIN_REF_SCOPE_V1.reset(replaced[0])
    self.assertEqual(len(replaced),1);self.assertIs(C._CURRENT_JOIN_REF_SCOPE_V1.get(),outer)
    with self.assertRaisesRegex(RuntimeError,'declared nested abort'):
     with C._current_join_reference_scope_v1(self.context['repo']):
      aborted=C._CURRENT_JOIN_REF_SCOPE_V1.get();selected.append(aborted)
      raise RuntimeError('declared nested abort')
    self.assertIs(C._CURRENT_JOIN_REF_SCOPE_V1.get(),outer);self.assertIsNone(aborted[3].fd)
    self.assertEqual(C.read_refs(self.context['repo'],[ref,'HEAD']),
      {ref:self.context['controller_oid'],'HEAD':self.subject.git('rev-parse','HEAD')})
   self.assertIs(C._CUSTODY._GIT_SCOPE.get(),git_scope)
  self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get());self.assertTrue(all(row[3].fd is None for row in selected))
  self.assertEqual(self.snapshot(),before)
  self.events.append({'nested_selection_restored':True,'all_source_handles_closed':True,
   'actual_foreign_thread_refusal':str(errors[0]),'unchanged_symbolic_HEAD_separate_read':True,
   'actual_exception_reset_and_close':True,'refs_objects_generation_unchanged':True})

 def test_outside_join_expected_old_transaction_keeps_original_reader(self):
  C=self.C;ref='refs/implementaudit/fixture/join-ref-cas'
  old=self.subject.git('hash-object','-w','--stdin',input_bytes=b'constructed prior authority\n')
  new=self.subject.git('hash-object','-w','--stdin',input_bytes=b'constructed next authority\n')
  self.subject.git('update-ref',ref,old)
  before=self.snapshot();guard={self.context['controller_ref']:self.context['controller_oid']}
  def forbidden(*args,**kwargs):raise AssertionError('outside-JOIN writer selected a new batch reader')
  with self.git_scope(),mock.patch.object(C._PosixCurrentGenerationRefScopeV1,'__init__',forbidden):
   self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
   self.assertEqual(C.read_refs(self.context['repo'],[ref,'HEAD']),
       {ref:old,'HEAD':self.subject.git('rev-parse','HEAD')})
   C.update_refs(self.context,{ref:(new,old)},guard)
   self.assertEqual(C.read_ref(self.context['repo'],ref),new)
   with self.assertRaises(C.CASFailure):C.update_refs(self.context,{ref:(old,old)},guard)
   self.assertEqual(C.read_ref(self.context['repo'],ref),new)
  after=self.snapshot();expected=dict(before)
  prior_rows=before['refs'].splitlines();self.assertIn(ref+' '+old,prior_rows)
  expected['refs']='\n'.join(ref+' '+new if row==ref+' '+old else row for row in prior_rows)
  self.assertNotEqual(before['refs'],expected['refs']);self.assertEqual(after,expected)
  self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
  self.events.append({'actual_expected_old_CAS_landed':True,'actual_stale_expected_old_refused':True,
   'outside_JOIN_active_Git_scope_kept_old_reader':True,'only_declared_fixture_ref_changed':True,
   'objects_and_generation_files_unchanged':True})

if __name__=='__main__':
 actual=tuple(name for name in CurrentJoinRefBatch.__dict__ if name.startswith('test_'))
 if actual!=METHODS:raise SystemExit('closed current JOIN ref method census changed')
 unittest.main(argv=[sys.argv[0],*UNIT_ARGS])
