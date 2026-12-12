#!/usr/bin/env python3
"""Actual RCS generation/ref controls for a single invocation's bounded batches.

The reusable token fixture supplies explicitly constructed historical input and
lease observations. Real Git, archives, projection/equivalence and tokenizer
owners execute. Output corruption and context faults are labeled test seams.
No native event, currentness grant, CAP pass or acceptance award is implied.
"""
from __future__ import annotations
import argparse,contextlib,contextvars,hashlib,importlib.util,json,os,stat,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode=True
PARSER=argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root',type=Path,required=True)
PARSER.add_argument('--evidence-directory',type=Path)
PARSER.add_argument('--tokenizer-encoding',type=Path)
PARSER.add_argument('--isolated-child',action='store_true')
OPTIONS,UNIT_ARGS=PARSER.parse_known_args()
ROOT=OPTIONS.repo_root.resolve(strict=True);HERE=ROOT/'fixtures/canonical-state-rotation'
if OPTIONS.tokenizer_encoding is not None:os.environ['R0039_TOKENIZER_ENCODING']=str(OPTIONS.tokenizer_encoding.resolve(strict=True))
METHODS=(
 'test_complete_generation_repeats_preserve_all_reads_and_default_path',
 'test_actual_bounded_groups_and_original_primitive_interpretations',
 'test_named_output_census_faults_refuse_and_reordering_is_equal',
 'test_real_between_observation_mutations_and_restoration_cannot_pass',
 'test_private_scope_identity_thread_nesting_and_exception_reset',
)
if __name__=='__main__' and not OPTIONS.isolated_child and not any(value.startswith('ArchiveRefBatch.') for value in UNIT_ARGS):
 failed=0
 for method in METHODS:
  argv=[sys.executable,'-B',str(Path(__file__).resolve()),'--repo-root',str(ROOT),'--isolated-child']
  if OPTIONS.evidence_directory is not None:argv+=['--evidence-directory',str(OPTIONS.evidence_directory)]
  if OPTIONS.tokenizer_encoding is not None:argv+=['--tokenizer-encoding',str(OPTIONS.tokenizer_encoding)]
  child=subprocess.run([*argv,'ArchiveRefBatch.'+method,'-v'],check=False,timeout=240)
  failed+=child.returncode!=0
 print(json.dumps({'scope':'DG18_ARCHIVE_REF_BATCH_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                   'methods':len(METHODS),'failed_processes':failed},sort_keys=True),flush=True)
 raise SystemExit(1 if failed else 0)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):
 raw=Path(path).read_bytes();return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
 sys.modules[name]=module;spec.loader.exec_module(module);return module

sys.path.insert(0,str(HERE))
T=load('_dg18_archive_ref_token_fixture',HERE/'dg18_token_count_companion_test.py')
M,A=T.M,T.A


@unittest.skipUnless(sys.platform=='linux','Constructed Linux raw-KiB controls; other platforms are not qualified')
class ArchiveRefBatch(unittest.TestCase):
 def setUp(self):
  temporary=tempfile.TemporaryDirectory(prefix='dg18-archive-ref-batch-');self.addCleanup(temporary.cleanup)
  self.base=Path(temporary.name).resolve();self.events=[]
  self.sources={name:pin(ROOT/'skills/implementaudit/scripts'/name) for name in (
   'rotate-canonical-state.py','canonical_hot_projection.py','canonical_rotation_inputs.py','canonical_custody.py')}
  self.dependencies={name:pin(HERE/name) for name in ('dg18_token_count_companion_test.py',
   'archive_v2_test.py','protected_projection_v2_test.py','token_admission_test.py',
   'native_or_rotation_test.py','native_input_adapter_test.py','claim_transaction_test.py')}
  self.addCleanup(self.retain)

 def retain(self):
  import resource
  peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  unchanged={name:pin(ROOT/'skills/implementaudit/scripts'/name) for name in self.sources}==self.sources
  dependencies_unchanged={name:pin(HERE/name) for name in self.dependencies}==self.dependencies
  record={'schema':'dg18.archive-ref-batch-control.v1','method':self._testMethodName,
   'scope':'ACTUAL_GENERATION_ARCHIVE_REF_AND_GIT_WITH_CONSTRUCTED_HISTORICAL_INPUT',
   'sources':self.sources,'dependencies':self.dependencies,'fixture':pin(Path(__file__)),
   'source_unchanged':unchanged,'dependencies_unchanged':dependencies_unchanged,'events':self.events,
   'raw_peak_rss_kib':peak,'raw_peak_without_subtraction':True,
   'native_qualification':False,'model_turns':0,'acceptance_awards':0}
  print(json.dumps(record,sort_keys=True),flush=True)
  if OPTIONS.evidence_directory is not None:
   OPTIONS.evidence_directory.mkdir(parents=True,exist_ok=True)
   target=OPTIONS.evidence_directory/(self._testMethodName+'.json');self.assertFalse(target.exists())
   target.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
  self.assertTrue(unchanged and dependencies_unchanged)
  self.assertIs(type(peak),int);self.assertGreater(peak,0);self.assertLessEqual(peak,65536)

 def generation(self):
  try:return T.TokenCountCompanion.generation(self)
  except unittest.SkipTest as exc:self.fail('required real tokenizer dependency is unavailable: '+str(exc))
 snapshot=staticmethod(T.TokenCountCompanion.snapshot)
 observe=T.TokenCountCompanion.observe
 read=T.TokenCountCompanion.read

 @contextlib.contextmanager
 def selected(self,repo):
  with M._CUSTODY.git_scope(repo,M.git_executable_v1(),M.git_environment()):
   with M._canonical_generation_ref_scope_v1(repo):yield

 def primitive(self,count=3):
  repo=self.base/'refs';repo.mkdir();M.git(repo,'init','-q')
  first=M.git(repo,'hash-object','-w','--stdin',input_bytes=b'actual archive ref one\n').decode().strip()
  second=M.git(repo,'hash-object','-w','--stdin',input_bytes=b'actual archive ref two\n').decode().strip()
  names=[f'refs/implementaudit/rcs-batch/r{i:03d}' for i in range(count)]
  M.git(repo,'update-ref','--stdin',input_bytes=''.join('create '+name+' '+first+'\n' for name in names).encode())
  return repo,names,first,second

 @staticmethod
 def ref_snapshot(repo):
  return {'refs':M.git(repo,'for-each-ref','--format=%(refname) %(objectname)').decode(),
          'objects':M.git(repo,'count-objects','-v').decode()}

 @contextlib.contextmanager
 def commands(self):
  rows=[];git,optional=M.git,M.git_optional
  def command(repo,*args,**kwargs):
   result=git(repo,*args,**kwargs)
   if args and args[0]=='show-ref':rows.append({'operation':'read','argv':list(args),'result_sha256':sha(result)})
   return result
  def maybe(repo,*args):
   result=optional(repo,*args)
   if args and args[0]=='show-ref':rows.append({'operation':'availability','argv':list(args),'returncode':result[0]})
   return result
  with mock.patch.object(M,'git',side_effect=command),mock.patch.object(M,'git_optional',side_effect=maybe):yield rows

 def test_complete_generation_repeats_preserve_all_reads_and_default_path(self):
  subject,prepared,pointer,_=self.generation();before=self.snapshot(subject)
  with self.observe() as default,mock.patch.object(M,'_generation_refs_v1',side_effect=AssertionError('default reader must retain its old path')):
   pair=M.read_canonical_generation(subject['repo'],subject['run'],pointer)
   archive=M.archive_retention_guards(subject['repo'],prepared['controller'],prepared['archive_ref'],prepared['archive_manifest_sha256'])
  self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
  # Execute the unchanged original fallback on this same actual complete
  # companion body. This declared baseline disables only the new private
  # selection; it supplies no count, reference, or authority result.
  with self.observe() as original_companion, \
       mock.patch.object(M,'_canonical_generation_ref_scope_v1',side_effect=lambda _repo:contextlib.nullcontext()), \
       mock.patch.object(M,'_generation_refs_v1',side_effect=AssertionError('original fallback must execute')):
   original=self.read(subject,pointer)
  self.assertEqual(original,{'generation':pair,'retention_guards':archive})
  actual=M._generation_refs_v1;scopes=[];populations=[];reads=[]
  def counted(repo,names,selected):
   if not any(selected is old for old in scopes):scopes.append(selected)
   populations.append(list(names));return actual(repo,names,selected)
  for _ in range(2):
   start=len(populations)
   with self.observe() as observed,self.commands() as commands,mock.patch.object(M,'_generation_refs_v1',side_effect=counted):
    result=self.read(subject,pointer)
   self.assertEqual(result,{'generation':pair,'retention_guards':archive})
   self.assertEqual([len(row['counts']) for row in observed['counts']],[4])
   self.assertEqual(observed['equivalence_calls'],2)
   self.assertEqual([row['draft'] for row in observed['derivations']],[True,False])
   self.assertEqual(sum(row['oid']==M.TOKENIZER_OID for row in observed['fresh_blobs']),4)
   anchors={M.ARCHIVE_PREFIX+'/'+prepared['controller']+'/objects/'+row['blob_oid']
            for row in pair['archive_manifest']['entries']}
   self.assertEqual(list(map(set,populations[start:])),[anchors,anchors,set(),set(archive),set(archive)])
   groups=[row for row in commands if '--' in row['argv']]
   self.assertEqual([row['operation'] for row in groups],['availability','read']*4)
   self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
   reads.append({'observed':observed,'commands':commands,'populations':populations[start:]})
  self.assertEqual(len(scopes),2);self.assertIsNot(scopes[0],scopes[1])
  self.assertEqual(reads[0]['observed'],reads[1]['observed'])
  self.assertEqual(reads[0]['observed'],original_companion)
  self.assertEqual(self.snapshot(subject),before)
  self.events.append({'public_pair_and_retention_equal':True,'two_distinct_scopes':True,
   'fresh_member_read_between_anchor_censuses':True,'default_plus_public_archive':default,
   'declared_baseline_disables_new_selection_only':True,'original_companion':original_companion,'independent_reads':reads})

 def test_actual_bounded_groups_and_original_primitive_interpretations(self):
  repo,names,first,second=self.primitive(70)
  M.git(repo,'pack-refs','--all');M.git(repo,'update-ref',names[-1],second)
  expected={name:M._ref(repo,name) for name in names};before=self.ref_snapshot(repo)
  with self.selected(repo),self.commands() as commands:
   self.assertEqual(M._refs(repo,names),expected)
   self.assertEqual(M._refs(repo,[]),{})
   with mock.patch.object(M,'_generation_refs_v1',side_effect=AssertionError('single ref reader cannot select batching')):
    self.assertEqual(M._ref(repo,names[-1]),second)
   # This explicitly constructed owner return proves priority only, not native
   # Windows operation. The existing native owner branch is not replaced.
   with mock.patch.object(M._CUSTODY,'current_refs',return_value=expected),mock.patch.object(M,'_generation_refs_v1',side_effect=AssertionError('existing owner result has priority')):
    self.assertEqual(M._refs(repo,names),expected)
   with mock.patch.object(M._CUSTODY,'current_refs',return_value={names[0]:None}):
    with self.assertRaisesRegex(M.RotationError,'required authority ref is absent'):M._refs(repo,[names[0]])
  grouped=[row for row in commands if '--' in row['argv']]
  self.assertEqual([len(row['argv'])-(4 if row['operation']=='availability' else 3) for row in grouped],[64,64,6,6])
  self.assertEqual(self.ref_snapshot(repo),before)
  prefix='refs/implementaudit/rcs-batch/'
  checks=[]
  for label,raw in (('broken',b'invalid\n'),('nonexistent',b'1'*40+b'\n'),('zero',b'0'*40+b'\n')):
   path=repo/'.git'/prefix/label;path.write_bytes(raw)
   try:
    with self.assertRaises(M.RotationError):M._ref(repo,prefix+label)
    with self.selected(repo),self.assertRaises(M.RotationError):M._refs(repo,[names[0],prefix+label])
    checks.append({'case':label,'old_and_selected_refused':True})
   finally:path.unlink()
  with self.selected(repo),self.assertRaises(M.RotationError):M._refs(repo,[names[0],prefix+'absent'])
  symbolic=prefix+'symbolic';M.git(repo,'symbolic-ref',symbolic,names[-1])
  symlink=repo/'.git'/prefix/'symlink';symlink.symlink_to(names[-1].rsplit('/',1)[-1])
  hardlink=repo/'.git'/prefix/'hardlink';os.link(repo/'.git'/names[-1],hardlink)
  try:
   for name in (symbolic,prefix+'symlink',prefix+'hardlink'):
    old=M._ref(repo,name)
    with self.selected(repo):self.assertEqual(M._refs(repo,[name]),{name:old})
    checks.append({'case':name.rsplit('/',1)[-1],'original_rcs_primitive_interpretation_only':True})
  finally:
   symlink.unlink();hardlink.unlink();(repo/'.git'/symbolic).unlink()
  self.assertEqual(self.ref_snapshot(repo),before)
  self.events.append({'commands':commands,'bounded_group_sizes':[64,6],'checks':checks,
   'native_owner_return_seam_is_constructed':True,'alias_generation_admission_claimed':False})

 def test_named_output_census_faults_refuse_and_reordering_is_equal(self):
  repo,names,first,_=self.primitive();before=self.ref_snapshot(repo);actual=M.git
  def rows(raw):return raw.splitlines(keepends=True)
  variants={
   'missing':lambda raw:b''.join(rows(raw)[:-1]),
   'duplicate':lambda raw:raw+rows(raw)[0],
   'foreign':lambda raw:raw+(first+' refs/implementaudit/rcs-batch/foreign\n').encode(),
   'malformed_oid':lambda raw:b'z'+raw[1:],
   'missing_newline':lambda raw:raw[:-1],
   'carriage_return':lambda raw:raw.replace(b'\n',b'\r\n'),
   'malformed_row':lambda raw:b'not-a-ref-record\n',
   'empty':lambda raw:b'',
  }
  for label,mutate in variants.items():
   calls=[]
   def corrupted(path,*args,**kwargs):
    raw=actual(path,*args,**kwargs)
    if args[:3]==('show-ref','--verify','--'):
     changed=mutate(raw);calls.append({'actual_sha256':sha(raw),'injected_sha256':sha(changed)});return changed
    return raw
   with self.subTest(label=label),self.selected(repo),mock.patch.object(M,'git',side_effect=corrupted):
    with self.assertRaises(M.RotationError) as caught:M._refs(repo,names)
   self.assertEqual(len(calls),1);self.assertEqual(self.ref_snapshot(repo),before)
   self.events.append({'constructed_output_fault':label,'actual_git_then_injected':calls,'refusal':str(caught.exception)})
  def reversed_rows(path,*args,**kwargs):
   raw=actual(path,*args,**kwargs)
   return b''.join(reversed(rows(raw))) if args[:3]==('show-ref','--verify','--') else raw
  with self.selected(repo),mock.patch.object(M,'git',side_effect=reversed_rows):
   observed=M._refs(repo,names)
   self.assertEqual(observed,{name:first for name in names})
   self.assertEqual(list(observed),names)
  self.assertEqual(self.ref_snapshot(repo),before)
  self.events.append({'order_independent_exact_named_census':True,'no_file_ref_or_object_effect':True})

 def test_real_between_observation_mutations_and_restoration_cannot_pass(self):
  subject,prepared,pointer,_=self.generation();expected=self.read(subject,pointer)
  manifest=expected['generation']['archive_manifest']
  member=next(row for row in manifest['entries'] if row['role']=='EVIDENCE')
  ref=M.ARCHIVE_PREFIX+'/'+prepared['controller']+'/objects/'+member['blob_oid']
  old=member['blob_oid'];other=prepared['archive_manifest_oid'];baseline=self.snapshot(subject);actual=M.git_optional
  for fault in ('changed_after_availability','deleted_after_availability','missing_then_restored_before_diagnosis'):
   injected=[];fault_snapshot=None
   def changed(repo,*args):
    nonlocal fault_snapshot
    chosen=args[:4]==('show-ref','--verify','--quiet','--') and ref in args[4:] and not injected
    if chosen and fault=='missing_then_restored_before_diagnosis':A.git(repo,'update-ref','-d',ref,old)
    result=actual(repo,*args)
    if chosen:
     if fault=='changed_after_availability':A.git(repo,'update-ref',ref,other,old)
     elif fault=='deleted_after_availability':A.git(repo,'update-ref','-d',ref,old)
     else:A.git(repo,'update-ref',ref,old)
     injected.append({'fault':fault,'actual_availability_returncode':result[0]})
     fault_snapshot=self.snapshot(subject)
    return result
   try:
    with self.subTest(fault=fault),mock.patch.object(M,'git_optional',side_effect=changed):
     with self.assertRaises(M.RotationError) as caught:self.read(subject,pointer)
    self.assertEqual(len(injected),1);self.assertEqual(self.snapshot(subject),fault_snapshot)
    if fault=='changed_after_availability':self.assertIn('archive member identity or retention anchor mismatch',str(caught.exception))
    if fault=='missing_then_restored_before_diagnosis':
     self.assertNotEqual(injected[0]['actual_availability_returncode'],0)
     self.assertEqual(self.snapshot(subject),baseline)
     self.assertIn('canonical population changed',str(caught.exception))
    self.events.append({'actual_ref_mutation':injected,'refusal':str(caught.exception),
       'no_effect_beyond_declared_mutation':True,'scope_reset':M._GENERATION_REF_SCOPE_V1.get() is None})
   finally:
    A.git(subject['repo'],'update-ref',ref,old)
   self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
   self.assertEqual(self.snapshot(subject),baseline)
  self.assertEqual(self.read(subject,pointer),expected)

 def test_private_scope_identity_thread_nesting_and_exception_reset(self):
  repo,names,first,_=self.primitive();before=self.ref_snapshot(repo)
  with self.assertRaisesRegex(M.RotationError,'actual generation custody'):
   with M._canonical_generation_ref_scope_v1(repo):pass
  self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
  saved=None
  with M._CUSTODY.git_scope(repo,M.git_executable_v1(),M.git_environment()) as owner:
   with M._canonical_generation_ref_scope_v1(repo):
    saved=M._GENERATION_REF_SCOPE_V1.get()
    self.assertEqual(M._refs(repo,names),{name:first for name in names})
    with M._canonical_generation_ref_scope_v1(repo):
     self.assertIsNot(M._GENERATION_REF_SCOPE_V1.get(),saved)
     self.assertEqual(M._refs(repo,names),{name:first for name in names})
    self.assertIs(M._GENERATION_REF_SCOPE_V1.get(),saved)
    variants=[None,{},tuple([object(),*saved[1:]]),tuple([saved[0],{},*saved[2:]]),
      tuple([*saved[:2],self.base,*saved[3:]]),tuple([*saved[:3],object(),saved[4]]),
      tuple([*saved[:4],-1])]
    for value in variants[1:]:
     token=M._GENERATION_REF_SCOPE_V1.set(value)
     try:
      with self.assertRaisesRegex(M.RotationError,'actual generation custody'):M._refs(repo,names)
     finally:M._GENERATION_REF_SCOPE_V1.reset(token)
    copied=contextvars.copy_context();errors=[]
    def foreign_thread():
     try:copied.run(M._refs,repo,names)
     except Exception as exc:errors.append(str(exc))
    thread=threading.Thread(target=foreign_thread);thread.start();thread.join(5)
    self.assertFalse(thread.is_alive());self.assertEqual(len(errors),1);self.assertIn('actual generation custody',errors[0])
    other=M._CUSTODY.GitReadScope(repo,owner.executable,owner.environment);token=M._CUSTODY._GIT_SCOPE.set(other)
    try:
     with self.assertRaisesRegex(M.RotationError,'actual generation custody'):M._refs(repo,names)
    finally:
     M._CUSTODY._GIT_SCOPE.reset(token);other.close()
    with self.assertRaisesRegex(RuntimeError,'declared scope fault'):
     with M._canonical_generation_ref_scope_v1(repo):raise RuntimeError('declared scope fault')
    self.assertIs(M._GENERATION_REF_SCOPE_V1.get(),saved)
    for bad in ([names[0],names[0]],['HEAD'],[{}],[None]):
     with self.assertRaisesRegex(M.RotationError,'invalid canonical ref population'):M._refs(repo,bad)
   self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
   with self.assertRaisesRegex(M.RotationError,'actual generation custody'):M._generation_refs_v1(repo,names,saved)
   self.assertIs(M._CUSTODY._GIT_SCOPE.get(),owner)
  self.assertIsNone(M._CUSTODY._GIT_SCOPE.get());self.assertIsNone(M._GENERATION_REF_SCOPE_V1.get())
  self.assertEqual(self.ref_snapshot(repo),before)
  self.events.append({'nested_selection_restored':True,'present_invalid_selection_refused':True,
   'foreign_thread_and_git_scope_refused':True,'exception_and_final_selection_reset':True,
   'closed_selection_refused':True,'no_file_ref_or_object_effect':True})


if __name__=='__main__':unittest.main(argv=[sys.argv[0],*UNIT_ARGS])
