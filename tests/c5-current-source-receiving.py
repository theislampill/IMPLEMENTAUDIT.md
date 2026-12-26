#!/usr/bin/env python3
"""Exact current/frozen C5 source readers; no setup, provider or dispatch."""
from pathlib import Path
from runpy import run_path
from unittest import mock
import ast,ctypes,ctypes.util,hashlib,json,os,shutil,sys,tempfile,types,unittest

_history_reader = run_path(str(Path(__file__).with_name('retained_history_fixture.py')))
prime_omitted_history = _history_reader['prime_omitted_history']
read_omitted_history = _history_reader['read_omitted_history']
_commission03_fixture = run_path(str(Path(__file__).with_name('commission03_source_fixture.py')))
_compatibility_fixture = run_path(str(Path(__file__).with_name('native_compatibility_source_fixture.py')))
_managed_named_fixture = run_path(str(Path(__file__).with_name('managed_named_source_fixture.py')))
_realhost_0175_fixture = run_path(str(Path(__file__).with_name('realhost_0175_source_fixture.py')))
_final_admission_fixture = run_path(str(Path(__file__).with_name('final_admission_source_fixture.py')))
_ordinary_progress_fixture = run_path(str(Path(__file__).with_name('ordinary_progress_source_fixture.py')))
_typed_continuity_fixture = run_path(str(Path(__file__).with_name('typed_continuity_source_fixture.py')))
_selected_action_fixture = run_path(str(Path(__file__).with_name('selected_action_source_fixture.py')))
_serial_archive_fixture = run_path(str(Path(__file__).with_name('serial_archive_source_fixture.py')))
_receiving_fixture = run_path(str(Path(__file__).with_name('receiving_source_fixture.py')))
_lifecycle_fixture = run_path(str(Path(__file__).with_name('lifecycle_source_fixture.py')))
_dg21_fixture = run_path(str(Path(__file__).with_name('dg21_source_fixture.py')))

CHECKOUT=Path(__file__).resolve().parents[1]
ROOT=CHECKOUT
def retained_source(name):
 # Every profile received here predates runtime 0.4.1: select the exact retained bytes.
 path=ROOT/'test-support/v041-predecessor'/name
 return path if path.is_file() else ROOT/name
if '--source-root' in sys.argv:
 i=sys.argv.index('--source-root');ROOT=Path(sys.argv[i+1]).resolve();del sys.argv[i:i+2]
BASELINE=None
if '--baseline-loader' in sys.argv:
 i=sys.argv.index('--baseline-loader');BASELINE=Path(sys.argv[i+1]);del sys.argv[i:i+2]
BASELINE_V10=None
if '--baseline-v10-loader' in sys.argv:
 i=sys.argv.index('--baseline-v10-loader');BASELINE_V10=Path(sys.argv[i+1]);del sys.argv[i:i+2]
LOADER='scripts/load-work-graph-c5-executor.py'
COMPILER='skills/implementaudit/scripts/compile-work-graph.py'
OLD='0aa4572a03c7270c538b954d435569b882be59674c9d8275b002402cf9f8d78d'
CURRENT='e65f13db74a29b4e8773997465361676d75a99de1c9fe0dca889e86353caece2'
V20_COMPILER='b9c3fde1eab9b06266920064faa317bcc6897f9bcc4a2e143ff6f4175c745610'
V20_ROOT='test-support/r5-stage-b-compiler-c5-history/v20-source/'
V20_MEMBER=V20_ROOT+COMPILER
V18_COMPILER='10a1f3f0275774b3eb71cc6a86bc32f29046716af2e4e4a0db1b099564b26ff3'
V18_ROOT='test-support/r5-5s-successor-c5-history/v18-source/'
V18_MEMBER=V18_ROOT+COMPILER
V17_COMPILER='a5bcffee707e2853eb3d256ec19d3e0860d0993851d6b4e0d1e565de0e09837f'
V17_ROOT='test-support/r5-t14-successor-c5-history/v17-source/'
V17_MEMBER=V17_ROOT+COMPILER
V16_COMPILER='f148ccad0e336c6d69b7a998e54cb35358be96c0736037daf873473f57239f76'
V16_ROOT='test-support/r5-final-successor-c5-history/v16-source/'
V16_MEMBER=V16_ROOT+COMPILER
V15_COMPILER='f34de578db2a142557ded367cd3316a7f966302d825600ff1bfcffdbc27832bb'
V15_ROOT='test-support/r5-shared-successor-c5-history/v15-source/'
V15_MEMBER=V15_ROOT+COMPILER
V14_COMPILER='de1832e65a9298f3e58c3422194880a35989447b917efcb08c46edfe3b5d58d1'
V14_ROOT='test-support/r5-current-phase-compiler-history/v14-source/'
V14_MEMBER=V14_ROOT+COMPILER
V13_COMPILER='d9fb8b1f2fb706afd688e59f1d186ee26aa75e1bef396d071e9b0ce4c700c576'
V13_ROOT='test-support/r5-n07-compiler-history/v13-source/'
V13_MEMBER=V13_ROOT+COMPILER
V12_COMPILER='ac4cc4180b1d4225b36252080245c5afd6824aaae5624b784b06e49a763bf772'
V12_ROOT='test-support/r5-verifier-scan-history/v12-source/'
V12_MEMBER=V12_ROOT+COMPILER
V12_PREFIX=V12_ROOT+'scripts/qualify-work-graph-prefix.py'
V12_PREFIX_SHA256='ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab'
V11_COMPILER='226f4897a5e8edd0ffe460426a9b2995cd5f2bcfb169b68978ae727d065f685b'
V11_MEMBER='test-support/r5-native-owner-profile-history/14ed-source/skills/implementaudit/scripts/compile-work-graph.py'
# Exact historical V9-V10 compiler (the 8754 bytes), kept as an explicit retained member.
V10_COMPILER='cfaea1e33fdbcdda6c883c0a1883673166f7feefedfd29d509f90288664ff7a6'
V10_MEMBER='test-support/r5-dg17-composed-compiler-history/8754-source/'+COMPILER
V10_TUPLE='632387df40ca20b0714752b8407cb0b0c6b805f468340148ae681016afdb285f'  # sha256 of the integrated V10 _selection literal
V10_LOADER=(59606,'eba57563d794e86dfd2429b9ba75ebe5e77f226bd527a9becea6386b2f641554')
# Exact Commission03 historical context; the complementary current tuple is separate.
COMMISSION03_CORE_PIN=(262017, '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8')
COMMISSION03_LOADER_PIN=(102581, '7015bc3b70b9c9a9c0d6efb70883b727be1fce58608ba62c1936bbb133bf0002')
COMMISSION03_HISTORY_MEMBER='test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py'
BUILDER='scripts/package-contract.py'
WRAPPER='scripts/build-release-asset.sh'
TRIFECTA_PROGRAMS={
 BUILDER:'8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0',
 WRAPPER:'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909',
}
# Exact historical R5 base (V1-V9) and the separately named current V10 base.
OLD_BASE=('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-python312.json',8304,
 '15e71318bfb65427e5f5bb49bd0a7e6f5cf4460618ef1b64d3d598b447646e97','ed7a1b3cc5d02660b6fef32a40a99d51e41ee3cf302a56548de8a4aca0c03960')
NEW_BASE=('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-budget5-builder-python312.json',8304,
 '5963c8779ebc1717fd120f44ab21b10386e86e3afe66c644526fe4cc9d7bbc26','506d52a9e12261c295a1bf0fe16e4cf4c382ec06335feeb8806f404396568c1f')
SCAN_BASE=('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-scan-repaired-python312.json',8290,
 'bdd38d50c9c261ebf0d28f335042317675ab9a59f6df8755a9221dedde516df4','af3f496ea9803e0f92e9ef6ce0e01b3f9153a811f578ccdf6d334d8e08da9b92')
# The final shared-successor base: the scan-repaired selection with the current builder.
FINAL_BASE=('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-final-successor-python312.json',8290,
 'daed0c51b9006ca1b2b4fc8ee824b39d793b70aa2e9b1692983ce4308f0536cb','3b631cf230b59df6f443ca3daa63ae449f050c8da67d1a0e7f8a39cd47086564')
# The Stage-B base: the final shared-successor selection with the current builder.
STAGE_B_BASE=('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-stage-b-compiler-python312.json',8290,
 '0c804b674fb19d476f711176d337310d69c5aecc33a9a9b4a1ae97abdf7527cb','0310b26990bf95ee67a143c3378ef315cbef92b1d70ca9d7cb0929d5b03c0854')
V9_TUPLE='715625ea17e5c3084a24d71a7c3d3f3a7aa9a7e71e99bdea8ac769545faa17e9'  # sha256 of the baseline 8754 V9 _selection literal
sha=lambda b:hashlib.sha256(b).hexdigest()
PRE_F_MEMBERS=None

def load(p,name):
 m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
 exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m

def literal(value):
 if hasattr(value,'items'):return {k:literal(v) for k,v in value.items()}
 if isinstance(value,(tuple,list)):return tuple(literal(v) for v in value)
 return value

class OmittedHistoryCases(unittest.TestCase):
 def test_donor_member_preserves_exact_bytes_and_mode(self):
  raw, mode = read_omitted_history(CHECKOUT, V12_PREFIX, V12_PREFIX_SHA256)
  self.assertEqual((sha(raw), mode), (V12_PREFIX_SHA256, 0o644))
  with self.assertRaisesRegex(ValueError, 'selected retained fixture digest'):
   read_omitted_history(CHECKOUT, V12_PREFIX, '0' * 64)

 def test_paths_outside_incoming_history_do_not_fall_back(self):
  for path in (LOADER, V10_MEMBER, V12_ROOT + '../escape.py'):
   with self.subTest(path=path), self.assertRaises(FileNotFoundError):
    read_omitted_history(CHECKOUT, path)
  with tempfile.TemporaryDirectory() as temporary, self.assertRaises(FileNotFoundError):
   read_omitted_history(Path(temporary), V12_PREFIX)


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class SourceReceiving(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='c5-current-source-only-')
  self.addCleanup(self.temp.cleanup)
  self.parent=Path(self.temp.name);self.source=self.parent/'source'
  L=load(ROOT/LOADER,'declared_current_loader');F=load(ROOT/'tests/c5-selected-source-fixture.py','declared_fixture')
  names={LOADER,'scripts/qualify-work-graph-c5-setup.py','tests/c5-selected-source-fixture.py', 'tests/retained_history_fixture.py'}
  names.add('test-support/r5-continuity-compiler-history/MANIFEST.json')
  names.add('test-support/r5-dg17-composed-compiler-history/MANIFEST.json')
  names.add('test-support/r5-native-owner-profile-history/MANIFEST.json')
  for mode in ('R5_CURRENT_V4','R5_RETAINED_V3','R5_CURRENT_BUILDER_V10','R5_CURRENT_COMPILER_V11','R5_CURRENT_COMPILER_V12'):
   plan,base=F.selected_plan(L,mode);names.update(row['source'] for row in plan.values())
   s=json.loads((ROOT/base).read_bytes());names.update(s['programs']);names.update(s['payload_sources'])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_DG17_COMPOSED_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET5_BUILDER_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_STAGE_B_COMPILER_SOURCE_REVISION)[0])
  pins,base,*_=L._selection(L.R5_HOSTED_PROFILE,L.R5_CANONICAL02_RUNTIME_SOURCE_REVISION)
  names.update(pins)
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_HOST02_RUNTIME_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_IMAGE23_RUNTIME_SOURCE_REVISION)[0])
  names.update(L._selection(L.R5_HOSTED_PROFILE,L.R5_SSS_PACKAGE_SOURCE_REVISION)[0])
  selected=json.loads((ROOT/base).read_bytes());names.update(selected['programs']);names.update(selected['payload_sources'])
  names.add(V12_ROOT+BUILDER)
  names.add(V12_ROOT+LOADER)
  names.add(V13_ROOT+LOADER)
  names.add(V14_ROOT+LOADER)
  names.add(V15_ROOT+LOADER)
  names.add(V16_ROOT+LOADER)
  names.add(V17_ROOT+LOADER)
  names.add(V18_ROOT+LOADER)
  names.add(V20_ROOT+LOADER)
  names.add('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-final-successor-python312.json')
  names.add('fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-final-successor-execution-profile.json')
  names.add('fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-scan-repaired-python312.json')
  names.add('fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-scan-repaired-execution-profile.json')
  names.add('test-support/r5-shared-successor-prefix-history/v16-source/scripts/qualify-work-graph-prefix.py')
  for attr in F.HISTORIES:names.update(row[0] for row in getattr(L,attr,{}).values())
  for attr in ('R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_MEMBER','R5_RUNTIME_DEFAULT_ACL_EXECUTOR_MEMBER','R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_MEMBER'):names.add(getattr(L,attr))
  archived=PRE_F_MEMBERS if PRE_F_MEMBERS is not None else F.pre_f_members(CHECKOUT)
  for name in sorted(names):
   p=self.source/name;p.parent.mkdir(parents=True,exist_ok=True)
   if name in archived:
    raw,mode=archived[name]
   else:
    try:
     raw=retained_source(name).read_bytes();mode=retained_source(name).stat().st_mode&0o777
    except FileNotFoundError:
     raw,mode=read_omitted_history(ROOT,name)
   p.write_bytes(raw);p.chmod(mode)
  self.S=load(self.source/'scripts/qualify-work-graph-c5-setup.py','actual_hosted_reader')

 def current(self):return self.S.hosted_current_owner(self.source)

 def actual_state(self,engine,root=None):
  root=self.source if root is None else root
  names=set(engine.B.SPEC['programs'])|set(engine.B.SPEC['payload_sources'])
  return {'files':{n:{'sha256':sha((root/n).read_bytes())} for n in names}}

 def engine(self,revision_name,name='selected_revision_loader'):
  L=load(self.source/LOADER,name);return L,L._Engine(L.R5_HOSTED_PROFILE,source_revision=getattr(L,revision_name))

 def test_source_fixture_preserves_retained_prefix(self):
  path=self.source/V12_PREFIX
  self.assertEqual((sha(path.read_bytes()),path.stat().st_mode&0o777), (V12_PREFIX_SHA256,0o644))

 def test_f_composed_source_loads_separately_from_its_preimages(self):
  L=load(ROOT/LOADER,'f_composed_source_loader')
  pins,base,_,_,origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_F_CURRENT_SOURCE_REVISION)
  prior=L._selection(L.R5_HOSTED_PROFILE,L.R5_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_REVISION)
  self.assertEqual(set(pins),set(prior[0]))
  self.assertEqual({name for name in pins if pins[name]!=prior[0][name]}, {L.COMPILER,L.COMPLETION})
  self.assertEqual((base,origins),(prior[1],prior[4]))
  with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
   L._selection(L.CURRENT_PROFILE,L.R5_F_CURRENT_SOURCE_REVISION)
  self.check_composed_source(L,pins,base,budget6=False)

 def test_budget6_source_accepts_only_its_current_builder(self):
  L=load(ROOT/LOADER,'budget6_source_loader')
  pins,base,provider,execution,origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET6_SOURCE_REVISION)
  prior,old_base,old_provider,old_execution,old_origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_F_CURRENT_SOURCE_REVISION)
  self.assertEqual(provider,old_provider)
  self.assertEqual({n:v for n,v in pins.items() if n not in (base,execution)},
                   {n:v for n,v in prior.items() if n not in (old_base,old_execution)})
  with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
   L._selection(L.CURRENT_PROFILE,L.R5_BUDGET6_SOURCE_REVISION)
  self.check_composed_source(L,pins,base,budget6=True)

 def test_route_ref_source_accepts_only_its_current_builder(self):
  L=load(ROOT/LOADER,'route_ref_source_loader')
  pins,base,provider,execution,origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_ROUTE_REF_SOURCE_REVISION)
  prior,old_base,old_provider,old_execution,old_origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET6_SOURCE_REVISION)
  self.assertEqual(provider,old_provider)
  self.assertEqual({n:v for n,v in pins.items() if n not in (base,execution)},
                   {n:v for n,v in prior.items() if n not in (old_base,old_execution)})
  with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
   L._selection(L.CURRENT_PROFILE,L.R5_ROUTE_REF_SOURCE_REVISION)
  self.check_composed_source(L,pins,base,budget6=True,route_ref=True)

 def test_sss_package_source_preserves_frozen_v31_and_refuses_mixed_builder(self):
  L=load(ROOT/LOADER,'sss_package_source_declarations')
  pins,base,provider,execution,origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_SSS_PACKAGE_SOURCE_REVISION)
  prior,old_base,old_provider,old_execution,old_origins=L._selection(L.R5_HOSTED_PROFILE,L.R5_ROUTE_REF_SOURCE_REVISION)
  self.assertEqual(provider,old_provider)
  self.assertEqual({n:v for n,v in pins.items() if n not in (base,execution)},
                   {n:v for n,v in prior.items() if n not in (old_base,old_execution)})
  self.assertEqual(dict(origins),dict(old_origins,base_actual_member=base))
  with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
   L._selection(L.CURRENT_PROFILE,L.R5_SSS_PACKAGE_SOURCE_REVISION)
  frozen_path=self.parent/'v31-loader.py';frozen_path.write_bytes(V31_LOADER_BYTES)
  frozen=load(frozen_path,'immutable_v31_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  self.assertEqual(literal(L._selection(L.R5_HOSTED_PROFILE,L.R5_ROUTE_REF_SOURCE_REVISION)),
                   literal(frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_ROUTE_REF_SOURCE_REVISION)))
  root=self.parent/'sss-current';setup='scripts/qualify-work-graph-c5-setup.py'
  selection=json.loads((ROOT/base).read_bytes())
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,*prior,*selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # This remains the frozen SSS subject, not current BWP under an old name.
  for name,raw in V36_SOURCE_BYTES.items():(root/name).write_bytes(raw)
  L=load(root/LOADER,'sss_package_source_loader')
  read=load(root/setup,'sss_package_source_receiver').hosted_current_owner
  calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):
   calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  current=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_SSS_PACKAGE_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(ROOT/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  self.assertEqual(current.B.SPEC['programs'][BUILDER],sha(V36_SOURCE_BYTES[BUILDER]))
  self.assertEqual(read(root).B.SPEC,current.B.SPEC)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  original_builder=(root/BUILDER).read_bytes()
  (root/BUILDER).write_bytes(V31_BUILDER_BYTES)
  with self.assertRaisesRegex(ValueError,'original producer source differs: scripts/package-contract.py'):
   current.B._producer_contract(self.actual_state(current,root))
  (root/BUILDER).write_bytes(original_builder)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  original_loader=(root/LOADER).read_bytes()
  (root/LOADER).write_bytes(V31_LOADER_BYTES)
  (root/BUILDER).write_bytes(V31_BUILDER_BYTES)
  retained=read(root);retained.B._producer_contract(self.actual_state(retained,root));retained.CHECK()
  (root/BUILDER).write_bytes(original_builder)
  with self.assertRaisesRegex(ValueError,'original producer source differs: scripts/package-contract.py'):
   retained.B._producer_contract(self.actual_state(retained,root))
  (root/LOADER).write_bytes(original_loader)
  read(root).CHECK()

 def check_composed_source(self,L,pins,base,*,budget6,route_ref=False):
  root=self.parent/'composed'
  setup='scripts/qualify-work-graph-c5-setup.py'
  selection=json.loads((ROOT/base).read_bytes())
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,*selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # These are genuine V29/V30/V31 populations, including their original compiler.
  retained=(ROOT/'fixtures/work-graph-c5-inputs/r5-current-f-compiler-v29-v31.py.txt').read_bytes()
  self.assertEqual((len(retained),sha(retained)),
                   (261675,'4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265'))
  (root/COMPILER).write_bytes(retained)
  if route_ref:
   self.assertEqual((len(V31_LOADER_BYTES),sha(V31_LOADER_BYTES)),
                    (94468,'eb10c93b0921db32dd2bd5d9156bed566dbbde0fb470fb698042fa11013da595'))
   (root/LOADER).write_bytes(V31_LOADER_BYTES)
   builder=(ROOT/'fixtures/work-graph-c5-inputs/r5-package-contract-v32.py.txt').read_bytes()
   self.assertEqual(sha(builder),'274f990d8c9688cc5ebcd471a069bf4138a78c07e233659f578e07a7f284f4d3')
   (root/'scripts/package-contract.py').write_bytes(builder)
  (root/L.COMPLETION).write_bytes(V36_SOURCE_BYTES[L.COMPLETION])
  (root/WRAPPER).write_bytes(V36_SOURCE_BYTES[WRAPPER])
  if budget6 and not route_ref:
   self.assertEqual(sha(V30_LOADER_BYTES),'d557ff47b0bc52027237d813ce97e3f0dc9455280f86cc51bb69206f6bd5dbcb')
   (root/LOADER).write_bytes(V30_LOADER_BYTES)
  if route_ref:
   (root/LOADER).write_bytes(V31_LOADER_BYTES)
  if not budget6:
   # Use the immutable V29 loader, never the successor reader masquerading as V29.
   raw=V29_LOADER_BYTES
   self.assertEqual((len(raw),sha(raw)),(91684,'68fbb5db2e73d33b02550b0a298ce028a537ba703eb6d0cd866cf1e66dc1bf6c'))
   (root/LOADER).write_bytes(raw)
  read=load(root/setup,'f_composed_source_observer').hosted_current_owner
  actual=read(root)
  self.assertEqual({name:sha(actual.SOURCES[name][0]) for name in pins},dict(pins))
  self.assertEqual(actual.Q.LOADED_COMPILER,(root/L.COMPILER).read_bytes())
  new=builder if route_ref else V30_BUILDER_BYTES
  old=V30_BUILDER_BYTES if route_ref else (self.source/BUILDER).read_bytes()
  self.assertNotEqual(sha(old),sha(new))
  (root/BUILDER).write_bytes(old if budget6 else new)
  with self.assertRaisesRegex(ValueError,'original producer source differs: scripts/package-contract.py'):
   actual.B._producer_contract(self.actual_state(actual,root))
  (root/BUILDER).write_bytes(new if budget6 else old)
  actual.B._producer_contract(self.actual_state(actual,root))
  for name in (L.COMPILER,L.COMPLETION):
   current=(root/name).read_bytes()
   (root/name).write_bytes((self.source/name).read_bytes())
   with self.subTest(name=name),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+name):
    read(root)
   (root/name).write_bytes(current)
  read(root).CHECK()

 def bwp_source_copy(self):
  L=load(ROOT/LOADER,'bwp_current_source_declarations')
  pins,base,_,_,_=L._selection(L.R5_HOSTED_PROFILE,L.R5_BWP_UNRESOLVED_SOURCE_REVISION)
  selection=json.loads((ROOT/base).read_bytes())
  setup='scripts/qualify-work-graph-c5-setup.py';root=self.parent/'bwp-current'
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,
           *selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # This test subject remains V37 after the current source acquires a successor.
  for name,raw in V37_SOURCE_BYTES.items():(root/name).write_bytes(raw)
  L=load(root/LOADER,'bwp_current_source_loader')
  S=load(root/setup,'bwp_current_source_receiver')
  return root,L,S

 def test_bwp_successor_preserves_every_frozen_v36_selection(self):
  L=load(ROOT/LOADER,'bwp_contract_declarations')
  path=self.parent/'v36-loader.py';path.write_bytes(V36_SOURCE_BYTES[LOADER])
  frozen=load(path,'immutable_v36_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      with self.assertRaises(ValueError) as refused:L._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(error))
     else:self.assertEqual(literal(L._selection(profile,revision)),expected)
  prior=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_SSS_PACKAGE_SOURCE_REVISION)
  current=L._selection(L.R5_HOSTED_PROFILE,L.R5_BWP_UNRESOLVED_SOURCE_REVISION)
  self.assertEqual(set(current[0]),set(prior[0]))
  self.assertEqual({n for n in current[0] if current[0][n]!=prior[0][n]}, {L.COMPILER,L.COMPLETION})
  self.assertEqual(literal(current[1:]),literal(prior[1:]))
  for profile in profiles:
   if profile!=L.R5_HOSTED_PROFILE:
    with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
     L._selection(profile,L.R5_BWP_UNRESOLVED_SOURCE_REVISION)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-bwp-successor')

 def test_bwp_current_reader_captures_actual_source_and_refuses_drift(self):
  root,L,S=self.bwp_source_copy();calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_BWP_UNRESOLVED_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  current=S.hosted_current_owner(root)
  pins=L.R5_BWP_UNRESOLVED_PINS
  self.assertEqual({n:sha(current.SOURCES[n][0]) for n in pins},dict(pins))
  self.assertEqual(current.Q.LOADED_COMPILER,V37_SOURCE_BYTES[L.COMPILER])
  self.assertEqual(current.SOURCES[L.COMPLETION][0],(ROOT/L.COMPLETION).read_bytes())
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(ROOT/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  for name in (L.COMPILER,L.COMPLETION):
   with self.subTest(member=name):
    captured=S.hosted_current_owner(root);raw=(root/name).read_bytes()
    (root/name).write_bytes(raw+b'\n# unreviewed member drift\n')
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+name):
     S.hosted_current_owner(root)
    (root/name).write_bytes(raw)
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    S.hosted_current_owner(root).CHECK()
  raw=(root/LOADER).read_bytes()
  self.assertEqual({'bytes':len(raw),'sha256':sha(raw)},S.HOSTED_R5_BWP_UNRESOLVED_LOADER_PIN)
  (root/LOADER).write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'hosted current loader pin differs'):S.hosted_current_owner(root)
  (root/LOADER).write_bytes(raw);S.hosted_current_owner(root).CHECK()

 def test_bwp_and_frozen_sss_refuse_each_mixed_member_independently(self):
  root,L,S=self.bwp_source_copy()
  current={name:(root/name).read_bytes() for name in V36_SOURCE_BYTES}
  for name in (L.COMPILER,L.COMPLETION):
   with self.subTest(direction='old-member-in-bwp',member=name):
    (root/name).write_bytes(V36_SOURCE_BYTES[name])
    with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+name):
     S.hosted_current_owner(root)
    (root/name).write_bytes(current[name]);S.hosted_current_owner(root).CHECK()
  # Old V36 cannot silently acquire the current BWP source either.
  (root/LOADER).write_bytes(V36_SOURCE_BYTES[LOADER])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):
   S.hosted_current_owner(root)
  for name,raw in V36_SOURCE_BYTES.items():(root/name).write_bytes(raw)
  frozen=S.hosted_current_owner(root);frozen.CHECK()
  frozen.B._producer_contract(self.actual_state(frozen,root))
  for name in (L.COMPILER,L.COMPLETION):
   with self.subTest(direction='bwp-member-in-v36',member=name):
    (root/name).write_bytes(current[name])
    with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+name):
     S.hosted_current_owner(root)
    (root/name).write_bytes(V36_SOURCE_BYTES[name]);S.hosted_current_owner(root).CHECK()

 def trifecta_source_copy(self):
  L=load(ROOT/LOADER,'trifecta_current_source_declarations')
  pins,base,_,_,_=L._selection(L.R5_HOSTED_PROFILE,L.R5_TRIFECTA_METADATA_SOURCE_REVISION)
  prior=L._selection(L.R5_HOSTED_PROFILE,L.R5_BWP_UNRESOLVED_SOURCE_REVISION)
  selection=json.loads((ROOT/base).read_bytes())
  setup='scripts/qualify-work-graph-c5-setup.py';root=self.parent/'trifecta-current'
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,*prior[0],
           *selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # Preserve the exact V38 test subject after the current source acquires V39.
  for logical,member in ((LOADER,'r5-load-work-graph-c5-executor-trifecta-v38.py.txt'),
                         (COMPILER,'r5-bwp-compiler-v37-v38.py.txt'),
                         (BUILDER,'r5-package-contract-trifecta-v38.py.txt'),
                         (WRAPPER,'r5-build-release-asset-trifecta-v38.sh.txt')):
   (root/logical).write_bytes((ROOT/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  (root/L.COMPLETION).write_bytes(V37_SOURCE_BYTES[L.COMPLETION])
  return root,load(root/LOADER,'trifecta_current_source_loader'),load(root/setup,'trifecta_current_source_receiver')

 def recurrence_source_copy(self):
  L=load(ROOT/LOADER,'recurrence_source_declarations')
  pins,base,_,_,_=L._selection(L.R5_HOSTED_PROFILE,L.R5_R0007_RECURRENCE_SOURCE_REVISION)
  selection=json.loads((ROOT/base).read_bytes())
  setup='scripts/qualify-work-graph-c5-setup.py';root=self.parent/'recurrence-current'
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,
           *selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # V41 is a frozen merge-parent subject; the merged receiver keeps its held pair.
  for name in sorted(members-{setup}):(root/name).write_bytes(V41_SUBJECT_BYTES(name))
  # The complete historical subject also retains the current-main V41 wrapper/owner tuple.
  for name,raw in V41_SOURCE_BYTES.items():self.assertEqual((root/name).read_bytes(),raw)
  return root,load(root/LOADER,'recurrence_current_loader'),load(root/setup,'recurrence_current_receiver')

 def test_recurrence_successor_preserves_every_v38_selection_and_held_pair(self):
  L=load(ROOT/LOADER,'recurrence_contract_declarations')
  path=self.parent/'v38-loader.py';path.write_bytes(V38_SOURCE_BYTES[LOADER])
  frozen=load(path,'immutable_v38_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      with self.assertRaises(ValueError) as refused:L._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(error))
     else:self.assertEqual(literal(L._selection(profile,revision)),expected)
  path=self.parent/'v38-setup.py';path.write_bytes(V38_QUALIFIER_BYTES)
  old_setup=load(path,'immutable_v38_held_pairs');new_setup=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','recurrence_held_pairs')
  for name in (n for n in vars(old_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(new_setup,name),getattr(old_setup,name),name)
  prior=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_TRIFECTA_METADATA_SOURCE_REVISION)
  current=L._selection(L.R5_HOSTED_PROFILE,L.R5_R0007_RECURRENCE_SOURCE_REVISION)
  self.assertEqual(set(current[0]),set(prior[0]))
  self.assertEqual({name for name in current[0] if current[0][name]!=prior[0][name]}, {L.COMPILER})
  self.assertEqual(literal(current[1:]),literal(prior[1:]))
  for profile in profiles:
   if profile!=L.R5_HOSTED_PROFILE:
    with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
     L._selection(profile,L.R5_R0007_RECURRENCE_SOURCE_REVISION)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-recurrence-successor')

 def test_recurrence_current_reader_binds_actual_source_and_refuses_drift(self):
  root,L,S=self.recurrence_source_copy();calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_R0007_RECURRENCE_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  current=S.hosted_current_owner(root)
  self.assertEqual({n:sha(current.SOURCES[n][0]) for n in L.R5_R0007_RECURRENCE_PINS},dict(L.R5_R0007_RECURRENCE_PINS))
  self.assertEqual(current.Q.LOADED_COMPILER,V41_SUBJECT_BYTES(L.COMPILER))
  self.assertEqual(sha(current.Q.LOADED_COMPILER),'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')
  self.assertNotEqual(current.Q.LOADED_COMPILER,(ROOT/L.COMPILER).read_bytes())
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],V41_SUBJECT_BYTES(L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER))
  self.assertEqual(current.Q.LOADED_COMPILER,V41_SOURCE_BYTES[L.COMPILER])
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(ROOT/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  for name in (L.COMPILER,LOADER):
   with self.subTest(member=name):
    captured=S.hosted_current_owner(root);path=root/name;raw=path.read_bytes()
    path.write_bytes(bytes([raw[0]^1])+raw[1:]);self.assertEqual(path.stat().st_size,len(raw))
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    expected='hosted current loader pin differs' if name==LOADER else 'Unsupported fixed C5 execution member: '+name
    with self.assertRaisesRegex(ValueError,expected):S.hosted_current_owner(root)
    path.write_bytes(raw)
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    S.hosted_current_owner(root).CHECK()
  raw=(root/LOADER).read_bytes()
  self.assertEqual({'bytes':len(raw),'sha256':sha(raw)},S.HOSTED_R5_R0007_RECURRENCE_LOADER_PIN)

 def test_recurrence_and_frozen_v38_refuse_mixed_compiler(self):
  root,L,S=self.recurrence_source_copy()
  current=(root/L.COMPILER).read_bytes()
  (root/L.COMPILER).write_bytes(V38_SOURCE_BYTES[L.COMPILER])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.COMPILER):S.hosted_current_owner(root)
  (root/L.COMPILER).write_bytes(current);S.hosted_current_owner(root).CHECK()
  (root/LOADER).write_bytes(V38_SOURCE_BYTES[LOADER])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.COMPILER):S.hosted_current_owner(root)
  (root/L.COMPILER).write_bytes(V38_SOURCE_BYTES[L.COMPILER])
  frozen=S.hosted_current_owner(root);frozen.B._producer_contract(self.actual_state(frozen,root));frozen.CHECK()


 def commission03_source_copy(self):
  # Immutable V43 source bytes/modes were received before the dispatch fence.
  root=self.parent/'commission03-historical'
  for name,(raw,mode) in V43_SOURCE_MEMBERS.items():
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(raw);target.chmod(mode)
  setup='scripts/qualify-work-graph-c5-setup.py'
  return root,load(root/LOADER,'commission03_historical_loader'),load(root/setup,'commission03_historical_receiver')

 def test_commission03_preserves_every_v42_selection_and_held_pair(self):
  root,L,new_setup=self.commission03_source_copy()
  path=self.parent/'v42-loader.py';path.write_bytes(V42_SOURCE_BYTES[LOADER])
  frozen=load(path,'immutable_v42_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  accepted=refused=0
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      refused+=1
      with self.assertRaises(ValueError) as failure:L._selection(profile,revision)
      self.assertEqual(str(failure.exception),str(error))
     else:
      accepted+=1;self.assertEqual(literal(L._selection(profile,revision)),expected)
  self.assertEqual((len(profiles),len(revisions),accepted,refused),(7,49,57,286))
  path=self.parent/'v42-setup.py';path.write_bytes(V42_QUALIFIER_BYTES)
  old_setup=load(path,'immutable_v42_held_pairs')
  held=[name for name in vars(old_setup) if name.endswith('LOADER_PIN')]
  self.assertEqual(len(held),34)
  for name in held:self.assertEqual(getattr(new_setup,name),getattr(old_setup,name),name)
  self.assertEqual(len([n for n in vars(new_setup) if n.endswith('LOADER_PIN')]),35)
  revision=L.R5_COMMISSION03_CLOSURE_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_COMMISSION03_CLOSURE_SOURCE_20261208_V43')
  current=L._selection(L.R5_HOSTED_PROFILE,revision)
  prior=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION)
  self.assertEqual(set(current[0]),set(prior[0]))
  self.assertEqual({n for n in current[0] if current[0][n]!=prior[0][n]},{L.COMPILER})
  self.assertEqual(current[0][L.COMPILER],COMMISSION03_CORE_PIN[1])
  self.assertEqual(literal(current[1:]),literal(prior[1:]))
  self.assertEqual(dict(L.R5_PRE_COMMISSION03_COMPILER_PHYSICAL_HISTORY),
      {L.COMPILER:(COMMISSION03_HISTORY_MEMBER,'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')})
  for profile in profiles:
   if profile!=L.R5_HOSTED_PROFILE:
    with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
     L._selection(profile,revision)
  self.assertEqual(len({v for n,v in vars(L).items() if n.endswith('SOURCE_REVISION') and type(v) is str}),49)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-commission03-successor')

 def test_commission03_current_reader_and_retained_v42_bind_distinct_compilers(self):
  root,L,S=self.commission03_source_copy();calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_COMMISSION03_CLOSURE_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  current=S.hosted_current_owner(root)
  self.assertEqual({n:sha(current.SOURCES[n][0]) for n in L.R5_COMMISSION03_CLOSURE_PINS},dict(L.R5_COMMISSION03_CLOSURE_PINS))
  self.assertEqual((len(current.Q.LOADED_COMPILER),sha(current.Q.LOADED_COMPILER)),COMMISSION03_CORE_PIN)
  self.assertEqual(current.Q.LOADED_COMPILER,(root/L.COMPILER).read_bytes())
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(root/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  self.assertEqual({'bytes':COMMISSION03_LOADER_PIN[0],'sha256':COMMISSION03_LOADER_PIN[1]},
                   S.HOSTED_R5_COMMISSION03_CLOSURE_LOADER_PIN)
  self.assertEqual((len((root/LOADER).read_bytes()),sha((root/LOADER).read_bytes())),COMMISSION03_LOADER_PIN)
  for revision in (L.R5_R0007_RECURRENCE_SOURCE_REVISION,L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION):
   with self.subTest(revision=revision):
    retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=revision).load()
    self.assertEqual(retained.Q.LOADED_COMPILER,V42_SOURCE_BYTES[L.COMPILER])
    self.assertNotEqual(retained.Q.LOADED_COMPILER,current.Q.LOADED_COMPILER)
    retained.CHECK()
  self.assertEqual((root/COMMISSION03_HISTORY_MEMBER).read_bytes(),V42_SOURCE_BYTES[L.COMPILER])

 def test_commission03_captured_sources_refuse_same_size_drift(self):
  root,L,S=self.commission03_source_copy()
  pins,base,_,execution,_=L._selection(L.R5_HOSTED_PROFILE,L.R5_COMMISSION03_CLOSURE_SOURCE_REVISION)
  for name in (L.COMPILER,LOADER,base,execution):
   with self.subTest(member=name):
    captured=S.hosted_current_owner(root);path=root/name;raw=path.read_bytes()
    path.write_bytes(bytes([raw[0]^1])+raw[1:]);self.assertEqual(path.stat().st_size,len(raw))
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    expected='hosted current loader pin differs' if name==LOADER else 'Unsupported fixed C5 execution member: '+name
    with self.assertRaisesRegex(ValueError,expected):S.hosted_current_owner(root)
    path.write_bytes(raw)
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    S.hosted_current_owner(root).CHECK()

 def test_commission03_and_v42_refuse_mixed_or_changed_compiler_contexts(self):
  root,L,S=self.commission03_source_copy();compiler=root/L.COMPILER
  new=compiler.read_bytes();current_loader=(root/LOADER).read_bytes()
  compiler.write_bytes(V42_SOURCE_BYTES[L.COMPILER])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.COMPILER):
   S.hosted_current_owner(root)
  compiler.write_bytes(new);S.hosted_current_owner(root).CHECK()
  (root/LOADER).write_bytes(V42_SOURCE_BYTES[LOADER])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.COMPILER):
   S.hosted_current_owner(root)
  compiler.write_bytes(V42_SOURCE_BYTES[L.COMPILER]);S.hosted_current_owner(root).CHECK()
  compiler.write_bytes(new);(root/LOADER).write_bytes(current_loader)
  current=S.hosted_current_owner(root);current.CHECK()
  retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION).load()
  path=root/COMMISSION03_HISTORY_MEMBER;raw=path.read_bytes()
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):retained.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION)
  current.CHECK()
  path.write_bytes(raw)
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):retained.CHECK()
  L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION).load().CHECK()

 def test_commission03_refuses_changed_producer_and_payload_population(self):
  root,L,S=self.commission03_source_copy();current=S.hosted_current_owner(root)
  path=root/WRAPPER;raw=path.read_bytes();path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+WRAPPER+'$'):
   current.B._producer_contract(self.actual_state(current,root))
  path.write_bytes(raw);current.B._producer_contract(self.actual_state(current,root))
  missing=self.actual_state(current,root)
  missing['files'].pop('skills/implementaudit/scripts/validate-audit-implement-return.py')
  added=self.actual_state(current,root)
  added['files']['skills/implementaudit/scripts/unselected-owner.py']={'sha256':'0'*64}
  for state in (missing,added):
   with self.assertRaisesRegex(ValueError,'C5 actual package source selector population differs'):
    current.B._producer_contract(state)


 def release_identity_source_copy(self):
  L=load(ROOT/LOADER,'release_identity_source_declarations')
  pins,base,_,_,_=L._selection(L.R5_HOSTED_PROFILE,L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION)
  prior=L._selection(L.R5_HOSTED_PROFILE,L.R5_R0007_RECURRENCE_SOURCE_REVISION)
  selection=json.loads((ROOT/base).read_bytes())
  setup='scripts/qualify-work-graph-c5-setup.py';root=self.parent/'release-identity-current'
  members={LOADER,setup,L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*pins,*prior[0],
           *selection['programs'],*selection['payload_sources']}
  for name in sorted(members):
   target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  # V42 remains its exact frozen loader/compiler/release-wrapper context.
  (root/BUILDER).write_bytes(SUBJECT_BYTES("40935d69320e16aa7ec1e487df41bc7e3fdad272",BUILDER))
  for name,raw in V42_SOURCE_BYTES.items():(root/name).write_bytes(raw)
  return root,load(root/LOADER,'release_identity_current_loader'),load(root/setup,'release_identity_current_receiver')

 def test_release_identity_successor_preserves_every_v41_selection_and_held_pair(self):
  L=load(ROOT/LOADER,'release_identity_contract_declarations')
  path=self.parent/'v41-loader.py';path.write_bytes(V41_SOURCE_BYTES[LOADER])
  frozen=load(path,'immutable_v41_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  accepted=refused=0
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      refused+=1
      with self.assertRaises(ValueError) as failure:L._selection(profile,revision)
      self.assertEqual(str(failure.exception),str(error))
     else:
      accepted+=1;self.assertEqual(literal(L._selection(profile,revision)),expected)
  self.assertEqual((len(profiles),len(revisions),accepted,refused),(7,48,56,280))
  setup='scripts/qualify-work-graph-c5-setup.py'
  path=self.parent/'v41-setup.py';path.write_bytes(V41_QUALIFIER_BYTES)
  old_setup=load(path,'immutable_v41_held_pairs');new_setup=load(ROOT/setup,'release_identity_held_pairs')
  held=[name for name in vars(old_setup) if name.endswith('LOADER_PIN')]
  self.assertEqual(len(held),33)
  for name in held:self.assertEqual(getattr(new_setup,name),getattr(old_setup,name),name)
  revision=L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_R0010_RELEASE_IDENTITY_SOURCE_20261207_V42')
  prior,old_base,old_provider,old_execution,old_origins=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_R0007_RECURRENCE_SOURCE_REVISION)
  pins,base,provider,execution,origins=L._selection(L.R5_HOSTED_PROFILE,revision)
  self.assertNotEqual(base,old_base);self.assertNotEqual(execution,old_execution)
  self.assertEqual(provider,old_provider)
  self.assertEqual({n:p for n,p in pins.items() if n not in (base,execution)},
                   {n:p for n,p in prior.items() if n not in (old_base,old_execution)})
  self.assertEqual(set(pins),(set(prior)-{old_base,old_execution})|{base,execution})
  self.assertEqual(dict(origins),dict(old_origins,base_actual_member=base))
  for current_name,old_name in ((base,old_base),(execution,old_execution)):
   current=json.loads((ROOT/current_name).read_bytes());previous=json.loads((ROOT/old_name).read_bytes())
   self.assertEqual(current.pop('authoring_observation'),'PROSPECTIVE_R0010_RELEASE_IDENTITY_SOURCE_NO_EXECUTION_QUALIFICATION')
   previous.pop('authoring_observation')
   if current_name==base:
    self.assertEqual({n for n in current['programs'] if current['programs'][n]!=previous['programs'][n]},{WRAPPER})
    self.assertEqual(current['programs'].pop(WRAPPER),sha((ROOT/WRAPPER).read_bytes()))
    self.assertEqual(previous['programs'].pop(WRAPPER),sha(V41_SOURCE_BYTES[WRAPPER]))
   else:
    self.assertEqual(current.pop('selection_origins'),dict(origins))
    self.assertEqual(previous.pop('selection_origins'),dict(old_origins))
   self.assertEqual(current,previous)
  for profile in profiles:
   if profile!=L.R5_HOSTED_PROFILE:
    with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
     L._selection(profile,revision)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-release-identity-successor')

 def test_release_identity_current_reader_binds_actual_producer_and_prior_runtime(self):
  root,L,S=self.release_identity_source_copy();calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  current=S.hosted_current_owner(root)
  self.assertEqual({n:sha(current.SOURCES[n][0]) for n in L.R5_R0010_RELEASE_IDENTITY_PINS},dict(L.R5_R0010_RELEASE_IDENTITY_PINS))
  self.assertEqual(current.Q.LOADED_COMPILER,V41_SOURCE_BYTES[L.COMPILER])
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(ROOT/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  self.assertEqual(current.B.SPEC['programs'][WRAPPER],sha((root/WRAPPER).read_bytes()))
  self.assertNotEqual((root/WRAPPER).read_bytes(),V41_SOURCE_BYTES[WRAPPER])
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  raw=(root/LOADER).read_bytes()
  self.assertEqual({'bytes':len(raw),'sha256':sha(raw)},S.HOSTED_R5_R0010_RELEASE_IDENTITY_LOADER_PIN)

 def test_release_identity_and_frozen_v38_v41_refuse_mixed_builder(self):
  root,L,S=self.release_identity_source_copy();current=S.hosted_current_owner(root)
  wrapper=root/WRAPPER;new=wrapper.read_bytes()
  wrapper.write_bytes(V41_SOURCE_BYTES[WRAPPER])
  with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+WRAPPER+'$'):
   current.B._producer_contract(self.actual_state(current,root))
  wrapper.write_bytes(new);current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  for label,members in (('V38',V38_SOURCE_BYTES),('V41',V41_SOURCE_BYTES)):
   for name,raw in members.items():(root/name).write_bytes(raw)
   frozen=S.hosted_current_owner(root);frozen.B._producer_contract(self.actual_state(frozen,root));frozen.CHECK()
   with self.subTest(direction='new-builder-in-'+label):
    wrapper.write_bytes(new)
    with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+WRAPPER+'$'):
     frozen.B._producer_contract(self.actual_state(frozen,root))
    wrapper.write_bytes(members[WRAPPER])
    frozen.B._producer_contract(self.actual_state(frozen,root));frozen.CHECK()

 def test_release_identity_captured_selectors_and_loader_refuse_same_size_drift(self):
  root,L,S=self.release_identity_source_copy()
  for name in (L.R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,L.R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,LOADER):
   with self.subTest(member=name):
    captured=S.hosted_current_owner(root);path=root/name;raw=path.read_bytes()
    path.write_bytes(bytes([raw[0]^1])+raw[1:]);self.assertEqual(path.stat().st_size,len(raw))
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    expected='hosted current loader pin differs' if name==LOADER else 'Unsupported fixed C5 execution member: '+name
    with self.assertRaisesRegex(ValueError,expected):S.hosted_current_owner(root)
    path.write_bytes(raw)
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    S.hosted_current_owner(root).CHECK()

 def test_release_identity_refuses_changed_builder_and_payload_population(self):
  root,L,S=self.release_identity_source_copy();current=S.hosted_current_owner(root)
  path=root/WRAPPER;raw=path.read_bytes();path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+WRAPPER+'$'):
   current.B._producer_contract(self.actual_state(current,root))
  path.write_bytes(raw);current.B._producer_contract(self.actual_state(current,root))
  missing=self.actual_state(current,root)
  missing['files'].pop('skills/implementaudit/scripts/validate-audit-implement-return.py')
  added=self.actual_state(current,root)
  added['files']['skills/implementaudit/scripts/unselected-owner.py']={'sha256':'0'*64}
  for state in (missing,added):
   with self.assertRaisesRegex(ValueError,'C5 actual package source selector population differs'):
    current.B._producer_contract(state)

 def test_trifecta_successor_preserves_every_frozen_v37_selection_and_held_pair(self):
  L=load(ROOT/LOADER,'trifecta_contract_declarations')
  path=self.parent/'v37-loader.py';path.write_bytes(V37_SOURCE_BYTES[LOADER])
  frozen=load(path,'immutable_v37_declarations')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      with self.assertRaises(ValueError) as refused:L._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(error))
     else:self.assertEqual(literal(L._selection(profile,revision)),expected)
  setup='scripts/qualify-work-graph-c5-setup.py'
  path=self.parent/'v37-setup.py';path.write_bytes(V37_QUALIFIER_BYTES)
  old_setup=load(path,'immutable_v37_held_pairs');new_setup=load(ROOT/setup,'trifecta_held_pairs')
  for name in (n for n in vars(old_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(new_setup,name),getattr(old_setup,name),name)
  revision=L.R5_TRIFECTA_METADATA_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_TRIFECTA_METADATA_SOURCE_20261206_V38')
  prior,old_base,old_provider,old_execution,old_origins=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_BWP_UNRESOLVED_SOURCE_REVISION)
  pins,base,provider,execution,origins=L._selection(L.R5_HOSTED_PROFILE,revision)
  self.assertNotEqual(base,old_base);self.assertNotEqual(execution,old_execution)
  self.assertEqual(provider,old_provider)
  self.assertEqual({n:p for n,p in pins.items() if n not in (base,execution)},
                   {n:p for n,p in prior.items() if n not in (old_base,old_execution)})
  self.assertNotIn(old_base,pins);self.assertNotIn(old_execution,pins)
  self.assertEqual(dict(origins),dict(old_origins,base_actual_member=base))
  for current_name,old_name in ((base,old_base),(execution,old_execution)):
   current=json.loads((ROOT/current_name).read_bytes());previous=json.loads((ROOT/old_name).read_bytes())
   self.assertEqual(current.pop('authoring_observation'),'PROSPECTIVE_TRIFECTA_METADATA_SOURCE_NO_EXECUTION_QUALIFICATION')
   previous.pop('authoring_observation')
   if current_name==base:
    self.assertEqual({n for n in current['programs'] if current['programs'][n]!=previous['programs'][n]},set(TRIFECTA_PROGRAMS))
    for name,pin in TRIFECTA_PROGRAMS.items():
     self.assertEqual(current['programs'].pop(name),pin);previous['programs'].pop(name)
   else:
    self.assertEqual(current.pop('selection_origins'),dict(origins))
    self.assertEqual(previous.pop('selection_origins'),dict(old_origins))
   self.assertEqual(current,previous)
  for profile in profiles:
   if profile!=L.R5_HOSTED_PROFILE:
    with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
     L._selection(profile,revision)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-trifecta-successor')

 def test_trifecta_current_reader_binds_actual_producers_and_directory_policy(self):
  root,L,S=self.trifecta_source_copy();calls=[];validate=L.validate_git_directory_selection_v1
  def observe(selection):calls.append(selection);return validate(selection)
  L.validate_git_directory_selection_v1=observe
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_TRIFECTA_METADATA_SOURCE_REVISION).load()
  self.assertEqual(len(calls),1)
  current=S.hosted_current_owner(root)
  self.assertEqual({n:sha(current.SOURCES[n][0]) for n in L.R5_TRIFECTA_METADATA_PINS},dict(L.R5_TRIFECTA_METADATA_PINS))
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  self.assertEqual(current.Q.LOADED_COMPILER,V37_SOURCE_BYTES[L.COMPILER])
  self.assertEqual(current.SOURCES[L.COMPLETION][0],V37_SOURCE_BYTES[L.COMPLETION])
  self.assertEqual(current.SOURCES[L.EXECUTOR][0],(ROOT/L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER).read_bytes())
  for name,pin in TRIFECTA_PROGRAMS.items():
   self.assertEqual((current.B.SPEC['programs'][name],sha((root/name).read_bytes())),(pin,pin))
  raw=(root/LOADER).read_bytes()
  self.assertEqual({'bytes':len(raw),'sha256':sha(raw)},S.HOSTED_R5_TRIFECTA_METADATA_LOADER_PIN)
  current.B._producer_contract(self.actual_state(current,root));current.CHECK()

 def test_trifecta_and_frozen_v36_v37_refuse_each_mixed_producer(self):
  root,L,S=self.trifecta_source_copy();current=S.hosted_current_owner(root)
  new={name:(root/name).read_bytes() for name in TRIFECTA_PROGRAMS}
  for name in TRIFECTA_PROGRAMS:
   with self.subTest(direction='old-producer-in-v38',member=name):
    (root/name).write_bytes(V37_SOURCE_BYTES[name])
    with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+name+'$'):
     current.B._producer_contract(self.actual_state(current,root))
    (root/name).write_bytes(new[name])
    current.B._producer_contract(self.actual_state(current,root));current.CHECK()
  for label,members in (('V36',V36_SOURCE_BYTES),('V37',V37_SOURCE_BYTES)):
   for name,raw in members.items():(root/name).write_bytes(raw)
   frozen=S.hosted_current_owner(root);frozen.B._producer_contract(self.actual_state(frozen,root));frozen.CHECK()
   for name in TRIFECTA_PROGRAMS:
    with self.subTest(direction='v38-producer-in-'+label,member=name):
     (root/name).write_bytes(new[name])
     with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+name+'$'):
      frozen.B._producer_contract(self.actual_state(frozen,root))
     (root/name).write_bytes(members[name])
     frozen.B._producer_contract(self.actual_state(frozen,root));frozen.CHECK()

 def test_trifecta_captured_selectors_and_held_loader_refuse_same_size_drift(self):
  root,L,S=self.trifecta_source_copy()
  for name in (L.R5_TRIFECTA_METADATA_BASE_SELECTION,L.R5_TRIFECTA_METADATA_EXECUTION_SELECTION,LOADER):
   with self.subTest(member=name):
    captured=S.hosted_current_owner(root);path=root/name;raw=path.read_bytes()
    path.write_bytes(bytes([raw[0]^1])+raw[1:]);self.assertEqual(path.stat().st_size,len(raw))
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    expected='hosted current loader pin differs' if name==LOADER else 'Unsupported fixed C5 execution member: '+name
    with self.assertRaisesRegex(ValueError,expected):S.hosted_current_owner(root)
    path.write_bytes(raw)
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
    S.hosted_current_owner(root).CHECK()

 def test_trifecta_refuses_changed_producer_and_payload_census(self):
  root,L,S=self.trifecta_source_copy();current=S.hosted_current_owner(root)
  for name in TRIFECTA_PROGRAMS:
   with self.subTest(member=name):
    path=root/name;raw=path.read_bytes();path.write_bytes(bytes([raw[0]^1])+raw[1:])
    with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+name+'$'):
     current.B._producer_contract(self.actual_state(current,root))
    path.write_bytes(raw);current.B._producer_contract(self.actual_state(current,root))
  state=self.actual_state(current,root)
  state['files'].pop('skills/implementaudit/scripts/validate-audit-implement-return.py')
  with self.assertRaisesRegex(ValueError,'C5 actual package source selector population differs'):
   current.B._producer_contract(state)

 def test_historical_wrapper_custody_refuses_same_size_specimen_corruption(self):
  F=load(self.source/'tests/c5-selected-source-fixture.py','frozen_wrapper_fixture')
  path=self.source/WRAPPER;raw=path.read_bytes();expected=F.PRE_F_MEMBERS[WRAPPER]
  self.assertEqual((len(raw),sha(raw),path.stat().st_mode&0o777),expected)
  self.assertNotEqual(raw,(ROOT/WRAPPER).read_bytes())
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'selected member digest'):
   F.read_retained_member(self.source,WRAPPER,expected[1],{})

 def test_actual_current_v11_reader_and_compiler_capture(self):
  # Keep the report ID while checking the active and retained selections.
  L,retained=self.engine('R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION');frozen=retained.load()
  self.assertEqual(sha(frozen.SOURCES[COMPILER][0]),V11_COMPILER)
  frozen.CHECK();self.assertEqual(sha(frozen.Q.LOADED_COMPILER),V11_COMPILER)
  self.assertEqual(dict(L.R5_DG17_OWNER_TEMPORARY_COMPILER_PHYSICAL_HISTORY),{COMPILER:(V11_MEMBER,V11_COMPILER)})
  current=self.current();self.assertEqual(len(current.SOURCES),15)
  self.assertNotIn(OLD_BASE[0],current.SOURCES)
  self.assertNotIn(NEW_BASE[0],current.SOURCES)
  self.assertNotIn(FINAL_BASE[0],current.SOURCES)
  runtime_base='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-stage-b-runtime-canonical02-python312.json'
  self.assertNotIn(STAGE_B_BASE[0],current.SOURCES)
  self.assertEqual((len(current.SOURCES[runtime_base][0]),sha(current.SOURCES[runtime_base][0])),(8310,'f21789841d1e46d27e0779d8de6a829480d5de8e8e5c640e92da20831add1097'))
  self.assertEqual(current.SPEC['selection_origins']['base_actual_member'],runtime_base)
  stage_b=self.engine('R5_STAGE_B_COMPILER_SOURCE_REVISION')[1].load()
  self.assertEqual((len(stage_b.SOURCES[STAGE_B_BASE[0]][0]),sha(stage_b.SOURCES[STAGE_B_BASE[0]][0])),STAGE_B_BASE[1:3])
  self.assertEqual(current.B.SPEC['programs'][BUILDER],STAGE_B_BASE[3])
  self.assertEqual(sha((self.source/BUILDER).read_bytes()),STAGE_B_BASE[3])
  sealed=self.engine('R5_SEALED_QUALIFIER_SOURCE_REVISION')[1]
  self.assertEqual(sha(sealed.sources[FINAL_BASE[0]][0]),FINAL_BASE[2])
  shared=self.engine('R5_SHARED_SUCCESSOR_SOURCE_REVISION')[1]
  self.assertEqual(sha(shared.sources[SCAN_BASE[0]][0]),SCAN_BASE[2])
  current.B._producer_contract(self.actual_state(current))
  self.assertEqual(sha(current.SOURCES[COMPILER][0]),CURRENT)
  current.CHECK()
  self.assertEqual(sha(current.Q.LOADED_COMPILER),CURRENT)
  self.assertEqual(sha((self.source/COMPILER).read_bytes()),CURRENT)
  # Keep the complete prior V23/V22 assertions on their exact named tuples.
  active=current
  current=self.engine('R5_HOST02_RUNTIME_SOURCE_REVISION')[1].load()
  # The retained reader owns V23; the independently named V22 tuple still loads.
  self.assertIn(L.R5_HOST02_RUNTIME_PROVIDER_SELECTION,current.SOURCES)
  self.assertNotIn(L.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,current.SOURCES)
  self.assertEqual(current.SPEC['selection_origins']['provider_actual_member'],L.R5_HOST02_RUNTIME_PROVIDER_SELECTION)
  prior=self.engine('R5_CANONICAL02_RUNTIME_SOURCE_REVISION')[1].load()
  self.assertIn(L.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,prior.SOURCES)
  self.assertNotIn(L.R5_HOST02_RUNTIME_PROVIDER_SELECTION,prior.SOURCES)
  self.assertEqual(prior.SPEC['selection_origins']['provider_actual_member'],L.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION)
  old_provider=json.loads(prior.SOURCES[L.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION][0])
  new_provider=json.loads(current.SOURCES[L.R5_HOST02_RUNTIME_PROVIDER_SELECTION][0])
  old_tuple={**old_provider['native_pins'],**old_provider['startup_pins']}
  new_tuple={**new_provider['native_pins'],**new_provider['startup_pins']}
  self.assertEqual(len(old_tuple),12);self.assertEqual(set(old_tuple),set(new_tuple))
  self.assertEqual([name for name in old_tuple if old_tuple[name]!=new_tuple[name]],['/etc/ld.so.cache'])
  self.assertEqual(old_tuple['/etc/ld.so.cache'],{'bytes': 38836, 'link': None, 'mode': 420, 'resolved': '/etc/ld.so.cache', 'sha256': 'b0b5f4c96e3aedcc1c035c54839b5c39b92ff95a5359726052ba200474f0dc4b'})
  self.assertEqual(new_tuple['/etc/ld.so.cache'],{'bytes': 38396, 'link': None, 'mode': 420, 'resolved': '/etc/ld.so.cache', 'sha256': '347fdaed89f5b040c24b9d44f4b0700e8de4ef0585eb7e3d1ec6d3bdf664cd84'})
  prior.CHECK();current.CHECK()
  self.assertIn(L.R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,active.SOURCES)
  self.assertNotIn(L.R5_HOST02_RUNTIME_PROVIDER_SELECTION,active.SOURCES)
  self.assertNotIn(L.R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,active.SOURCES)
  self.assertEqual(active.SPEC['selection_origins']['provider_actual_member'],L.R5_IMAGE23_RUNTIME_PROVIDER_SELECTION)
  image23_provider=json.loads(active.SOURCES[L.R5_IMAGE23_RUNTIME_PROVIDER_SELECTION][0])
  image23_tuple={**image23_provider['native_pins'],**image23_provider['startup_pins']}
  self.assertEqual(len(image23_tuple),12);self.assertEqual(set(new_tuple),set(image23_tuple))
  self.assertEqual([name for name in new_tuple if new_tuple[name]!=image23_tuple[name]],['/etc/ld.so.cache'])
  self.assertEqual(image23_tuple['/etc/ld.so.cache'],{'bytes': 38836, 'link': None, 'mode': 420, 'resolved': '/etc/ld.so.cache', 'sha256': 'b6068d0301c8b1c9b1cde616fe33aff858dd3fe4bd72ebf0d196a4b7be9312d3'})
  active.CHECK()

 def test_historical_v10_exact_tuple_loads_its_retained_compiler(self):
  # V10 keeps the actual builder base and the 8754 compiler; it never reads the current compiler.
  L,captured=self.engine('R5_BUDGET5_BUILDER_SOURCE_REVISION');E=captured.load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),V10_COMPILER)
  self.assertEqual(sha((self.source/V10_MEMBER).read_bytes()),V10_COMPILER)
  self.assertNotEqual(sha((self.source/COMPILER).read_bytes()),V10_COMPILER)
  self.assertEqual((len(E.SOURCES[NEW_BASE[0]][0]),sha(E.SOURCES[NEW_BASE[0]][0])),NEW_BASE[1:3])
  self.assertEqual(E.B.SPEC['programs'][BUILDER],NEW_BASE[3])
  F=load(self.source/'tests/c5-selected-source-fixture.py','v10_retained_builder_fixture')
  v10_source=self.parent/'v10-source';F.materialize(self.source,v10_source,'R5_CURRENT_BUILDER_V10')
  E.B._producer_contract(self.actual_state(E,v10_source))
  E.CHECK();self.assertEqual(sha(E.Q.LOADED_COMPILER),V10_COMPILER)
  selected=L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET5_BUILDER_SOURCE_REVISION)
  self.assertEqual(sha(json.dumps(literal(selected),sort_keys=True,separators=(',',':')).encode()),V10_TUPLE)
  self.assertEqual(dict(L.R5_DG17_COMPOSED_COMPILER_PHYSICAL_HISTORY),{COMPILER:(V10_MEMBER,V10_COMPILER)})

 def test_current_and_retained_compilers_do_not_cross_revisions(self):
  L=load(self.source/LOADER,'compiler_rows')
  old=L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET5_BUILDER_SOURCE_REVISION);new=L._selection(L.R5_HOSTED_PROFILE,L.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION)
  frozen=L._selection(L.R5_HOSTED_PROFILE,L.R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION)
  self.assertEqual(frozen[0][COMPILER],V11_COMPILER)
  self.assertEqual({n:p for n,p in frozen[0].items() if n!=COMPILER},{n:p for n,p in new[0].items() if n!=COMPILER})
  self.assertEqual(literal(frozen[1:]),literal(new[1:]))
  self.assertEqual((old[0][COMPILER],new[0][COMPILER]),(V10_COMPILER,V12_COMPILER))
  self.assertEqual({n:p for n,p in old[0].items() if n!=COMPILER},{n:p for n,p in new[0].items() if n!=COMPILER})
  self.assertEqual(literal(old[1:]),literal(new[1:]))
  for revision in (L.R5_DG17_COMPOSED_SOURCE_REVISION,L.R5_BUDGET5_BUILDER_SOURCE_REVISION):
   self.assertEqual(L._selection(L.R5_HOSTED_PROFILE,revision)[0][COMPILER],V10_COMPILER)
  # Current bytes at the retained member: V9 and V10 refuse; the current tuple is unaffected.
  retained=self.source/V10_MEMBER;kept=retained.read_bytes();retained.write_bytes((self.source/COMPILER).read_bytes())
  for revision in ('R5_BUDGET5_BUILDER_SOURCE_REVISION','R5_DG17_COMPOSED_SOURCE_REVISION'):
   with self.subTest(revision=revision),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine(revision)
  self.assertEqual(sha(self.current().SOURCES[COMPILER][0]),CURRENT)
  v11=self.source/V11_MEMBER;prior=v11.read_bytes();v11.write_bytes((self.source/COMPILER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine('R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION')
  self.assertEqual(sha(self.current().SOURCES[COMPILER][0]),CURRENT);v11.write_bytes(prior)
  # Retained bytes at the current path: the current tuple refuses; V10 still loads its retained member.
  retained.write_bytes(kept);(self.source/COMPILER).write_bytes(kept)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.current()
  self.assertEqual(sha(self.engine('R5_BUDGET5_BUILDER_SOURCE_REVISION')[1].load().SOURCES[COMPILER][0]),V10_COMPILER)
  self.assertEqual(sha(self.engine('R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION')[1].load().SOURCES[COMPILER][0]),V11_COMPILER)
  self.assertEqual(sha(self.engine('R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION')[1].load().SOURCES[COMPILER][0]),V12_COMPILER)
  archived=self.engine('R5_SCAN_REPAIRED_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(archived.SOURCES[COMPILER][0]),V13_COMPILER)
  self.assertEqual(archived.SOURCES[COMPILER][0],(self.source/V13_MEMBER).read_bytes())
  retained_n07=self.engine('R5_N07_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(retained_n07.SOURCES[COMPILER][0]),V14_COMPILER)
  self.assertEqual(retained_n07.SOURCES[COMPILER][0],(self.source/V14_MEMBER).read_bytes())
  retained_phase=self.engine('R5_CURRENT_PHASE_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(retained_phase.SOURCES[COMPILER][0]),V15_COMPILER)
  self.assertEqual(retained_phase.SOURCES[COMPILER][0],(self.source/V15_MEMBER).read_bytes())
  retained_shared=self.engine('R5_SHARED_SUCCESSOR_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(retained_shared.SOURCES[COMPILER][0]),V16_COMPILER)
  self.assertEqual(retained_shared.SOURCES[COMPILER][0],(self.source/V16_MEMBER).read_bytes())
  retained_final=self.engine('R5_FINAL_SUCCESSOR_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(retained_final.SOURCES[COMPILER][0]),V17_COMPILER)
  self.assertEqual(retained_final.SOURCES[COMPILER][0],(self.source/V17_MEMBER).read_bytes())
  retained_t14=self.engine('R5_T14_SUCCESSOR_SOURCE_REVISION')[1].load()
  self.assertEqual(sha(retained_t14.SOURCES[COMPILER][0]),V18_COMPILER)
  self.assertEqual(retained_t14.SOURCES[COMPILER][0],(self.source/V18_MEMBER).read_bytes())
  for revision in ('R5_5S_SUCCESSOR_SOURCE_REVISION','R5_SEALED_QUALIFIER_SOURCE_REVISION'):
   retained_v20=self.engine(revision)[1].load()
   self.assertEqual(sha(retained_v20.SOURCES[COMPILER][0]),V20_COMPILER,revision)
   self.assertEqual(retained_v20.SOURCES[COMPILER][0],(self.source/V20_MEMBER).read_bytes(),revision)
  L=load(self.source/LOADER,'stage_b_history')
  retained_v20=self.engine('R5_SEALED_QUALIFIER_SOURCE_REVISION')[1].load()
  for member,(path,pin) in L.R5_STAGE_B_COMPILER_PHYSICAL_HISTORY.items():
   self.assertEqual(path,V20_ROOT+member)
   self.assertEqual(sha(retained_v20.SOURCES[member][0]),pin,member)
   self.assertEqual(retained_v20.SOURCES[member][0],(self.source/path).read_bytes(),member)
   self.assertNotEqual(L.R5_STAGE_B_COMPILER_PINS[member],pin,member)

 def test_same_size_altered_retained_compiler_byte_refuses_v10(self):
  captured=self.engine('R5_BUDGET5_BUILDER_SOURCE_REVISION')[1];captured.check()
  p=self.source/V10_MEMBER;b=p.read_bytes();p.write_bytes(b[:100]+bytes([b[100]^1])+b[101:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.check()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine('R5_BUDGET5_BUILDER_SOURCE_REVISION')
  self.assertEqual(sha(self.current().SOURCES[COMPILER][0]),CURRENT)

 def test_frozen_v10_fixture_keeps_its_compiler_and_v11_fixture_selects_the_actual_one(self):
  F=load(self.source/'tests/c5-selected-source-fixture.py','v10_v11_fixture')
  frozen=self.parent/'frozen-v10';F.materialize(self.source,frozen,'R5_CURRENT_BUILDER_V10')
  self.assertEqual(sha((frozen/COMPILER).read_bytes()),V10_COMPILER)
  L=load(frozen/LOADER,'frozen_v10_loader');E=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_BUDGET5_BUILDER_SOURCE_REVISION).load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),V10_COMPILER)
  # The existing report ID checks retained V11 and V12 independently.
  frozen11=self.parent/'frozen-v11';F.materialize(self.source,frozen11,'R5_CURRENT_COMPILER_V11')
  self.assertEqual(sha((frozen11/COMPILER).read_bytes()),V11_COMPILER)
  self.assertEqual(sha((frozen11/V11_MEMBER).read_bytes()),V11_COMPILER)
  L=load(frozen11/LOADER,'frozen_v11_loader');E=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION).load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),V11_COMPILER)
  actual=self.parent/'current-v12';F.materialize(self.source,actual,'R5_CURRENT_COMPILER_V12')
  self.assertEqual(sha((actual/COMPILER).read_bytes()),V12_COMPILER)
  self.assertEqual(sha((actual/V12_MEMBER).read_bytes()),V12_COMPILER)
  self.assertFalse((actual/V10_MEMBER).exists());self.assertFalse((actual/V11_MEMBER).exists())
  L=load(actual/LOADER,'current_v12_loader');E=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION).load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),V12_COMPILER)

 def supply_early_loader_inputs(self,raw,revision):
  # These loaders predate relocation of the verifier as well as the
  # compiler. Keep the mixed verifier as a separate adverse control.
  L,capture=self.engine(revision)
  verifier=capture.sources[L.QUALIFIER][0]
  self.assertEqual(sha(verifier),'79e3250a654abff1c5c326908875da1fea575686bdfb0c1a291c73bc525ed33b')
  (self.source/LOADER).write_bytes(raw)
  prefix='scripts/qualify-work-graph-prefix.py'
  (self.source/prefix).write_bytes((self.source/V12_ROOT/prefix).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.current()
  (self.source/COMPILER).write_bytes((self.source/V10_MEMBER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+L.QUALIFIER):self.current()
  (self.source/L.QUALIFIER).write_bytes(verifier)
  return self.current()

 def test_stale_v10_loader_keeps_its_exact_tuple(self):
  # The integrated V10 loader pair stays an exact historical row of the held reader; it has no
  # retained member for its compiler, so it refuses the actual compiler instead of adopting it.
  if BASELINE_V10 is None:self.skipTest('needs --baseline-v10-loader <integrated V10 loader>')
  raw=BASELINE_V10.read_bytes();self.assertEqual((len(raw),sha(raw)),V10_LOADER)
  stale=self.supply_early_loader_inputs(raw,'R5_BUDGET5_BUILDER_SOURCE_REVISION')
  self.assertEqual(sha(stale.SOURCES[COMPILER][0]),V10_COMPILER)
  self.assertEqual(stale.B.SPEC['programs'][BUILDER],NEW_BASE[3])

 def test_historical_v9_exact_base_loads_but_refuses_actual_builder(self):
  L,captured=self.engine('R5_DG17_COMPOSED_SOURCE_REVISION');E=captured.load()
  self.assertNotIn(NEW_BASE[0],E.SOURCES)
  self.assertEqual((len(E.SOURCES[OLD_BASE[0]][0]),sha(E.SOURCES[OLD_BASE[0]][0])),OLD_BASE[1:3])
  self.assertEqual(E.SPEC['selection_origins']['base_actual_member'],OLD_BASE[0])
  self.assertEqual(E.B.SPEC['programs'][BUILDER],OLD_BASE[3])
  with self.assertRaisesRegex(ValueError,'C5 original producer source differs: scripts/package-contract.py'):
   E.B._producer_contract(self.actual_state(E))
  selected=L._selection(L.R5_HOSTED_PROFILE,L.R5_DG17_COMPOSED_SOURCE_REVISION)
  self.assertEqual(sha(json.dumps(literal(selected),sort_keys=True,separators=(',',':')).encode()),V9_TUPLE)

 def test_current_base_bytes_at_historical_selector_refuse(self):
  # The 8754 regression: current bytes placed at the historically pinned name.
  old=self.source/OLD_BASE[0];raw=(self.source/NEW_BASE[0]).read_bytes()
  self.assertEqual(len(raw),old.stat().st_size);old.write_bytes(raw)
  for revision in ('R5_DG17_COMPOSED_SOURCE_REVISION','R5_RUNTIME_DIRECTORY_MODE_SOURCE_REVISION','R5_INNER_CAPTURE_SOURCE_REVISION'):
   with self.subTest(revision=revision),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+OLD_BASE[0]):
    self.engine(revision)
  F=load(self.source/'tests/c5-selected-source-fixture.py','substituted_v4_fixture')
  with self.assertRaisesRegex(ValueError,'selected member digest'):
   F.materialize(self.source,self.parent/'substituted-v4','R5_CURRENT_V4')
  self.assertFalse((self.parent/'substituted-v4').exists())
  self.assertEqual(len(self.current().SOURCES),15)

 def test_historical_base_bytes_at_current_selector_refuse(self):
  new=self.source/NEW_BASE[0];raw=(self.source/OLD_BASE[0]).read_bytes()
  self.assertEqual(len(raw),new.stat().st_size);new.write_bytes(raw)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+NEW_BASE[0]):
   self.engine('R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION')
  self.current()
  (self.source/STAGE_B_BASE[0]).write_bytes(raw)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+STAGE_B_BASE[0]):self.engine('R5_STAGE_B_COMPILER_SOURCE_REVISION')
  self.current()
  runtime_base='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-stage-b-runtime-canonical02-python312.json'
  (self.source/runtime_base).write_bytes(raw)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+runtime_base):self.current()
  self.engine('R5_DG17_COMPOSED_SOURCE_REVISION')[1].load()

 def test_same_size_altered_base_byte_refuses_each_selection(self):
  for name,revision in ((NEW_BASE[0],'R5_BUDGET5_BUILDER_SOURCE_REVISION'),(OLD_BASE[0],'R5_DG17_COMPOSED_SOURCE_REVISION')):
   with self.subTest(name=name):
    captured=self.engine(revision)[1];captured.check()
    p=self.source/name;b=p.read_bytes();i=b.index(b'"programs"')+2;p.write_bytes(b[:i]+bytes([b[i]^1])+b[i+1:])
    self.assertEqual(p.stat().st_size,len(b))
    with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.check()
    with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+name):self.engine(revision)

 def test_selectors_do_not_cross_revisions(self):
  L=load(self.source/LOADER,'selector_rows')
  old=L._selection(L.R5_HOSTED_PROFILE,L.R5_DG17_COMPOSED_SOURCE_REVISION);new=L._selection(L.R5_HOSTED_PROFILE,L.R5_BUDGET5_BUILDER_SOURCE_REVISION)
  self.assertEqual((old[1],old[0][old[1]],old[4]['base_actual_member']),(OLD_BASE[0],OLD_BASE[2],OLD_BASE[0]))
  self.assertEqual((new[1],new[0][new[1]],new[4]['base_actual_member']),(NEW_BASE[0],NEW_BASE[2],NEW_BASE[0]))
  self.assertNotIn(NEW_BASE[0],old[0]);self.assertNotIn(OLD_BASE[0],new[0]);self.assertNotIn(old[3],new[0]);self.assertNotIn(new[3],old[0])
  self.assertEqual({n:p for n,p in old[0].items() if n not in (old[1],old[3])},{n:p for n,p in new[0].items() if n not in (new[1],new[3])})
  a=json.loads((self.source/old[3]).read_bytes());b=json.loads((self.source/new[3]).read_bytes())
  self.assertEqual(a.pop('selection_origins'),dict(old[4]));self.assertEqual(b.pop('selection_origins'),dict(new[4]));self.assertEqual(a,b)
  a=json.loads((self.source/old[1]).read_bytes());b=json.loads((self.source/new[1]).read_bytes())
  self.assertEqual((a['programs'].pop(BUILDER),b['programs'].pop(BUILDER)),(OLD_BASE[3],NEW_BASE[3]));self.assertEqual(a,b)
  for revision in (L.R5_DG17_COMPOSED_SOURCE_REVISION,L.R5_BUDGET5_BUILDER_SOURCE_REVISION):
   with self.assertRaisesRegex(ValueError,'fixed R5 hosted profile'):L._selection(L.R4_BUILD_CACHE_PROFILE,revision)

 def test_stale_v9_loader_cannot_claim_the_actual_builder(self):
  # A stale owner is not silently current: its exact V9 tuple refuses the actual builder.
  if BASELINE is None:self.skipTest('needs --baseline-loader <8754 loader>')
  raw=BASELINE.read_bytes();self.assertEqual((len(raw),sha(raw)),(58016,'fb416808867945e763d5ed175d49722fc21ca4e4cc933deb5471fd43ada1a33c'))
  # Its exact V9 tuple names the 8754 compiler at the logical path; supply those exact bytes.
  stale=self.supply_early_loader_inputs(raw,'R5_DG17_COMPOSED_SOURCE_REVISION')
  self.assertEqual(sha(stale.SOURCES[COMPILER][0]),V10_COMPILER)
  self.assertEqual(stale.B.SPEC['programs'][BUILDER],OLD_BASE[3])
  with self.assertRaisesRegex(ValueError,'C5 original producer source differs: scripts/package-contract.py'):
   stale.B._producer_contract(self.actual_state(stale))

 def test_frozen_v4_compiler_is_physically_retained(self):
  F=load(self.source/'tests/c5-selected-source-fixture.py','frozen_v4_fixture')
  destination=self.parent/'frozen-v4';F.materialize(self.source,destination,'R5_CURRENT_V4')
  self.assertEqual(sha((destination/COMPILER).read_bytes()),OLD)
  L=load(destination/LOADER,'frozen_v4_loader');E=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_INNER_CAPTURE_SOURCE_REVISION).load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),OLD)
  self.assertEqual(sha((self.source/COMPILER).read_bytes()),CURRENT)

 def test_frozen_v3_compiler_and_qualifier_remain_exact(self):
  F=load(self.source/'tests/c5-selected-source-fixture.py','frozen_v3_fixture')
  destination=self.parent/'frozen-v3';F.materialize(self.source,destination,'R5_RETAINED_V3')
  L=load(destination/LOADER,'frozen_v3_loader');E=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_CONTINUITY_RECEIVER_SOURCE_REVISION).load()
  self.assertEqual(sha(E.SOURCES[COMPILER][0]),OLD)
  self.assertEqual(sha(E.SOURCES[L.QUALIFIER][0]),F.RETAINED_V3_QUALIFIER)

 def test_current_compiler_drift_refuses_captured_and_fresh_readers(self):
  current=self.current();p=self.source/COMPILER;p.write_bytes(p.read_bytes()+b'\n')
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):current.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):self.current()

 def test_actual_source_program_drift_refuses_contract(self):
  current=self.current();state=current.B.complete_source(self.source,{})['state']
  current.B._producer_contract(state)
  p=self.source/'scripts/package-contract.py';p.write_bytes(p.read_bytes()+b'\n')
  state=current.B.complete_source(self.source,{})['state']
  with self.assertRaisesRegex(ValueError,'C5 original producer source differs: scripts/package-contract.py'):current.B._producer_contract(state)

 def test_actual_payload_population_drift_refuses_contract(self):
  current=self.current();state=current.B.complete_source(self.source,{})['state'];current.B._producer_contract(state)
  (self.source/'skills/implementaudit/scripts/validate-audit-implement-return.py').unlink()
  state=current.B.complete_source(self.source,{})['state']
  with self.assertRaisesRegex(ValueError,'C5 actual package source selector population differs'):current.B._producer_contract(state)

 def test_same_length_unqualified_loader_refuses_before_import(self):
  p=self.source/LOADER;b=p.read_bytes();p.write_bytes(b[:100]+bytes([b[100]^1])+b[101:])
  with self.assertRaisesRegex(ValueError,'hosted current loader pin differs'):self.current()

 def test_new_revision_does_not_select_another_profile(self):
  L=load(self.source/LOADER,'wrong_profile_loader')
  with self.assertRaisesRegex(ValueError,'fixed R5 hosted profile'):L._selection(L.CURRENT_PROFILE,L.R5_DG17_COMPOSED_SOURCE_REVISION)
  for revision in (L.R5_BUDGET5_BUILDER_SOURCE_REVISION,L.R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION,
      L.R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION,L.R5_SCAN_REPAIRED_SOURCE_REVISION,L.R5_N07_SOURCE_REVISION,
      L.R5_CURRENT_PHASE_SOURCE_REVISION,L.R5_SHARED_SUCCESSOR_SOURCE_REVISION,
      L.R5_FINAL_SUCCESSOR_SOURCE_REVISION,L.R5_T14_SUCCESSOR_SOURCE_REVISION,L.R5_5S_SUCCESSOR_SOURCE_REVISION,
      L.R5_SEALED_QUALIFIER_SOURCE_REVISION,L.R5_STAGE_B_COMPILER_SOURCE_REVISION,L.R5_CANONICAL02_RUNTIME_SOURCE_REVISION):
   for profile in (L.CURRENT_PROFILE,L.R4_BUILD_CACHE_PROFILE):
    with self.assertRaisesRegex(ValueError,'fixed R5 hosted (source )?profile'):L._selection(profile,revision)

 def test_all_prior_pin_and_revision_tables_are_unchanged(self):
  current=load(self.source/LOADER,'current_pin_tables')
  old_loader=self.source/V12_ROOT/LOADER
  old_raw=old_loader.read_bytes()
  self.assertEqual((len(old_raw),sha(old_raw)),(62545,'d80a77c108323e32907a7699b04761979743a421e18f37a51f12d7a546ded493'))
  v12=load(old_loader,'retained_v12_pin_tables')
  for name in (name for name in vars(v12) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v12,name)),name)
  v13_loader=self.source/V13_ROOT/LOADER
  v13_raw=v13_loader.read_bytes()
  self.assertEqual((len(v13_raw),sha(v13_raw)),(65114,'2b9bab2844f9cada3abf868cea43e6f4ede9bc4d0404101064a6b4b4dcac436c'))
  v13=load(v13_loader,'retained_v13_pin_tables')
  for name in (name for name in vars(v13) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v13,name)),name)
  old_selection=v13._selection(v13.R5_HOSTED_PROFILE,v13.R5_SCAN_REPAIRED_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_SCAN_REPAIRED_SOURCE_REVISION)),
                   literal(old_selection))
  v14_loader=self.source/V14_ROOT/LOADER
  v14_raw=v14_loader.read_bytes()
  self.assertEqual((len(v14_raw),sha(v14_raw)),(66221,'6f51a1a4b85f410258180f0ed9d97f870eb72f7f91c85b9a2947ed35b81719f1'))
  v14=load(v14_loader,'retained_v14_pin_tables')
  for name in (name for name in vars(v14) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v14,name)),name)
  old_selection=v14._selection(v14.R5_HOSTED_PROFILE,v14.R5_N07_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_N07_SOURCE_REVISION)),
                   literal(old_selection))
  v15_loader=self.source/V15_ROOT/LOADER
  v15_raw=v15_loader.read_bytes()
  self.assertEqual((len(v15_raw),sha(v15_raw)),(67444,'3e25fb71cc16a9299a639a94342f66167ae7b50eb6af3734b6c3c5bac83254c9'))
  v15=load(v15_loader,'retained_v15_pin_tables')
  for name in (name for name in vars(v15) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v15,name)),name)
  old_selection=v15._selection(v15.R5_HOSTED_PROFILE,v15.R5_CURRENT_PHASE_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_CURRENT_PHASE_SOURCE_REVISION)),
                   literal(old_selection))
  v20_loader=self.source/V20_ROOT/LOADER
  v20_raw=v20_loader.read_bytes()
  self.assertEqual((len(v20_raw),sha(v20_raw)),(75536,'c48e71e1039ad87747ac0d23093702798ff9ba991ffe58283d64b15b9ac97020'))
  v20=load(v20_loader,'retained_v20_pin_tables')
  for name in (name for name in vars(v20) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v20,name)),name)
  for revision in ('R5_SEALED_QUALIFIER_SOURCE_REVISION','R5_5S_SUCCESSOR_SOURCE_REVISION'):
   old_selection=v20._selection(v20.R5_HOSTED_PROFILE,getattr(v20,revision))
   self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,getattr(current,revision))),
                    literal(old_selection),revision)
  v18_loader=self.source/V18_ROOT/LOADER
  v18_raw=v18_loader.read_bytes()
  self.assertEqual((len(v18_raw),sha(v18_raw)),(73014,'8e4b18de5b2d0e486c977d455be0e5d14213e60eabe26c069411e60ed45a2a89'))
  v18=load(v18_loader,'retained_v18_pin_tables')
  for name in (name for name in vars(v18) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v18,name)),name)
  old_selection=v18._selection(v18.R5_HOSTED_PROFILE,v18.R5_T14_SUCCESSOR_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_T14_SUCCESSOR_SOURCE_REVISION)),
                   literal(old_selection))
  v17_loader=self.source/V17_ROOT/LOADER
  v17_raw=v17_loader.read_bytes()
  self.assertEqual((len(v17_raw),sha(v17_raw)),(71765,'1d0e39c316d6dabfa20276b02a588557a57c328423efee1e2280187eed4e50f0'))
  v17=load(v17_loader,'retained_v17_pin_tables')
  for name in (name for name in vars(v17) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v17,name)),name)
  old_selection=v17._selection(v17.R5_HOSTED_PROFILE,v17.R5_FINAL_SUCCESSOR_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_FINAL_SUCCESSOR_SOURCE_REVISION)),
                   literal(old_selection))
  v16_loader=self.source/V16_ROOT/LOADER
  v16_raw=v16_loader.read_bytes()
  self.assertEqual((len(v16_raw),sha(v16_raw)),(69086,'3a4f03c263b62463b9c95974b6b927547b29ec06744f208235d2a076e14cd681'))
  v16=load(v16_loader,'retained_v16_pin_tables')
  for name in (name for name in vars(v16) if name.isupper() and name!='ROOT'):
   self.assertEqual(literal(getattr(current,name)),literal(getattr(v16,name)),name)
  old_selection=v16._selection(v16.R5_HOSTED_PROFILE,v16.R5_SHARED_SUCCESSOR_SOURCE_REVISION)
  self.assertEqual(literal(current._selection(current.R5_HOSTED_PROFILE,current.R5_SHARED_SUCCESSOR_SOURCE_REVISION)),
                   literal(old_selection))
  manifest=json.loads((self.source/'test-support/r5-continuity-compiler-history/MANIFEST.json').read_bytes())
  names=manifest['prior_table_names'];self.assertTrue(names)
  tables={n:literal(getattr(current,n)) for n in names}
  self.assertEqual(sha(json.dumps(tables,sort_keys=True,separators=(',',':')).encode()),manifest['prior_tables_sha256'])
  # The V10 loader's tables (V1-V10) are unchanged under V11 as well.
  retained=json.loads((self.source/'test-support/r5-dg17-composed-compiler-history/MANIFEST.json').read_bytes())
  self.assertEqual((retained['prior_loader']['bytes'],retained['prior_loader']['sha256']),V10_LOADER)
  self.assertEqual([(m['path'],m['bytes'],m['sha256']) for m in retained['members']],[(V10_MEMBER,len((self.source/V10_MEMBER).read_bytes()),V10_COMPILER)])
  later=retained['prior_table_names'];self.assertGreater(len(later),len(names));self.assertLessEqual(set(names),set(later))
  self.assertEqual(sha(json.dumps({n:literal(getattr(current,n)) for n in later},sort_keys=True,separators=(',',':')).encode()),retained['prior_tables_sha256'])
  v11=json.loads((self.source/'test-support/r5-native-owner-profile-history/MANIFEST.json').read_bytes())
  self.assertEqual(v11['prior_loader'],{'bytes':61142,'sha256':'378844cf42ccd83009b0f1b0b42c800b2f303eb9a3ac0f4709a72788f2414943'})
  self.assertEqual([(m['path'],m['bytes'],m['sha256']) for m in v11['members']],[(V11_MEMBER,len((self.source/V11_MEMBER).read_bytes()),V11_COMPILER)])
  self.assertLessEqual(set(later),set(v11['prior_table_names']))
  self.assertEqual(sha(json.dumps({n:literal(getattr(current,n)) for n in v11['prior_table_names']},sort_keys=True,separators=(',',':')).encode()),v11['prior_tables_sha256'])
  if BASELINE_V10 is not None:
   v10=load(BASELINE_V10,'v10_pin_tables')
   declared=[n for n in vars(v10) if n.isupper() and n!='ROOT'];self.assertGreaterEqual(len(declared),115)
   for n in declared:self.assertEqual(literal(getattr(current,n)),literal(getattr(v10,n)),n)
   profiles=sorted({v for n,v in vars(v10).items() if n.endswith('PROFILE') and type(v) is str})
   revisions=[None]+sorted({v for n,v in vars(v10).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
   accepted=0
   for profile in profiles:
    for revision in revisions:
     try:expected=literal(v10._selection(profile,revision))
     except ValueError as e:
      with self.assertRaises(ValueError) as refused:current._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(e),(profile,revision))
     else:accepted+=1;self.assertEqual(literal(current._selection(profile,revision)),expected,(profile,revision))
   self.assertGreaterEqual(accepted,26)
  if BASELINE is not None:
   old=load(BASELINE,'original_pin_tables')
   for n in names:self.assertEqual(literal(getattr(current,n)),literal(getattr(old,n)),n)
   # Every baseline declaration and every baseline selector row is unchanged.
   declared=[n for n in vars(old) if n.isupper() and n!='ROOT'];self.assertGreaterEqual(len(declared),110)
   for n in declared:self.assertEqual(literal(getattr(current,n)),literal(getattr(old,n)),n)
   profiles=sorted({v for n,v in vars(old).items() if n.endswith('PROFILE') and type(v) is str})
   revisions=[None]+sorted({v for n,v in vars(old).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
   accepted=0
   for profile in profiles:
    for revision in revisions:
     try:expected=literal(old._selection(profile,revision))
     except ValueError as e:
      with self.assertRaises(ValueError) as refused:current._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(e),(profile,revision))
     else:accepted+=1;self.assertEqual(literal(current._selection(profile,revision)),expected,(profile,revision))
   self.assertGreaterEqual(accepted,25)

@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class DG18CurrentCompilerReceiving(unittest.TestCase):
 """R2 recovery controls for current admission and genuine frozen source tuples."""
 OLD_COMPILER='4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265'
 CURRENT_COMPILER='ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2'
 RETAINED='fixtures/work-graph-c5-inputs/r5-current-f-compiler-v29-v31.py.txt'
 HISTORY='fixtures/work-graph-c5-inputs/r5-dg18-window-clock-history.json'
 REVISION='R5_HOSTED_UBUNTU24_DG18_WINDOW_CLOCK_SOURCE_20261203_V32'
 OLD_REVISIONS=('R5_F_CURRENT_SOURCE_REVISION','R5_BUDGET6_SOURCE_REVISION','R5_ROUTE_REF_SOURCE_REVISION')

 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='c5-dg18-source-only-')
  self.addCleanup(self.temp.cleanup)
  self.source=Path(self.temp.name)/'source'
  declared=load(ROOT/LOADER,'dg18_fixture_source_loader')
  members={LOADER,'scripts/qualify-work-graph-c5-setup.py',declared.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER}
  for revision in self.OLD_REVISIONS:
   members.update(declared._selection(declared.R5_HOSTED_PROFILE,getattr(declared,revision))[0])
  for name in (self.RETAINED,self.HISTORY):
   if retained_source(name).is_file():members.add(name)
  for name in sorted(members):
   target=self.source/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  if type(self) is DG18CurrentCompilerReceiving:
   for logical,member in ((COMPILER,'r5-dg18-compiler-v32.py.txt'),(LOADER,'r5-load-work-graph-c5-executor-v32.py.txt')):
    (self.source/logical).write_bytes((ROOT/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  else:
   for member in (declared.R5_DG18_PRINCIPAL_BASE_SELECTION,declared.R5_DG18_PRINCIPAL_EXECUTION_SELECTION,'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v32.py.txt'):
    shutil.copyfile(retained_source(member),self.source/member)
  if type(self) is DG18PrincipalReceiving:
   for logical,member in ((COMPILER,'r5-dg18-compiler-v33.py.txt'),(LOADER,'r5-load-work-graph-c5-executor-v33.py.txt')):
    (self.source/logical).write_bytes((ROOT/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  if type(self) in (DG18NamedReceiving,DG18CompilerBoundReceiving):
   for member in (declared.R5_DG18_NAMED_BASE_SELECTION,declared.R5_DG18_NAMED_EXECUTION_SELECTION,'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v33.py.txt'):
    shutil.copyfile(retained_source(member),self.source/member)
  if type(self) is DG18NamedReceiving:
   for logical,member in ((COMPILER,'r5-dg18-compiler-v34.py.txt'),(LOADER,'r5-load-work-graph-c5-executor-v34.py.txt')):
    (self.source/logical).write_bytes((ROOT/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  if type(self) is DG18CompilerBoundReceiving:
   for member in (self.V34_COMPILER_MEMBER,self.V34_LOADER_MEMBER):
    shutil.copyfile(retained_source(member),self.source/member)
   (self.source/LOADER).write_bytes((ROOT/'fixtures/work-graph-c5-inputs/r5-load-work-graph-c5-executor-v35.py.txt').read_bytes())
   (self.source/COMPILER).write_bytes((ROOT/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt').read_bytes())
  if type(self) is DG18OpenVerifiedReceiving:
   for logical,member in ((COMPILER,'r5-dg18-compiler-v36.py.txt'),
                          (LOADER,'r5-load-work-graph-c5-executor-dg18-v36.py.txt'),
                          (BUILDER,'r5-package-contract-dg18-v36.py.txt')):
    (self.source/logical).write_bytes((ROOT/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  # These historical DG18 subjects precede BWP and metadata producer succession.
  (self.source/declared.COMPLETION).write_bytes((ROOT/'fixtures/work-graph-c5-inputs/r5-work-graph-completion-before-bwp.py.txt').read_bytes())
  (self.source/WRAPPER).write_bytes((ROOT/'fixtures/work-graph-c5-inputs/r5-build-release-asset-before-metadata.sh.txt').read_bytes())
  self.L=load(self.source/LOADER,'dg18_current_source_loader')
  self.S=load(self.source/'scripts/qualify-work-graph-c5-setup.py','dg18_current_source_observer')

 def engine(self,revision=None):
  return self.L._Engine(self.L.R5_HOSTED_PROFILE,source_revision=self.REVISION if revision is None else revision)

 def prior(self):
  self.assertEqual((len(V31_LOADER_BYTES),sha(V31_LOADER_BYTES)),
                   (94468,'eb10c93b0921db32dd2bd5d9156bed566dbbde0fb470fb698042fa11013da595'))
  old=types.ModuleType('dg18_exact_v31_loader');old.__file__=str(self.source/LOADER)
  exec(compile(V31_LOADER_BYTES,old.__file__,'exec'),old.__dict__)
  return old

 def test_hosted_owner_accepts_actual_current_compiler_without_dispatch(self):
  # Catches stale outer-loader admission and stale inner compiler admission.
  actual=self.S.hosted_current_owner(self.source)
  self.assertEqual(sha(actual.Q.LOADED_COMPILER),self.CURRENT_COMPILER)
  self.assertEqual(actual.Q.LOADED_COMPILER,(self.source/COMPILER).read_bytes())
  self.assertEqual(sha(actual.SOURCES[self.L.EXECUTOR][0]),
                   '7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182')
  self.assertTrue(callable(actual.GenuineC5Session));actual.CHECK()

 def test_all_prior_tables_and_selection_results_are_preserved(self):
  # Catches rebinding an old selector, including formerly refused combinations.
  old=self.prior()
  declared=sorted(n for n in vars(old) if n.isupper() and n!='ROOT')
  self.assertGreaterEqual(len(declared),219)
  for name in declared:
   self.assertEqual(literal(getattr(self.L,name)),literal(getattr(old,name)),name)
  profiles=sorted({v for n,v in vars(old).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(old).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  accepted=0
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(old._selection(profile,revision))
     except ValueError as error:
      with self.assertRaises(ValueError) as refused:self.L._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(error))
     else:
      accepted+=1;self.assertEqual(literal(self.L._selection(profile,revision)),expected)
  self.assertGreaterEqual(accepted,47)

 def test_new_tuple_changes_only_current_compiler(self):
  # Catches accidental policy, original-command, builder or provider expansion.
  old=self.prior();prior=literal(old._selection(old.R5_HOSTED_PROFILE,old.R5_ROUTE_REF_SOURCE_REVISION))
  current=literal(self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION))
  expected=dict(prior[0]);expected[COMPILER]=self.CURRENT_COMPILER
  self.assertEqual(current,(expected,*prior[1:]))
  selection=json.loads(self.engine().sources[current[3]][0])
  self.assertEqual(selection['original_argv'],['bash','tests/reproducible-release-asset.test.sh'])

 def test_old_revisions_capture_exact_retained_compiler(self):
  # Catches current bytes replacing the historical physical source.
  self.assertEqual(sha((self.source/self.RETAINED).read_bytes()),self.OLD_COMPILER)
  for name in self.OLD_REVISIONS:
   with self.subTest(revision=name):
    actual=self.engine(getattr(self.L,name)).load()
    self.assertEqual(sha(actual.Q.LOADED_COMPILER),self.OLD_COMPILER)
    self.assertEqual(actual.SOURCES[COMPILER][0],(self.source/self.RETAINED).read_bytes())
    actual.CHECK()
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

 def test_old_and_current_compilers_cannot_cross_members(self):
  # Catches any current/historical hash union or adaptive fallback.
  current=self.source/COMPILER;retained=self.source/self.RETAINED
  now=current.read_bytes();old=retained.read_bytes()
  current.write_bytes(old)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine()
  current.write_bytes(now);retained.write_bytes(now)
  for revision in self.OLD_REVISIONS:
   with self.subTest(revision=revision),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
    self.engine(getattr(self.L,revision))
  retained.write_bytes(old);self.engine().load().CHECK()

 def test_missing_historical_preimage_never_falls_back(self):
  # Catches silently resolving a missing retained source from the logical path.
  (self.source/self.RETAINED).unlink()
  for revision in self.OLD_REVISIONS:
   with self.subTest(revision=revision),self.assertRaises(FileNotFoundError):self.engine(getattr(self.L,revision))
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

 def test_genuine_old_loader_accepts_old_and_refuses_current_compiler(self):
  # The actual admitted V31 loader must not masquerade as the V32 reader.
  self.prior();(self.source/LOADER).write_bytes(V31_LOADER_BYTES)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   self.S.hosted_current_owner(self.source)
  (self.source/COMPILER).write_bytes((self.source/self.RETAINED).read_bytes())
  actual=self.S.hosted_current_owner(self.source)
  self.assertEqual(sha(actual.Q.LOADED_COMPILER),self.OLD_COMPILER);actual.CHECK()

 def test_current_same_size_drift_refuses_captured_and_fresh(self):
  # Catches dropping currentness checks or accepting a same-size compiler edit.
  captured=self.engine().load();path=self.source/COMPILER;raw=path.read_bytes()
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine()

 def test_retained_same_size_drift_refuses_without_affecting_current(self):
  # Catches a stale historical capture while keeping the new logical route distinct.
  revision=self.L.R5_ROUTE_REF_SOURCE_REVISION;captured=self.engine(revision).load()
  path=self.source/self.RETAINED;raw=path.read_bytes();path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine(revision)
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

 def test_foreign_unknown_and_nonordinary_selectors_refuse(self):
  # Catches new revision names being treated as profile authority.
  self.engine()
  class StringSubclass(str):pass
  for profile in (self.L.CURRENT_PROFILE,'foreign',None,True,StringSubclass(self.L.R5_HOSTED_PROFILE)):
   with self.subTest(profile=profile),self.assertRaises(ValueError):self.L._selection(profile,self.REVISION)
  for revision in (self.REVISION+'-unknown',StringSubclass(self.REVISION),True):
   with self.subTest(revision=revision),self.assertRaises(ValueError):self.L._selection(self.L.R5_HOSTED_PROFILE,revision)

 def test_changed_and_unknown_loader_buffers_refuse_before_import(self):
  # Catches weakening exact held-buffer admission to size-only or name-only trust.
  path=self.source/LOADER;raw=path.read_bytes()
  for changed in (bytes([raw[0]^1])+raw[1:],raw+b'\n'):
   with self.subTest(bytes=len(changed)):
    path.write_bytes(changed)
    with self.assertRaisesRegex(ValueError,'hosted current loader pin differs'):self.S.hosted_current_owner(self.source)
  path.write_bytes(raw)

 def test_acl_executor_uses_its_exact_physical_member(self):
  # Catches omission of V32 from the existing ACL physical-mapping dispatch.
  expected='7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182'
  self.assertEqual(sha(self.engine().sources[self.L.EXECUTOR][0]),expected)
  (self.source/self.L.EXECUTOR).write_bytes(b'not the selected executor\n')
  self.assertEqual(sha(self.engine().sources[self.L.EXECUTOR][0]),expected)
  path=self.source/self.L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER;raw=path.read_bytes()
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+self.L.EXECUTOR):self.engine()

 def test_malformed_git_directory_selection_refuses_before_import(self):
  # Catches omission of V32 from .load()'s real directory-validator dispatch.
  engine=self.engine();sources=dict(engine.sources);raw,identity=sources[engine.execution_selection]
  selection=json.loads(raw);selection['git_directories']=[]
  sources[engine.execution_selection]=(json.dumps(selection).encode(),identity)
  engine.sources=types.MappingProxyType(sources)
  with self.assertRaisesRegex(ValueError,'C5 clone template declaration is contradictory'):engine.load()


class DG18PrincipalReceiving(DG18CurrentCompilerReceiving):
 REVISION='R5_HOSTED_UBUNTU24_DG18_PRINCIPAL_SOURCE_20261204_V33'
 CURRENT_COMPILER='ff2458f552e88c0220a9adaac441819521b36eafed7f660b4e7352caa300e8af'

 def test_new_tuple_changes_only_current_compiler(self):
  old=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_WINDOW_CLOCK_SOURCE_REVISION)
  new=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  self.assertEqual(old[2],new[2])
  self.assertEqual({k:v for k,v in old[0].items() if k not in (old[1],old[3],COMPILER)},
                   {k:v for k,v in new[0].items() if k not in (new[1],new[3],COMPILER)})
  for idx in (1,3):
   before=json.loads((self.source/old[idx]).read_bytes())
   after=json.loads((self.source/new[idx]).read_bytes())
   if idx==1:before['programs']['scripts/package-contract.py']=sha((ROOT/'fixtures/work-graph-c5-inputs/r5-package-contract-v33.py.txt').read_bytes())
   else:before['selection_origins']['base_actual_member']=new[1]
   self.assertEqual(before,after)
  self.assertEqual(new[0][COMPILER],self.CURRENT_COMPILER)
  self.assertEqual(sha(self.engine(self.L.R5_DG18_WINDOW_CLOCK_SOURCE_REVISION).load().Q.LOADED_COMPILER),DG18CurrentCompilerReceiving.CURRENT_COMPILER)

 def test_v32_v33_cannot_cross(self):
  rev=self.L.R5_DG18_WINDOW_CLOCK_SOURCE_REVISION
  source=self.source/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v32.py.txt'
  source.write_bytes((self.source/COMPILER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):self.engine(rev)
  self.engine().load().CHECK()

class DG18NamedReceiving(DG18CurrentCompilerReceiving):
 REVISION='R5_HOSTED_UBUNTU24_DG18_NAMED_SOURCE_20261204_V34'
 CURRENT_COMPILER='4c1cbb6e45e6894824be5efb092470c9a39874ded35e7ff99abb2e9f1bd17d98'

 def test_new_tuple_changes_only_current_compiler(self):
  old=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_PRINCIPAL_SOURCE_REVISION)
  new=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  self.assertEqual(old[2],new[2])
  self.assertEqual({k:v for k,v in old[0].items() if k not in (old[1],old[3],COMPILER)},
                   {k:v for k,v in new[0].items() if k not in (new[1],new[3],COMPILER)})
  for idx in (1,3):
   before=json.loads((self.source/old[idx]).read_bytes())
   after=json.loads((self.source/new[idx]).read_bytes())
   if idx==1:before['programs']['scripts/package-contract.py']=sha((ROOT/'fixtures/work-graph-c5-inputs/r5-package-contract-v34-v35.py.txt').read_bytes())
   else:before['selection_origins']['base_actual_member']=new[1]
   self.assertEqual(before,after)
  self.assertEqual(new[0][COMPILER],self.CURRENT_COMPILER)
  self.assertEqual(sha(self.engine(self.L.R5_DG18_PRINCIPAL_SOURCE_REVISION).load().Q.LOADED_COMPILER),DG18PrincipalReceiving.CURRENT_COMPILER)

 def test_v33_v34_cannot_cross(self):
  rev=self.L.R5_DG18_PRINCIPAL_SOURCE_REVISION
  source=self.source/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v33.py.txt'
  source.write_bytes((self.source/COMPILER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):self.engine(rev)
  self.engine().load().CHECK()


class DG18CompilerBoundReceiving(DG18CurrentCompilerReceiving):
 REVISION='R5_HOSTED_UBUNTU24_DG18_COMPILER_BOUND_SOURCE_20261204_V35'
 CURRENT_COMPILER='a3f7f67b9fc0c72d9876e0bb0103ba6b5f6235072b60539cde466c6e468c4c67'
 V34_COMPILER_MEMBER='fixtures/work-graph-c5-inputs/r5-dg18-compiler-v34.py.txt'
 V34_LOADER_MEMBER='fixtures/work-graph-c5-inputs/r5-load-work-graph-c5-executor-v34.py.txt'

 def prior(self):
  raw=(self.source/self.V34_LOADER_MEMBER).read_bytes()
  self.assertEqual((len(raw),sha(raw)),(98998,'5c73b9173bd9154c5c3d3d1a04ae794a9b29fdea5e76879bdc0780b9d47728d1'))
  old=types.ModuleType('dg18_exact_v34_loader');old.__file__=str(self.source/LOADER)
  exec(compile(raw,old.__file__,'exec'),old.__dict__)
  return old

 def test_new_tuple_changes_only_current_compiler(self):
  old=literal(self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_NAMED_SOURCE_REVISION))
  current=literal(self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION))
  expected=dict(old[0]);expected[COMPILER]=self.CURRENT_COMPILER
  self.assertEqual(current,(expected,*old[1:]))
  self.assertEqual(json.loads(self.engine().sources[current[3]][0])['original_argv'],
                   ['bash','tests/reproducible-release-asset.test.sh'])

 def test_v34_compiler_and_loader_are_exact(self):
  raw=(self.source/self.V34_COMPILER_MEMBER).read_bytes()
  self.assertEqual((len(raw),sha(raw)),(262155,DG18NamedReceiving.CURRENT_COMPILER))
  self.prior()
  retained=self.engine(self.L.R5_DG18_NAMED_SOURCE_REVISION).load()
  self.assertEqual(retained.Q.LOADED_COMPILER,raw);retained.CHECK()
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

 def test_v34_and_current_cannot_cross(self):
  current=self.source/COMPILER;retained=self.source/self.V34_COMPILER_MEMBER
  now=current.read_bytes();old=retained.read_bytes()
  current.write_bytes(old)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine()
  current.write_bytes(now);retained.write_bytes(now)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   self.engine(self.L.R5_DG18_NAMED_SOURCE_REVISION)
  retained.write_bytes(old);self.engine().load().CHECK()

 def test_missing_v34_never_falls_back(self):
  (self.source/self.V34_COMPILER_MEMBER).unlink()
  with self.assertRaises(FileNotFoundError):self.engine(self.L.R5_DG18_NAMED_SOURCE_REVISION)
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

 def test_genuine_v34_loader_keeps_its_compiler(self):
  (self.source/LOADER).write_bytes((self.source/self.V34_LOADER_MEMBER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   self.S.hosted_current_owner(self.source)
  (self.source/COMPILER).write_bytes((self.source/self.V34_COMPILER_MEMBER).read_bytes())
  retained=self.S.hosted_current_owner(self.source)
  self.assertEqual(sha(retained.Q.LOADED_COMPILER),DG18NamedReceiving.CURRENT_COMPILER);retained.CHECK()

 def test_v34_same_size_drift_refuses_without_affecting_current(self):
  retained=self.engine(self.L.R5_DG18_NAMED_SOURCE_REVISION).load()
  path=self.source/self.V34_COMPILER_MEMBER;raw=path.read_bytes()
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):retained.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   self.engine(self.L.R5_DG18_NAMED_SOURCE_REVISION)
  self.assertEqual(sha(self.engine().load().Q.LOADED_COMPILER),self.CURRENT_COMPILER)

class DG18OpenVerifiedReceiving(DG18CurrentCompilerReceiving):
 """Current builder selection only; no provider, C5, native or dispatch effects."""
 REVISION='R5_HOSTED_UBUNTU24_DG18_OPEN_VERIFIED_SOURCE_20261205_V36'
 CURRENT_COMPILER='bc55d4ac376258ad2161e6b06a8b01f2f313ace7af19fbed90f33f1b253fd157'
 BASE_MEMBER='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-open-verified-python312.json'
 EXECUTION_MEMBER='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-open-verified-execution-profile.json'
 V35_LOADER_MEMBER='fixtures/work-graph-c5-inputs/r5-load-work-graph-c5-executor-v35.py.txt'
 V34_V35_BUILDER_MEMBER='fixtures/work-graph-c5-inputs/r5-package-contract-v34-v35.py.txt'
 V35_LOADER=(100057,'162d9562af2c60bad58c6210184bf341bb4e67b6c229099fcc804649c6eb707b')
 V34_V35_BUILDER=(53693,'8b93a58489566292fff60cdb0c48d87d63038ce2107ce75d807c65f0d868a7f7')

 def setUp(self):
  super().setUp()
  for member in (self.L.R5_DG18_NAMED_BASE_SELECTION,self.L.R5_DG18_NAMED_EXECUTION_SELECTION,
                 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v34.py.txt',
                 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt',
                 self.BASE_MEMBER,self.EXECUTION_MEMBER):
   shutil.copyfile(retained_source(member),self.source/member)

 def prior(self):
  raw=(ROOT/self.V35_LOADER_MEMBER).read_bytes()
  self.assertEqual((len(raw),sha(raw)),self.V35_LOADER)
  old=types.ModuleType('dg18_exact_v35_loader');old.__file__=str(self.source/LOADER)
  exec(compile(raw,old.__file__,'exec'),old.__dict__)
  return old

 def actual_state(self,actual):
  names=set(actual.B.SPEC['programs'])|set(actual.B.SPEC['payload_sources'])
  return {'files':{name:{'sha256':sha((self.source/name if (self.source/name).is_file() else retained_source(name)).read_bytes())} for name in names}}

 def test_actual_current_builder_is_admitted_without_dispatch(self):
  actual=self.S.hosted_current_owner(self.source)
  self.assertEqual(actual.B.SPEC['programs'][BUILDER],sha((self.source/BUILDER).read_bytes()))
  self.assertEqual(actual.B._producer_contract(self.actual_state(actual))['original_command'],
                   'bash tests/reproducible-release-asset.test.sh\n')
  self.assertEqual(actual.SPEC['authority'],'NONE')
  actual.CHECK()

 def test_new_tuple_changes_only_current_compiler(self):
  # The added compiler changes only dependency pins. This source tuple selects
  # that compiler and the exact builder data, retaining runtime and policy.
  old=self.prior();previous=old._selection(old.R5_HOSTED_PROFILE,old.R5_DG18_COMPILER_BOUND_SOURCE_REVISION)
  current=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  self.assertEqual(current[2],previous[2])
  self.assertEqual({n:h for n,h in current[0].items() if n not in (current[1],current[3],COMPILER)},
                   {n:h for n,h in previous[0].items() if n not in (previous[1],previous[3],COMPILER)})
  self.assertEqual(current[0][COMPILER],self.CURRENT_COMPILER)
  self.assertEqual(current[0][COMPILER],sha((self.source/COMPILER).read_bytes()))
  before=json.loads((ROOT/previous[1]).read_bytes());after=json.loads((ROOT/current[1]).read_bytes())
  before['programs'][BUILDER]=sha((self.source/BUILDER).read_bytes())
  self.assertEqual(before,after)
  before=json.loads((ROOT/previous[3]).read_bytes());after=json.loads((ROOT/current[3]).read_bytes())
  before['selection_origins']['base_actual_member']=current[1]
  self.assertEqual(before,after)
  expected_origins=dict(previous[4],base_actual_member=current[1])
  self.assertEqual(dict(current[4]),expected_origins)
  self.assertEqual(after['original_argv'],['bash','tests/reproducible-release-asset.test.sh'])
  self.assertEqual(after['authority'],'NONE')

 def test_v34_v35_keep_builder_and_reject_the_current_bytes(self):
  retained=(ROOT/self.V34_V35_BUILDER_MEMBER).read_bytes()
  self.assertEqual((len(retained),sha(retained)),self.V34_V35_BUILDER)
  for revision in (self.L.R5_DG18_NAMED_SOURCE_REVISION,self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION):
   with self.subTest(revision=revision):
    actual=self.engine(revision).load();state=self.actual_state(actual)
    self.assertEqual(actual.B.SPEC['programs'][BUILDER],sha(retained))
    self.assertNotEqual(state['files'][BUILDER]['sha256'],sha(retained))
    with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: scripts/package-contract\\.py$'):
     actual.B._producer_contract(state)
    state['files'][BUILDER]['sha256']=sha(retained)
    actual.B._producer_contract(state)

 def test_current_builder_drift_and_missing_payload_refuse(self):
  actual=self.engine().load();state=self.actual_state(actual)
  actual.B._producer_contract(state)
  for pin in (self.V34_V35_BUILDER[1],'0'*64):
   state['files'][BUILDER]['sha256']=pin
   with self.subTest(pin=pin),self.assertRaisesRegex(ValueError,'^C5 original producer source differs: scripts/package-contract\\.py$'):
    actual.B._producer_contract(state)
  state=self.actual_state(actual);state['files'].pop(actual.B.SPEC['payload_sources'][0])
  with self.assertRaisesRegex(ValueError,'^C5 actual package source selector population differs$'):
   actual.B._producer_contract(state)

 def test_base_and_execution_selections_cannot_cross_or_fall_back(self):
  old=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION)
  current=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  for index in (1,3):
   old_path=self.source/old[index];current_path=self.source/current[index]
   old_raw=old_path.read_bytes();current_raw=current_path.read_bytes()
   current_path.write_bytes(old_raw)
   with self.subTest(index=index,side='current'),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):
    self.engine()
   current_path.write_bytes(current_raw);old_path.write_bytes(current_raw)
   with self.subTest(index=index,side='old'),self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):
    self.engine(self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION)
   old_path.write_bytes(old_raw);current_path.unlink()
   with self.subTest(index=index,side='missing'),self.assertRaises(FileNotFoundError):self.engine()
   self.engine(self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION).load().CHECK()
   current_path.write_bytes(current_raw)
  self.engine().load().CHECK()

 def test_captured_base_drift_refuses_without_affecting_v35(self):
  captured=self.engine().load();path=self.source/self.BASE_MEMBER;raw=path.read_bytes()
  path.write_bytes(bytes([raw[0]^1])+raw[1:])
  with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member'):self.engine()
  self.engine(self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION).load().CHECK()

 def test_genuine_v35_loader_keeps_its_builder(self):
  self.prior();(self.source/LOADER).write_bytes((ROOT/self.V35_LOADER_MEMBER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   self.S.hosted_current_owner(self.source)
  (self.source/COMPILER).write_bytes((ROOT/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt').read_bytes())
  actual=self.S.hosted_current_owner(self.source)
  self.assertEqual(actual.B.SPEC['programs'][BUILDER],self.V34_V35_BUILDER[1])
  with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: scripts/package-contract\\.py$'):
   actual.B._producer_contract(self.actual_state(actual))
  actual.CHECK()

 def test_v35_compiler_is_exact_and_never_falls_back_to_current(self):
  revision=self.L.R5_DG18_COMPILER_BOUND_SOURCE_REVISION
  path=self.source/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt'
  retained=path.read_bytes()
  self.assertEqual((len(retained),sha(retained)),(261510,DG18CompilerBoundReceiving.CURRENT_COMPILER))
  self.assertEqual(self.engine(revision).load().Q.LOADED_COMPILER,retained)
  path.write_bytes((self.source/COMPILER).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine(revision)
  self.engine().load().CHECK()
  path.unlink()
  with self.assertRaises(FileNotFoundError):self.engine(revision)
  self.engine().load().CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class DG18FinalComposedReceiving(unittest.TestCase):
 """Actual combined source only; the existing effect fence forbids native use."""
 REVISION='R5_HOSTED_UBUNTU24_DG18_FINAL_COMPOSED_SOURCE_20261206_V39'
 COMPILER_SHA='0b60c0a66266c962d81fd0d242917fbe64e1413ef0ab4fe35860a384566e1895'
 BUILDER_SHA='fffde5ba9124f71d96b76e90f92201e29a3c47730fd56a483207989cbf06b0dc'
 SUBJECT_COMMIT=None

 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='c5-dg18-final-composed-');self.addCleanup(self.temp.cleanup)
  self.root=Path(self.temp.name)/'source';L=load(ROOT/LOADER,'final_composed_declarations')
  members={LOADER,'scripts/qualify-work-graph-c5-setup.py',L.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER}
  for revision in (self.REVISION,L.R5_DG18_OPEN_VERIFIED_SOURCE_REVISION,L.R5_TRIFECTA_METADATA_SOURCE_REVISION):
   pins,base,_,_,_=L._selection(L.R5_HOSTED_PROFILE,revision);members.update(pins)
   selected=json.loads((ROOT/base).read_bytes());members.update(selected['programs']);members.update(selected['payload_sources'])
  for name in ('r5-dg18-compiler-v36.py.txt','r5-bwp-compiler-v37-v38.py.txt',
               'r5-work-graph-completion-before-bwp.py.txt','r5-load-work-graph-c5-executor-dg18-v36.py.txt',
               'r5-load-work-graph-c5-executor-trifecta-v38.py.txt','r5-package-contract-dg18-v36.py.txt',
               'r5-package-contract-trifecta-v38.py.txt','r5-build-release-asset-before-metadata.sh.txt'):
   members.add('fixtures/work-graph-c5-inputs/'+name)
  members.update('fixtures/work-graph-c5-inputs/'+name for name in ('r5-dg18-compiler-v39.py.txt','r5-load-work-graph-c5-executor-dg18-v39.py.txt'))
  for name in sorted(members):
   target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(retained_source(name),target);target.chmod(retained_source(name).stat().st_mode&0o777)
  if self.REVISION == 'R5_HOSTED_UBUNTU24_DG18_FINAL_COMPOSED_SOURCE_20261206_V39':
   for logical,member in ((COMPILER,'r5-dg18-compiler-v39.py.txt'),(LOADER,'r5-load-work-graph-c5-executor-dg18-v39.py.txt')):
    (self.root/logical).write_bytes((self.root/'fixtures/work-graph-c5-inputs'/member).read_bytes())
  # These producer files belong to the frozen selector, not today's working tree.
  for logical in (WRAPPER,BUILDER):
   (self.root/logical).write_bytes(SUBJECT_BYTES(self.SUBJECT_COMMIT or '262475a05bd0ce422cfb37e84edb3e4cc26f774a',logical))
  if self.SUBJECT_COMMIT:
   for logical in (COMPILER,LOADER):
    (self.root/logical).write_bytes(SUBJECT_BYTES(self.SUBJECT_COMMIT,logical))
  self.L=load(self.root/LOADER,'final_composed_loader')
  self.S=load(self.root/'scripts/qualify-work-graph-c5-setup.py','final_composed_receiver')

 def engine(self,revision=None):
  return self.L._Engine(self.L.R5_HOSTED_PROFILE,source_revision=revision or self.REVISION)

 def state(self,actual):
  names=set(actual.B.SPEC['programs'])|set(actual.B.SPEC['payload_sources'])
  return {'files':{name:{'sha256':sha((self.root/name).read_bytes())} for name in names}}

 def test_exact_composed_reader_and_producers(self):
  calls=[];validate=self.L.validate_git_directory_selection_v1
  def observe(value):calls.append(value);return validate(value)
  self.L.validate_git_directory_selection_v1=observe
  direct=self.engine().load();self.assertEqual(len(calls),1)
  actual=self.S.hosted_current_owner(self.root)
  self.assertEqual(actual.B.SPEC,direct.B.SPEC)
  self.assertEqual({n:sha(actual.SOURCES[n][0]) for n in self.L.R5_DG18_FINAL_COMPOSED_PINS},dict(self.L.R5_DG18_FINAL_COMPOSED_PINS))
  self.assertEqual((len(actual.Q.LOADED_COMPILER),sha(actual.Q.LOADED_COMPILER)),(261897,self.COMPILER_SHA))
  self.assertLessEqual(len(actual.Q.LOADED_COMPILER),262144)
  self.assertEqual(actual.SOURCES[self.L.COMPLETION][0],V37_SOURCE_BYTES[self.L.COMPLETION])
  self.assertEqual(actual.B.SPEC['programs'][BUILDER],self.BUILDER_SHA)
  self.assertEqual(actual.SPEC['authority'],'NONE')
  self.assertEqual(actual.SPEC['original_argv'],['bash','tests/reproducible-release-asset.test.sh'])
  actual.B._producer_contract(self.state(actual));actual.CHECK()

 def test_every_frozen_selection_and_refusal_is_preserved(self):
  for member in ('r5-load-work-graph-c5-executor-dg18-v36.py.txt','r5-load-work-graph-c5-executor-trifecta-v38.py.txt'):
   frozen=load(self.root/'fixtures/work-graph-c5-inputs'/member,'frozen_composition_contract')
   for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
    self.assertEqual(literal(getattr(self.L,name)),literal(getattr(frozen,name)),name)
   profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
   revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
   for profile in profiles:
    for revision in revisions:
     with self.subTest(member=member,profile=profile,revision=revision):
      try:expected=literal(frozen._selection(profile,revision))
      except ValueError as error:
       with self.assertRaises(ValueError) as refused:self.L._selection(profile,revision)
       self.assertEqual(str(refused.exception),str(error))
      else:self.assertEqual(literal(self.L._selection(profile,revision)),expected)
  current=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  prior=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_TRIFECTA_METADATA_SOURCE_REVISION)
  self.assertEqual({n:p for n,p in current[0].items() if n not in (COMPILER,current[1],current[3])},
                   {n:p for n,p in prior[0].items() if n not in (COMPILER,prior[1],prior[3])})
  self.assertEqual(current[2],prior[2])
  self.assertEqual(dict(current[4]),dict(prior[4],base_actual_member=current[1]))

 def test_displaced_history_never_crosses_or_falls_back(self):
  for revision,member in ((self.L.R5_DG18_OPEN_VERIFIED_SOURCE_REVISION,'r5-dg18-compiler-v36.py.txt'),
                          (self.L.R5_TRIFECTA_METADATA_SOURCE_REVISION,'r5-bwp-compiler-v37-v38.py.txt')):
   path=self.root/'fixtures/work-graph-c5-inputs'/member;raw=path.read_bytes()
   historical=self.engine(revision).load();self.assertEqual(historical.Q.LOADED_COMPILER,raw);historical.CHECK()
   path.write_bytes((self.root/COMPILER).read_bytes())
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine(revision)
   path.unlink()
   with self.assertRaises(FileNotFoundError):self.engine(revision)
   self.engine().load().CHECK();path.write_bytes(raw)
  path=self.root/'fixtures/work-graph-c5-inputs/r5-work-graph-completion-before-bwp.py.txt';raw=path.read_bytes()
  revision=self.L.R5_DG18_OPEN_VERIFIED_SOURCE_REVISION
  self.assertEqual(self.engine(revision).load().SOURCES[self.L.COMPLETION][0],raw)
  path.write_bytes((self.root/self.L.COMPLETION).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+self.L.COMPLETION):self.engine(revision)
  path.unlink()
  with self.assertRaises(FileNotFoundError):self.engine(revision)
  self.engine().load().CHECK();path.write_bytes(raw)
  for logical,old in ((COMPILER,self.root/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v36.py.txt'),
                      (self.L.COMPLETION,path)):
   current=self.root/logical;raw=current.read_bytes();current.write_bytes(old.read_bytes())
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+logical):self.S.hosted_current_owner(self.root)
   current.write_bytes(raw);self.S.hosted_current_owner(self.root).CHECK()

 def test_exact_loader_selectors_and_producers_refuse_mixing(self):
  for name in (self.L.R5_DG18_FINAL_COMPOSED_BASE_SELECTION,self.L.R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION,LOADER):
   captured=self.S.hosted_current_owner(self.root);path=self.root/name;raw=path.read_bytes()
   path.write_bytes(bytes([raw[0]^1])+raw[1:])
   with self.assertRaisesRegex(ValueError,'Captured C5 execution source'):captured.CHECK()
   expected='hosted current loader pin differs' if name==LOADER else 'Unsupported fixed C5 execution member: '+name
   with self.assertRaisesRegex(ValueError,expected):self.S.hosted_current_owner(self.root)
   path.write_bytes(raw);self.S.hosted_current_owner(self.root).CHECK()
  for logical,member in ((BUILDER,'r5-package-contract-dg18-v36.py.txt'),
                         (BUILDER,'r5-package-contract-trifecta-v38.py.txt'),
                         (WRAPPER,'r5-build-release-asset-before-metadata.sh.txt')):
   actual=self.S.hosted_current_owner(self.root);path=self.root/logical;raw=path.read_bytes()
   path.write_bytes((self.root/'fixtures/work-graph-c5-inputs'/member).read_bytes())
   with self.assertRaisesRegex(ValueError,'^C5 original producer source differs: '+logical+'$'):
    actual.B._producer_contract(self.state(actual))
   path.write_bytes(raw);actual.B._producer_contract(self.state(actual));actual.CHECK()
  for profile in ('foreign',True,self.L.CURRENT_PROFILE):
   with self.assertRaises(ValueError):self.L._selection(profile,self.REVISION)
  with self.assertRaises(ValueError):self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION+'-unknown')



@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class DG18ClaimScopeReceiving(DG18FinalComposedReceiving):
 """One new compiler tuple; V39 and every earlier decision stay frozen."""
 REVISION='R5_HOSTED_UBUNTU24_DG18_CLAIM_SCOPE_SOURCE_20261206_V40'
 COMPILER_SHA='0c236b6238df7c98edf3ec6a3f16522dbf3c63e8a041677a999949cb8cd44567'
 # V40 is the frozen DG18 merge-parent subject after the V42 composition.
 SUBJECT_COMMIT='5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985'

 def test_exact_composed_reader_and_producers(self):
  calls=[];validate=self.L.validate_git_directory_selection_v1
  def observe(value):calls.append(value);return validate(value)
  self.L.validate_git_directory_selection_v1=observe
  direct=self.engine().load();self.assertEqual(len(calls),1)
  actual=self.S.hosted_current_owner(self.root)
  self.assertEqual(actual.B.SPEC,direct.B.SPEC)
  self.assertEqual({n:sha(actual.SOURCES[n][0]) for n in self.L.R5_DG18_CLAIM_SCOPE_PINS},dict(self.L.R5_DG18_CLAIM_SCOPE_PINS))
  self.assertEqual((len(actual.Q.LOADED_COMPILER),sha(actual.Q.LOADED_COMPILER)),(262037,self.COMPILER_SHA))
  self.assertLessEqual(len(actual.Q.LOADED_COMPILER),262144)
  self.assertEqual(actual.SOURCES[self.L.COMPLETION][0],V37_SOURCE_BYTES[self.L.COMPLETION])
  self.assertEqual(actual.B.SPEC['programs'][BUILDER],self.BUILDER_SHA)
  self.assertEqual(actual.SPEC['authority'],'NONE')
  self.assertEqual(actual.SPEC['original_argv'],['bash','tests/reproducible-release-asset.test.sh'])
  actual.B._producer_contract(self.state(actual));actual.CHECK()

 def test_v39_all_declarations_decisions_and_current_pin_difference(self):
  frozen=load(self.root/'fixtures/work-graph-c5-inputs/r5-load-work-graph-c5-executor-dg18-v39.py.txt','frozen_v39_contract')
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(self.L,name)),literal(getattr(frozen,name)),name)
  profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
  revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for profile in profiles:
   for revision in revisions:
    with self.subTest(profile=profile,revision=revision):
     try:expected=literal(frozen._selection(profile,revision))
     except ValueError as error:
      with self.assertRaises(ValueError) as refused:self.L._selection(profile,revision)
      self.assertEqual(str(refused.exception),str(error))
     else:self.assertEqual(literal(self.L._selection(profile,revision)),expected)
  old=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_FINAL_COMPOSED_SOURCE_REVISION)
  new=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  self.assertEqual([n for n in old[0] if old[0][n]!=new[0][n]],[COMPILER])
  self.assertEqual(literal(old[1:]),literal(new[1:]))

 def test_v39_compiler_stays_physical_and_cannot_be_current(self):
  retained=self.root/'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v39.py.txt';old=retained.read_bytes()
  current=self.root/COMPILER;new=current.read_bytes()
  prior=self.engine(self.L.R5_DG18_FINAL_COMPOSED_SOURCE_REVISION).load()
  self.assertEqual(prior.Q.LOADED_COMPILER,old);prior.CHECK()
  for rejected in (old,bytes([new[0]^1])+new[1:]):
   current.write_bytes(rejected)
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.S.hosted_current_owner(self.root)
   current.write_bytes(new)
  for rejected in (new,bytes([old[0]^1])+old[1:]):
   retained.write_bytes(rejected)
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.engine(self.L.R5_DG18_FINAL_COMPOSED_SOURCE_REVISION)
   self.S.hosted_current_owner(self.root).CHECK()
  retained.unlink()
  with self.assertRaises(FileNotFoundError):self.engine(self.L.R5_DG18_FINAL_COMPOSED_SOURCE_REVISION)
  self.S.hosted_current_owner(self.root).CHECK();retained.write_bytes(old)


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class DG18R0007CombinedReceiving(DG18ClaimScopeReceiving):
 """Merged V40/V41 composition: one compiler change from V40; V40 and V41 stay frozen."""
 REVISION='R5_HOSTED_UBUNTU24_DG18_R0007_COMBINED_SOURCE_20261207_V42'
 COMPILER_SHA='f30a5551d4edef57fcd642fbc0c784b17dcf76bdba447d870008e7090bf240c4'
 COMPILER_BYTES=261836
 SUBJECT_COMMIT='bd92073f4e1cf79edddea2f3079c27eb8b892d91'
 PARENTS=(('5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985',109486,'4aa9c44c49d758eb4d7542ed1d2bda76b826066eaefe790578d1894144a185b0',
           262037,'0c236b6238df7c98edf3ec6a3f16522dbf3c63e8a041677a999949cb8cd44567'),
          ('1d0c64bf25bd2b01094f64353e06713198288133',99442,'be48712c7c40aa54e39936d0edca8bf8a63f8fe599320814391cbb3b392bd217',
           262082,'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b'))

 def parent(self,commit,name):
  return SUBJECT_BYTES(commit,name)

 def test_exact_composed_reader_and_producers(self):
  calls=[];validate=self.L.validate_git_directory_selection_v1
  def observe(value):calls.append(value);return validate(value)
  self.L.validate_git_directory_selection_v1=observe
  direct=self.engine().load();self.assertEqual(len(calls),1)
  actual=self.S.hosted_current_owner(self.root)
  self.assertEqual(actual.B.SPEC,direct.B.SPEC)
  self.assertEqual({n:sha(actual.SOURCES[n][0]) for n in self.L.R5_DG18_R0007_COMBINED_PINS},dict(self.L.R5_DG18_R0007_COMBINED_PINS))
  self.assertEqual((len(actual.Q.LOADED_COMPILER),sha(actual.Q.LOADED_COMPILER)),(self.COMPILER_BYTES,self.COMPILER_SHA))
  self.assertLessEqual(len(actual.Q.LOADED_COMPILER),262144)
  self.assertEqual(actual.SOURCES[self.L.COMPLETION][0],V37_SOURCE_BYTES[self.L.COMPLETION])
  self.assertEqual(actual.B.SPEC['programs'][BUILDER],self.BUILDER_SHA)
  self.assertEqual(actual.SPEC['authority'],'NONE')
  self.assertEqual(actual.SPEC['original_argv'],['bash','tests/reproducible-release-asset.test.sh'])
  actual.B._producer_contract(self.state(actual));actual.CHECK()
  raw=(self.root/LOADER).read_bytes()
  self.assertEqual({'bytes':len(raw),'sha256':sha(raw)},self.S.HOSTED_R5_DG18_R0007_COMBINED_LOADER_PIN)

 def test_both_parent_declarations_and_held_pairs_stay_frozen(self):
  for commit,loader_bytes,loader_sha,_,_ in self.PARENTS:
   raw=self.parent(commit,LOADER);self.assertEqual((len(raw),sha(raw)),(loader_bytes,loader_sha))
   path=Path(self.temp.name)/(commit+'-loader.py');path.write_bytes(raw)
   frozen=load(path,'frozen_parent_'+commit[:8])
   for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
    self.assertEqual(literal(getattr(self.L,name)),literal(getattr(frozen,name)),name)
   profiles=sorted({v for n,v in vars(frozen).items() if n.endswith('PROFILE') and type(v) is str})
   revisions=[None]+sorted({v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
   for profile in profiles:
    for revision in revisions:
     with self.subTest(parent=commit,profile=profile,revision=revision):
      try:expected=literal(frozen._selection(profile,revision))
      except ValueError as error:
       with self.assertRaises(ValueError) as refused:self.L._selection(profile,revision)
       self.assertEqual(str(refused.exception),str(error))
      else:self.assertEqual(literal(self.L._selection(profile,revision)),expected)
   path=Path(self.temp.name)/(commit+'-setup.py');path.write_bytes(self.parent(commit,'scripts/qualify-work-graph-c5-setup.py'))
   old_setup=load(path,'frozen_parent_setup_'+commit[:8])
   for name in (n for n in vars(old_setup) if n.endswith('LOADER_PIN')):
    self.assertEqual(getattr(self.S,name),getattr(old_setup,name),name)
  old=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_DG18_CLAIM_SCOPE_SOURCE_REVISION)
  new=self.L._selection(self.L.R5_HOSTED_PROFILE,self.REVISION)
  self.assertEqual([n for n in old[0] if old[0][n]!=new[0][n]],[COMPILER])
  self.assertEqual(literal(old[1:]),literal(new[1:]))
  main=self.L._selection(self.L.R5_HOSTED_PROFILE,self.L.R5_R0007_RECURRENCE_SOURCE_REVISION)
  self.assertNotEqual(literal(main[1:]),literal(new[1:]))
  for profile in ('foreign',True,self.L.CURRENT_PROFILE):
   with self.assertRaises(ValueError):self.L._selection(profile,self.REVISION)

 def test_parent_compilers_and_loaders_cannot_be_current(self):
  current=self.root/COMPILER;new=current.read_bytes()
  loader=self.root/LOADER;held=loader.read_bytes()
  for commit,_,_,compiler_bytes,compiler_sha in self.PARENTS:
   raw=self.parent(commit,COMPILER);self.assertEqual((len(raw),sha(raw)),(compiler_bytes,compiler_sha))
   current.write_bytes(raw)
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):self.S.hosted_current_owner(self.root)
   current.write_bytes(new);self.S.hosted_current_owner(self.root).CHECK()
   # A parent's held loader facing the merged compiler refuses rather than substituting.
   loader.write_bytes(self.parent(commit,LOADER))
   with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '):self.S.hosted_current_owner(self.root)
   loader.write_bytes(held);self.S.hosted_current_owner(self.root).CHECK()

@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class ComplementaryCurrentReceiving(unittest.TestCase):
 def setUp(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v44-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_compatibility_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  self.temp=tempfile.TemporaryDirectory(prefix='c5-complementary-current-source-')
  self.addCleanup(self.temp.cleanup)
  root=Path(self.temp.name)
  for name in (LOADER,'scripts/qualify-work-graph-c5-setup.py'):
   path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
   raw,mode=V43_SOURCE_MEMBERS[name];path.write_bytes(raw);path.chmod(mode)
  self.frozen=load(root/LOADER,'complementary_prior_commission03')
  self.prior_setup=load(root/'scripts/qualify-work-graph-c5-setup.py','complementary_prior_held_pairs')
  self.L=load(ROOT/LOADER,'complementary_current_declarations')
  self.S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','complementary_current_receiver')

 def test_named_current_selection_preserves_commission03_and_its_guards(self):
  L=self.L;frozen=self.frozen
  revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_DG18_COMPLEMENTARY_SOURCE_20261208_V44')
  self.assertNotIn(revision,{v for n,v in vars(frozen).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for name in (n for n in vars(frozen) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(frozen,name)),name)
  old=frozen._selection(frozen.R5_HOSTED_PROFILE,frozen.R5_COMMISSION03_CLOSURE_SOURCE_REVISION)
  self.assertEqual(literal(L._selection(L.R5_HOSTED_PROFILE,L.R5_COMMISSION03_CLOSURE_SOURCE_REVISION)),literal(old))
  current=L._selection(L.R5_HOSTED_PROFILE,revision)
  self.assertEqual(set(current[0]),set(old[0]))
  self.assertEqual({name for name in old[0] if current[0][name]!=old[0][name]},{COMPILER})
  self.assertEqual(current[0][COMPILER],sha((ROOT/COMPILER).read_bytes()))
  self.assertEqual(literal(current[1:]),literal(old[1:]))
  for profile in ('foreign',True,L.CURRENT_PROFILE):
   with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
    L._selection(profile,revision)
  class StringSubclass(str):pass
  for profile,selected in ((StringSubclass(L.R5_HOSTED_PROFILE),revision),(L.R5_HOSTED_PROFILE,StringSubclass(revision))):
   with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):L._selection(profile,selected)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-complementary-successor')

 def test_actual_current_and_retained_compilers_have_distinct_held_receiving(self):
  L=self.L;S=self.S
  history='test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py'
  self.assertEqual(dict(L.R5_DG18_COMPLEMENTARY_PRIOR_COMMISSION03_COMPILER_PHYSICAL_HISTORY),
                   {COMPILER:(history,COMMISSION03_CORE_PIN[1])})
  self.assertEqual((ROOT/history).read_bytes(),V43_SOURCE_MEMBERS[COMPILER][0])
  current_raw=(ROOT/COMPILER).read_bytes()
  self.assertLessEqual(len(current_raw),524288)
  self.assertNotEqual(current_raw,V43_SOURCE_MEMBERS[COMPILER][0])
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION).load()
  current=S.hosted_current_owner(ROOT)
  retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_COMMISSION03_CLOSURE_SOURCE_REVISION).load()
  self.assertEqual(direct.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(current.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(retained.Q.LOADED_COMPILER,V43_SOURCE_MEMBERS[COMPILER][0])
  self.assertEqual({name:sha(current.SOURCES[name][0]) for name in L.R5_DG18_COMPLEMENTARY_PINS},
                   dict(L.R5_DG18_COMPLEMENTARY_PINS))
  self.assertEqual(current.B.SPEC,direct.B.SPEC)
  for name in (n for n in vars(self.prior_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(S,name),getattr(self.prior_setup,name),name)
  raw=(ROOT/LOADER).read_bytes()
  self.assertEqual(S.HOSTED_R5_DG18_COMPLEMENTARY_LOADER_PIN,{'bytes':len(raw),'sha256':sha(raw)})
  self.assertEqual(S.HOSTED_R5_COMMISSION03_CLOSURE_LOADER_PIN,
                   {'bytes':COMMISSION03_LOADER_PIN[0],'sha256':COMMISSION03_LOADER_PIN[1]})
  direct.CHECK();current.CHECK();retained.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class NativeCompatibilityCurrentReceiving(unittest.TestCase):
 def setUp(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v45-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_managed_named_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  self.temp=tempfile.TemporaryDirectory(prefix='c5-native-compatibility-source-')
  self.addCleanup(self.temp.cleanup)
  parent=Path(self.temp.name)
  self.root=parent/'current'
  declared=load(ROOT/LOADER,'compatibility_current_declarations')
  current=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION)
  prior=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_COMPLEMENTARY_SOURCE_REVISION)
  names={LOADER,'scripts/qualify-work-graph-c5-setup.py',*current[0],*prior[0],
         declared.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,
         declared.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]}
  for name in sorted(names):
   source=retained_source(name);target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(source.read_bytes());target.chmod(source.stat().st_mode & 0o777)
  self.L=load(self.root/LOADER,'compatibility_current_source_owner')
  self.S=load(self.root/'scripts/qualify-work-graph-c5-setup.py','compatibility_current_held_owner')
  frozen=_compatibility_fixture['materialize'](CHECKOUT,parent/'prior','c5')
  self.prior=load(frozen/LOADER,'compatibility_prior_v44_declarations')
  self.prior_setup=load(frozen/'scripts/qualify-work-graph-c5-setup.py','compatibility_prior_v44_held_owner')

 def test_named_current_selection_preserves_v44_and_exact_producer_population(self):
  L=self.L;prior=self.prior
  revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_DG18_NATIVE_COMPATIBILITY_SOURCE_20261209_V45')
  for name in (n for n in vars(prior) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(prior,name)),name)
  for name in (n for n in vars(self.prior_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(self.S,name),getattr(self.prior_setup,name),name)
  old=prior._selection(prior.R5_HOSTED_PROFILE,prior.R5_DG18_COMPLEMENTARY_SOURCE_REVISION)
  self.assertEqual(literal(L._selection(L.R5_HOSTED_PROFILE,L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION)),literal(old))
  current=L._selection(L.R5_HOSTED_PROFILE,revision)
  removed={old[1],old[3]};added={current[1],current[3]}
  self.assertEqual(set(old[0])-set(current[0]),removed)
  self.assertEqual(set(current[0])-set(old[0]),added)
  self.assertEqual({name for name in set(old[0]) & set(current[0]) if old[0][name]!=current[0][name]},{COMPILER})
  self.assertEqual(current[2],old[2])
  self.assertEqual(dict(current[4]),dict(old[4],base_actual_member=current[1]))
  base=json.loads((self.root/current[1]).read_bytes())
  old_base=json.loads((self.root/old[1]).read_bytes())
  self.assertEqual({name for name in base['programs'] if base['programs'][name]!=old_base['programs'][name]},{BUILDER})
  self.assertEqual(base['programs'][BUILDER],sha((ROOT/BUILDER).read_bytes()))
  self.assertEqual(set(base['payload_sources'])-set(old_base['payload_sources']),{'skills/implementaudit/scripts/canonical_typed_pair.py'})
  self.assertEqual(set(old_base['payload_sources'])-set(base['payload_sources']),set())
  self.assertEqual(base['expected_archive_members'],{'canonical_plugin':76,'standalone_compatibility':73})
  for key in old_base:
   if key not in ('authoring_observation','programs','payload_sources','expected_archive_members'):
    self.assertEqual(base[key],old_base[key],key)
  for profile in ('foreign',True,L.CURRENT_PROFILE):
   with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
    L._selection(profile,revision)
  class StringSubclass(str):pass
  for profile,selected in ((StringSubclass(L.R5_HOSTED_PROFILE),revision),(L.R5_HOSTED_PROFILE,StringSubclass(revision))):
   with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):L._selection(profile,selected)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-native-compatibility-successor')

 def test_current_and_retained_compilers_have_distinct_held_receiving(self):
  L=self.L;S=self.S
  current_raw=(self.root/COMPILER).read_bytes()
  path,pin=L.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER]
  retained_raw=(self.root/path).read_bytes()
  self.assertEqual((len(retained_raw),sha(retained_raw)),(262316,'3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9'))
  self.assertEqual(pin,sha(retained_raw));self.assertNotEqual(current_raw,retained_raw)
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION).load()
  current=S.hosted_current_owner(self.root)
  retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION).load()
  self.assertEqual(direct.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(current.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(retained.Q.LOADED_COMPILER,retained_raw)
  self.assertEqual({name:sha(current.SOURCES[name][0]) for name in L.R5_DG18_NATIVE_COMPATIBILITY_PINS},dict(L.R5_DG18_NATIVE_COMPATIBILITY_PINS))
  raw=(self.root/LOADER).read_bytes()
  self.assertEqual(S.HOSTED_R5_DG18_NATIVE_COMPATIBILITY_LOADER_PIN,{'bytes':len(raw),'sha256':sha(raw)})
  direct.CHECK();current.CHECK();retained.CHECK()

 def test_adjacent_compiler_and_selector_substitutions_refuse(self):
  L=self.L;S=self.S
  compiler=self.root/COMPILER;current=compiler.read_bytes()
  history=self.root/L.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
  old=history.read_bytes()
  compiler.write_bytes(old)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):S.hosted_current_owner(self.root)
  compiler.write_bytes(current)
  history.write_bytes(current)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION).load()
  history.write_bytes(old)
  selected=self.root/L.R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION;new=selected.read_bytes()
  selected.write_bytes((self.root/L.R5_R0010_RELEASE_IDENTITY_BASE_SELECTION).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '):S.hosted_current_owner(self.root)
  selected.write_bytes(new);S.hosted_current_owner(self.root).CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class ManagedNamedCurrentReceiving(unittest.TestCase):
 def setUp(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v46-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_realhost_0175_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  self.temp=tempfile.TemporaryDirectory(prefix='c5-managed-named-source-')
  self.addCleanup(self.temp.cleanup)
  parent=Path(self.temp.name)
  self.root=parent/'current'
  declared=load(ROOT/LOADER,'managed_named_current_declarations')
  current=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_MANAGED_NAMED_SOURCE_REVISION)
  prior=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION)
  older=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_COMPLEMENTARY_SOURCE_REVISION)
  names={LOADER,'scripts/qualify-work-graph-c5-setup.py',*current[0],*prior[0],*older[0],
         declared.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,
         declared.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0],
         declared.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]}
  for name in sorted(names):
   source=retained_source(name);target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(source.read_bytes());target.chmod(source.stat().st_mode & 0o777)
  self.L=load(self.root/LOADER,'managed_named_current_source_owner')
  self.S=load(self.root/'scripts/qualify-work-graph-c5-setup.py','managed_named_current_held_owner')
  self.prior_root=_managed_named_fixture['materialize'](CHECKOUT,parent/'prior','c5')
  self.prior=load(self.prior_root/LOADER,'managed_named_prior_v45_declarations')
  self.prior_setup=load(self.prior_root/'scripts/qualify-work-graph-c5-setup.py','managed_named_prior_v45_held_owner')

 def test_named_current_selection_preserves_v45_and_its_exact_selectors(self):
  L=self.L;prior=self.prior
  revision=L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_DG18_MANAGED_NAMED_SOURCE_20261209_V46')
  self.assertNotIn(revision,{v for n,v in vars(prior).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for name in (n for n in vars(prior) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(prior,name)),name)
  for name in (n for n in vars(self.prior_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(self.S,name),getattr(self.prior_setup,name),name)
  old=prior._selection(prior.R5_HOSTED_PROFILE,prior.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION)
  self.assertEqual(literal(L._selection(L.R5_HOSTED_PROFILE,L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION)),literal(old))
  current=L._selection(L.R5_HOSTED_PROFILE,revision)
  self.assertEqual(set(current[0]),set(old[0]))
  self.assertEqual({name for name in old[0] if old[0][name]!=current[0][name]},{COMPILER})
  self.assertEqual(current[0][COMPILER],sha((self.root/COMPILER).read_bytes()))
  self.assertEqual(literal(current[1:]),literal(old[1:]))
  for member in (current[1],current[3]):
   self.assertEqual((self.root/member).read_bytes(),(self.prior_root/member).read_bytes(),member)
   self.assertEqual(sha((self.root/member).read_bytes()),old[0][member],member)
  base=json.loads((self.root/current[1]).read_bytes())
  self.assertEqual(base['expected_archive_members'],{'canonical_plugin':76,'standalone_compatibility':73})
  for name,pin in base['programs'].items():
   self.assertEqual(sha(retained_source(name).read_bytes()),pin,name)
  self.assertIn('skills/implementaudit/scripts/canonical_typed_pair.py',base['payload_sources'])
  for profile in ('foreign',True,L.CURRENT_PROFILE):
   with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
    L._selection(profile,revision)
  class StringSubclass(str):pass
  for profile,selected in ((StringSubclass(L.R5_HOSTED_PROFILE),revision),(L.R5_HOSTED_PROFILE,StringSubclass(revision))):
   with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):L._selection(profile,selected)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-managed-named-successor')

 def test_current_v45_and_v44_compilers_have_distinct_held_receiving(self):
  L=self.L;S=self.S
  current_raw=(self.root/COMPILER).read_bytes()
  self.assertLessEqual(len(current_raw),524288)
  path,pin=L.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER]
  retained_raw=(self.root/path).read_bytes()
  self.assertEqual((len(retained_raw),sha(retained_raw)),(262495, 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05'))
  self.assertEqual(retained_raw,(self.prior_root/COMPILER).read_bytes())
  self.assertEqual(pin,sha(retained_raw));self.assertNotEqual(current_raw,retained_raw)
  older_path,older_pin=L.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER]
  older_raw=(self.root/older_path).read_bytes()
  self.assertEqual((len(older_raw),sha(older_raw)),(262316,'3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9'))
  self.assertEqual(older_pin,sha(older_raw))
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION).load()
  current=S.hosted_current_owner(self.root)
  retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION).load()
  older=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION).load()
  self.assertEqual(direct.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(current.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(retained.Q.LOADED_COMPILER,retained_raw)
  self.assertEqual(older.Q.LOADED_COMPILER,older_raw)
  self.assertEqual({name:sha(current.SOURCES[name][0]) for name in L.R5_DG18_MANAGED_NAMED_PINS},dict(L.R5_DG18_MANAGED_NAMED_PINS))
  raw=(self.root/LOADER).read_bytes()
  self.assertEqual(S.HOSTED_R5_DG18_MANAGED_NAMED_LOADER_PIN,{'bytes':len(raw),'sha256':sha(raw)})
  direct.CHECK();current.CHECK();retained.CHECK();older.CHECK()

 def test_adjacent_compilers_and_changed_inherited_selector_refuse(self):
  L=self.L;S=self.S
  compiler=self.root/COMPILER;current=compiler.read_bytes()
  history=self.root/L.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
  old=history.read_bytes()
  compiler.write_bytes(old)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):S.hosted_current_owner(self.root)
  compiler.write_bytes(current)
  history.write_bytes(current)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION).load()
  history.write_bytes(old)
  older_history=self.root/L.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
  older=older_history.read_bytes();older_history.write_bytes(current)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_COMPLEMENTARY_SOURCE_REVISION).load()
  older_history.write_bytes(older)
  selected=self.root/L._selection(L.R5_HOSTED_PROFILE,L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION)[1]
  held=selected.read_bytes()
  selected.write_bytes((self.root/L.R5_R0010_RELEASE_IDENTITY_BASE_SELECTION).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '):S.hosted_current_owner(self.root)
  selected.write_bytes(held);S.hosted_current_owner(self.root).CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class Realhost0175CurrentReceiving(unittest.TestCase):
 def setUp(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v47-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_final_admission_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  self.temp=tempfile.TemporaryDirectory(prefix='c5-realhost-0175-source-')
  self.addCleanup(self.temp.cleanup)
  parent=Path(self.temp.name)
  self.root=parent/'current'
  declared=load(ROOT/LOADER,'realhost_0175_current_declarations')
  current=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_REALHOST_0175_SOURCE_REVISION)
  prior=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_MANAGED_NAMED_SOURCE_REVISION)
  older=declared._selection(declared.R5_HOSTED_PROFILE,declared.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION)
  names={LOADER,'scripts/qualify-work-graph-c5-setup.py',*current[0],*prior[0],*older[0],
         declared.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,
         declared.R5_DG18_REALHOST_0175_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0],
         declared.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0],
         declared.R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]}
  for name in sorted(names):
   source=retained_source(name);target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(source.read_bytes());target.chmod(source.stat().st_mode & 0o777)
  self.L=load(self.root/LOADER,'realhost_0175_current_source_owner')
  self.S=load(self.root/'scripts/qualify-work-graph-c5-setup.py','realhost_0175_current_held_owner')
  self.prior_root=_realhost_0175_fixture['materialize'](CHECKOUT,parent/'prior','c5')
  self.prior=load(self.prior_root/LOADER,'realhost_0175_prior_v46_declarations')
  self.prior_setup=load(self.prior_root/'scripts/qualify-work-graph-c5-setup.py','realhost_0175_prior_v46_held_owner')

 def test_current_selection_preserves_v46_and_changes_only_reviewed_selectors(self):
  L=self.L;prior=self.prior
  revision=L.R5_DG18_REALHOST_0175_SOURCE_REVISION
  self.assertEqual(revision,'R5_HOSTED_UBUNTU24_DG18_REALHOST_0175_SOURCE_20261209_V47')
  self.assertNotIn(revision,{v for n,v in vars(prior).items() if n.endswith('SOURCE_REVISION') and type(v) is str})
  for name in (n for n in vars(prior) if n.isupper() and n!='ROOT'):
   self.assertEqual(literal(getattr(L,name)),literal(getattr(prior,name)),name)
  for name in (n for n in vars(self.prior_setup) if n.endswith('LOADER_PIN')):
   self.assertEqual(getattr(self.S,name),getattr(self.prior_setup,name),name)
  old=prior._selection(prior.R5_HOSTED_PROFILE,prior.R5_DG18_MANAGED_NAMED_SOURCE_REVISION)
  self.assertEqual(literal(L._selection(L.R5_HOSTED_PROFILE,L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION)),literal(old))
  current=L._selection(L.R5_HOSTED_PROFILE,revision)
  self.assertEqual(set(current[0])-set(old[0]),{current[1],current[3]})
  self.assertEqual(set(old[0])-set(current[0]),{old[1],old[3]})
  self.assertEqual({name for name in set(old[0])&set(current[0]) if old[0][name]!=current[0][name]},{COMPILER})
  self.assertEqual(current[0][COMPILER],sha((self.root/COMPILER).read_bytes()))
  self.assertEqual(current[2],old[2])
  old_origins=dict(old[4]);old_origins['base_actual_member']=current[1]
  self.assertEqual(dict(current[4]),old_origins)
  for member in (old[1],old[3]):
   self.assertEqual((self.root/member).read_bytes(),(self.prior_root/member).read_bytes(),member)
   self.assertEqual(sha((self.root/member).read_bytes()),old[0][member],member)
  base=json.loads((self.root/current[1]).read_bytes())
  old_base=json.loads((self.prior_root/old[1]).read_bytes())
  self.assertEqual(base['expected_archive_members'],{'canonical_plugin':76,'standalone_compatibility':73})
  self.assertEqual(base['payload_sources'],old_base['payload_sources'])
  self.assertEqual({name for name in base['programs'] if base['programs'][name]!=old_base['programs'][name]},
                   {'scripts/package-contract.py'})
  for name,pin in base['programs'].items():
   self.assertEqual(sha(retained_source(name).read_bytes()),pin,name)
  retained_base=dict(base);retained_base['programs']=old_base['programs'];retained_base['authoring_observation']=old_base['authoring_observation']
  self.assertEqual(retained_base,old_base)
  execution=json.loads((self.root/current[3]).read_bytes())
  old_execution=json.loads((self.prior_root/old[3]).read_bytes())
  execution['selection_origins']=old_execution['selection_origins'];execution['authoring_observation']=old_execution['authoring_observation']
  self.assertEqual(execution,old_execution)
  for profile in ('foreign',True,L.CURRENT_PROFILE):
   with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):
    L._selection(profile,revision)
  class StringSubclass(str):pass
  for profile,selected in ((StringSubclass(L.R5_HOSTED_PROFILE),revision),(L.R5_HOSTED_PROFILE,StringSubclass(revision))):
   with self.assertRaisesRegex(ValueError,'fixed R5 hosted source profile'):L._selection(profile,selected)
  with self.assertRaisesRegex(ValueError,'Unknown fixed C5'):
   L._selection(L.R5_HOSTED_PROFILE,'unreviewed-realhost-0175-successor')

 def test_current_v46_and_v45_compilers_have_distinct_held_receiving(self):
  L=self.L;S=self.S
  current_raw=(self.root/COMPILER).read_bytes()
  self.assertLessEqual(len(current_raw),524288)
  path,pin=L.R5_DG18_REALHOST_0175_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER]
  retained_raw=(self.root/path).read_bytes()
  self.assertEqual((len(retained_raw),sha(retained_raw)),(262655, '5ed3c08caf345bdc71d78bb6cdd9d538b8632ce877d993f659d17070aa4498ca'))
  self.assertEqual(retained_raw,(self.prior_root/COMPILER).read_bytes())
  self.assertEqual(pin,sha(retained_raw));self.assertNotEqual(current_raw,retained_raw)
  older_path,older_pin=L.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER]
  older_raw=(self.root/older_path).read_bytes()
  self.assertEqual((len(older_raw),sha(older_raw)),(262495,'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05'))
  self.assertEqual(older_pin,sha(older_raw))
  direct=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_REALHOST_0175_SOURCE_REVISION).load()
  current=S.hosted_current_owner(self.root)
  retained=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION).load()
  older=L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION).load()
  self.assertEqual(direct.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(current.Q.LOADED_COMPILER,current_raw)
  self.assertEqual(retained.Q.LOADED_COMPILER,retained_raw)
  self.assertEqual(older.Q.LOADED_COMPILER,older_raw)
  self.assertEqual({name:sha(current.SOURCES[name][0]) for name in L.R5_DG18_REALHOST_0175_PINS},dict(L.R5_DG18_REALHOST_0175_PINS))
  raw=(self.root/LOADER).read_bytes()
  self.assertEqual(S.HOSTED_R5_DG18_REALHOST_0175_LOADER_PIN,{'bytes':len(raw),'sha256':sha(raw)})
  direct.CHECK();current.CHECK();retained.CHECK();older.CHECK()

 def test_adjacent_compilers_and_changed_successor_selector_refuse(self):
  L=self.L;S=self.S
  compiler=self.root/COMPILER;current=compiler.read_bytes()
  history=self.root/L.R5_DG18_REALHOST_0175_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
  old=history.read_bytes()
  compiler.write_bytes(old)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):S.hosted_current_owner(self.root)
  compiler.write_bytes(current)
  history.write_bytes(current)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_MANAGED_NAMED_SOURCE_REVISION).load()
  history.write_bytes(old)
  older_history=self.root/L.R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
  older=older_history.read_bytes();older_history.write_bytes(current)
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '+COMPILER):
   L._Engine(L.R5_HOSTED_PROFILE,source_revision=L.R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION).load()
  older_history.write_bytes(older)
  selected=self.root/L._selection(L.R5_HOSTED_PROFILE,L.R5_DG18_REALHOST_0175_SOURCE_REVISION)[1]
  held=selected.read_bytes()
  selected.write_bytes((self.root/L.R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION).read_bytes())
  with self.assertRaisesRegex(ValueError,'Unsupported fixed C5 execution member: '):S.hosted_current_owner(self.root)
  selected.write_bytes(held);S.hosted_current_owner(self.root).CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class FinalAdmissionReceiving(unittest.TestCase):
 def test_v48_held_selection_and_frozen_v47(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v48-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_ordinary_progress_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'final_admission_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','final_admission_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_final_admission_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'final_admission_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_FINAL_ADMISSION_SOURCE_REVISION
   previous=L.R5_DG18_REALHOST_0175_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class OrdinaryProgressReceiving(unittest.TestCase):
 def test_v49_held_selection_and_frozen_v48(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v49-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_typed_continuity_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'ordinary_progress_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','ordinary_progress_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_ordinary_progress_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'ordinary_progress_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION
   previous=L.R5_DG18_FINAL_ADMISSION_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class TypedContinuityReceiving(unittest.TestCase):
 def test_v50_held_selection_and_frozen_v49(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v50-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_selected_action_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'typed_continuity_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','typed_continuity_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_typed_continuity_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'typed_continuity_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION
   previous=L.R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class SelectedActionReceiving(unittest.TestCase):
 def test_v51_held_selection_and_frozen_v50(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v51-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_serial_archive_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'selected_action_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','selected_action_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_selected_action_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'selected_action_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_SELECTED_ACTION_SOURCE_REVISION
   previous=L.R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class SerialArchiveReceiving(unittest.TestCase):
 def test_v52_held_selection_and_frozen_v51(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v52-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_receiving_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'serial_archive_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','serial_archive_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_serial_archive_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'serial_archive_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION
   previous=L.R5_DG18_SELECTED_ACTION_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class OperationalReceiving(unittest.TestCase):
 def test_v53_held_selection_and_frozen_v52(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v53-retained-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_lifecycle_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'receiving_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','receiving_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_receiving_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'receiving_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_RECEIVING_SOURCE_REVISION
   previous=L.R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


@unittest.skipUnless(os.name=='posix','C5 source custody needs POSIX descriptor/mode controls')
class LifecycleGate(unittest.TestCase):
 def test_v54_held_selection_and_frozen_v53(self):
  retained_temp=tempfile.TemporaryDirectory(prefix='c5-v54-context-')
  self.addCleanup(retained_temp.cleanup)
  retained=_dg21_fixture['materialize'](CHECKOUT,Path(retained_temp.name),'c5')
  self.enterContext(mock.patch.dict(globals(),ROOT=retained))
  L=load(ROOT/LOADER,'lifecycle_loader')
  S=load(ROOT/'scripts/qualify-work-graph-c5-setup.py','lifecycle_setup')
  with tempfile.TemporaryDirectory() as td:
   prior=_lifecycle_fixture['materialize'](CHECKOUT,Path(td)/'prior','c5')
   old=load(prior/LOADER,'lifecycle_prior')
   for key in vars(old):
    if key.isupper() and key!='ROOT':
     self.assertEqual(literal(getattr(L,key)),literal(getattr(old,key)),key)
   revision=L.R5_DG18_LIFECYCLE_SOURCE_REVISION
   previous=L.R5_DG18_RECEIVING_SOURCE_REVISION
   selection=L._selection(L.R5_HOSTED_PROFILE,revision)
   held=L._selection(L.R5_HOSTED_PROFILE,previous)
   self.assertEqual(set(selection[0])-set(held[0]),{selection[1],selection[3]})
   self.assertEqual(set(held[0])-set(selection[0]),{held[1],held[3]})
   self.assertEqual({k for k in selection[0].keys() & held[0].keys() if selection[0][k]!=held[0][k]},{COMPILER})
   with self.assertRaises(ValueError):L._selection('foreign',revision)
   current=S.hosted_current_owner(ROOT)
   frozen=L._Engine(L.R5_HOSTED_PROFILE,source_revision=previous).load()
   self.assertEqual(current.Q.LOADED_COMPILER,(ROOT/COMPILER).read_bytes())
   self.assertEqual(frozen.Q.LOADED_COMPILER,(prior/COMPILER).read_bytes())
   self.assertNotEqual(current.Q.LOADED_COMPILER,frozen.Q.LOADED_COMPILER)
   current.CHECK();frozen.CHECK()


if __name__=='__main__':
 _realhost_0175_fixture['prime'](CHECKOUT)
 _final_admission_fixture['prime'](CHECKOUT)
 _ordinary_progress_fixture['prime'](CHECKOUT)
 _typed_continuity_fixture['prime'](CHECKOUT)
 _selected_action_fixture['prime'](CHECKOUT)
 _serial_archive_fixture['prime'](CHECKOUT)
 _receiving_fixture['prime'](CHECKOUT)
 _lifecycle_fixture['prime'](CHECKOUT)
 _dg21_fixture['prime'](CHECKOUT)
 _managed_named_fixture['prime'](CHECKOUT)
 _compatibility_fixture['prime'](CHECKOUT)
 fixture=load(ROOT/'tests/c5-selected-source-fixture.py','pre_f_selected_fixture')
 # Immutable SSS specimens are fixture inputs, never a shipping fallback.
 V36_SOURCE_BYTES={}
 for name,size,digest in (
   (LOADER,95966,'bb1aebebc0497c1bde742c81d3a64197eb58eb91cd3be1c86ad86d04a8f1c790'),
   (BUILDER,53998,'b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f'),
   (WRAPPER,29407,'ff22936cb014647e3ea6884e88de65c6cd97a1d9930171fdae205be300adf708'),
   (COMPILER,261675,'4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265'),
   ('scripts/work-graph-completion.py',31121,'76ca102835bc6e766556e4241822d80d5aa5b5b2a18195feb6631edefdd80038')):
  raw=_history_reader['_git'](CHECKOUT,'show','e8019e861e547e620f4ec81785692e51e8836d80:'+name)
  assert (len(raw),sha(raw))==(size,digest),name
  V36_SOURCE_BYTES[name]=raw
 V37_SOURCE_BYTES={}
 for name,size,digest in (
   (LOADER,96951,'a6773573ebb3e42da185651e6fdf3a2a6d542b2b9143a541e92653fbdbc1a389'),
   (BUILDER,53998,'b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f'),
   (WRAPPER,29407,'ff22936cb014647e3ea6884e88de65c6cd97a1d9930171fdae205be300adf708'),
   (COMPILER,261922,'bc097f0ad4e27fbca90272f91f0f0d57cda7c24dbb7425344ce0a85e657ef847'),
   ('scripts/work-graph-completion.py',33317,'8bd3a8db727180a6abb3867023700be67b80b7f43a4b1c43fdf8fe5f33931672')):
  raw=_history_reader['_git'](CHECKOUT,'show','61cd36886d3857f9897f15b4b80185257396834f:'+name)
  assert (len(raw),sha(raw))==(size,digest),name
  V37_SOURCE_BYTES[name]=raw
 V37_QUALIFIER_BYTES=_history_reader['_git'](CHECKOUT,'show','61cd36886d3857f9897f15b4b80185257396834f:scripts/qualify-work-graph-c5-setup.py')
 assert (len(V37_QUALIFIER_BYTES),sha(V37_QUALIFIER_BYTES))==(92058,'78cb67524c78fbf3dafb00b0ed719e80592ad0f3ae8f7da4b9a1da5e3275b35e')
 V38_SOURCE_BYTES={}
 for name,size,digest in (
   (LOADER,98579,'6390d8e9446c7a82c9e0c60e4819c3915618551db8ec8191e63e16c513798a95'),
   (WRAPPER,29348,'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909'),
   (COMPILER,261922,'bc097f0ad4e27fbca90272f91f0f0d57cda7c24dbb7425344ce0a85e657ef847')):
  raw=_history_reader['_git'](CHECKOUT,'show','a17e4f065e8d44e1fb7ddf1a69c0e9790063f5f0:'+name)
  assert (len(raw),sha(raw))==(size,digest),name
  V38_SOURCE_BYTES[name]=raw
 V38_QUALIFIER_BYTES=_history_reader['_git'](CHECKOUT,'show','a17e4f065e8d44e1fb7ddf1a69c0e9790063f5f0:scripts/qualify-work-graph-c5-setup.py')
 parent_inputs=run_path(str(CHECKOUT/'tests/dg21_retained_parents.py'))
 _subject_cache={}
 def SUBJECT_BYTES(commit,name):
  # Merge-parent subjects are read before the dispatch fence; tests only consume the retained bytes.
  if (commit,name) not in _subject_cache:
   if commit+':'+name in parent_inputs['MEMBERS']:
    _subject_cache[commit,name]=parent_inputs['retained_parent'](CHECKOUT,commit,name)
   else:
    _subject_cache[commit,name]=_history_reader['_git'](CHECKOUT,'show',commit+':'+name)
  return _subject_cache[commit,name]
 def V41_SUBJECT_BYTES(name):
  return SUBJECT_BYTES('1d0c64bf25bd2b01094f64353e06713198288133',name)
 _prefetch=load(ROOT/LOADER,'merge_parent_subject_prefetch')
 _pins,_base,_,_,_=_prefetch._selection(_prefetch.R5_HOSTED_PROFILE,_prefetch.R5_R0007_RECURRENCE_SOURCE_REVISION)
 _selected=json.loads((ROOT/_base).read_bytes())
 for _name in sorted({LOADER,_prefetch.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*_pins,
                      *_selected['programs'],*_selected['payload_sources']}-{'scripts/qualify-work-graph-c5-setup.py'}):
  V41_SUBJECT_BYTES(_name)
 SUBJECT_BYTES('40935d69320e16aa7ec1e487df41bc7e3fdad272',BUILDER)
 for _commit in ('262475a05bd0ce422cfb37e84edb3e4cc26f774a','bd92073f4e1cf79edddea2f3079c27eb8b892d91','5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985','1d0c64bf25bd2b01094f64353e06713198288133'):
  for _name in (WRAPPER,BUILDER,COMPILER,LOADER,'scripts/qualify-work-graph-c5-setup.py'):SUBJECT_BYTES(_commit,_name)
 assert (lambda raw:(len(raw),sha(raw)))(V41_SUBJECT_BYTES(LOADER))==(99442,'be48712c7c40aa54e39936d0edca8bf8a63f8fe599320814391cbb3b392bd217')
 assert (len(V38_QUALIFIER_BYTES),sha(V38_QUALIFIER_BYTES))==(92522,'25214656b50c5c8a1529f624e54f7af8d5d7f8efa2858a0eaf3a36615d4c9267')
 V41_SOURCE_BYTES={}
 for name,size,digest in (
   (LOADER,99442,'be48712c7c40aa54e39936d0edca8bf8a63f8fe599320814391cbb3b392bd217'),
   (WRAPPER,29348,'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909'),
   (COMPILER,262082,'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')):
  raw=_history_reader['_git'](CHECKOUT,'show','1d0c64bf25bd2b01094f64353e06713198288133:'+name)
  assert (len(raw),sha(raw))==(size,digest),name
  V41_SOURCE_BYTES[name]=raw
 V41_QUALIFIER_BYTES=_history_reader['_git'](CHECKOUT,'show','1d0c64bf25bd2b01094f64353e06713198288133:scripts/qualify-work-graph-c5-setup.py')
 assert (len(V41_QUALIFIER_BYTES),sha(V41_QUALIFIER_BYTES))==(92906,'d0e345703b19a9ea967bfb244f7922c101018b851965d691277e917575050650')

 V42_SOURCE_BYTES={}
 for name,size,digest in (
   (LOADER,101178,'c718c687d6a9b462b5a13f291ae250ff919c3f07bcee281d53864d0b466a8f9f'),
   (WRAPPER,37552,'614c9120f17a2bf79fef5dbac3b75eda2580d196596cdf321d277bb5c9a35a9b'),
   (COMPILER,262082,'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')):
  raw=_history_reader['_git'](CHECKOUT,'show','40935d69320e16aa7ec1e487df41bc7e3fdad272:'+name)
  assert (len(raw),sha(raw))==(size,digest),name
  V42_SOURCE_BYTES[name]=raw
 V42_QUALIFIER_BYTES=_history_reader['_git'](CHECKOUT,'show','40935d69320e16aa7ec1e487df41bc7e3fdad272:scripts/qualify-work-graph-c5-setup.py')
 assert (len(V42_QUALIFIER_BYTES),sha(V42_QUALIFIER_BYTES))==(93396,'25e791a667c78ed2c6dc08d42a97cad462d66e6770bbdf234afcab3460d82e32')

 # V43 is an immutable historical source context, even after the current tuple advances.
 _v43_pins,_v43_base,_,_,_=_prefetch._selection(_prefetch.R5_HOSTED_PROFILE,_prefetch.R5_COMMISSION03_CLOSURE_SOURCE_REVISION)
 _v43_prior=_prefetch._selection(_prefetch.R5_HOSTED_PROFILE,_prefetch.R5_R0007_RECURRENCE_SOURCE_REVISION)
 _v43_base_members=_commission03_fixture['read_members'](CHECKOUT,(_v43_base,))
 _v43_selected=json.loads(_v43_base_members[_v43_base][0])
 _v43_retained=_prefetch.R5_PRE_COMMISSION03_COMPILER_PHYSICAL_HISTORY[COMPILER][0]
 V43_SOURCE_MEMBERS=_commission03_fixture['read_members'](CHECKOUT,
     {LOADER,'scripts/qualify-work-graph-c5-setup.py',_v43_retained,
      _prefetch.R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER,*_v43_pins,*_v43_prior[0],
      *_v43_selected['programs'],*_v43_selected['payload_sources']})
 assert (lambda raw:(len(raw),sha(raw)))(V43_SOURCE_MEMBERS[LOADER][0])==COMMISSION03_LOADER_PIN
 assert (lambda raw:(len(raw),sha(raw)))(V43_SOURCE_MEMBERS[COMPILER][0])==COMMISSION03_CORE_PIN

 V29_LOADER_BYTES=_history_reader['_git'](CHECKOUT,'show','b617af82eab872f05b0d49eca62273c7da1ca497:'+LOADER)
 v30='344dc83d3ac62f5501bf151e8ab5d5d5d8c1b04a:'
 V30_LOADER_BYTES=_history_reader['_git'](CHECKOUT,'show',v30+LOADER)
 V30_BUILDER_BYTES=_history_reader['_git'](CHECKOUT,'show',v30+BUILDER)
 v31='c7fe463c940e97fe543b6f46850faf75ce7afb81:'
 V31_LOADER_BYTES=_history_reader['_git'](CHECKOUT,'show',v31+LOADER)
 V31_BUILDER_BYTES=_history_reader['_git'](CHECKOUT,'show',v31+BUILDER)
 assert (len(V31_LOADER_BYTES),sha(V31_LOADER_BYTES))==(94468,'eb10c93b0921db32dd2bd5d9156bed566dbbde0fb470fb698042fa11013da595')
 assert (len(V31_BUILDER_BYTES),sha(V31_BUILDER_BYTES))==(53693,'274f990d8c9688cc5ebcd471a069bf4138a78c07e233659f578e07a7f284f4d3')
 PRE_F_MEMBERS=fixture.pre_f_members(CHECKOUT)
 prime_omitted_history(ROOT)
 if CHECKOUT != ROOT:
  prime_omitted_history(CHECKOUT)
 def fence(event,args):
  if event.startswith(('subprocess.','socket.','ctypes.')) or event in ('os.fork','os.exec','os.posix_spawn','os.system','os.kill','os.killpg'):
   raise AssertionError('C5 SOURCE CONTROL ATTEMPTED DISPATCH_OR_NATIVE_EFFECT: '+event)
 sys.addaudithook(fence)
 unittest.main(verbosity=2)
