#!/usr/bin/env python3
"""Restore pinned v3 and its unchanged complete source chain; custody only.

The preserved v3 restoration utility restores v2/v1/launch directly into the
requested current output root. No scientific experiment or review is executed.
"""
import argparse,hashlib,json,os,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath

V3_SHA='6908e6bae4ddf98beef5a4866736c2956f7663f764ef3033bc8ac5bb3470c3ab'
V3_CORE='1d8f5c7d87efd85a3a3f5127c949309746ccef334e755d4a42e25ea1a7df5627'
V3_PUBLIC_CORE='36352f58387beb08ae299619308e617558ba2123bed49d02f65e65a520718162'
V3_PUBLIC='0ff347df723d675c2b21e43d7dcc8d316bd207bba705299914bae7d6d557fe5a'
V3_RESTORE='d548e2a3c32620d51c6f678cc0bb2a5922a1c92cf1cb18caca1889c617961f20'
Q3_SHA='33b2f5720aadb6a1f994a65387b0d392b8e19bcec4222f8258c8715044996f3e'
Q3_MEMBERS=258

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def need(condition,message):
 if not condition:raise ValueError(message)
def safe_target(root,member):
 q=PurePosixPath(member)
 need(not q.is_absolute() and '..' not in q.parts and '\\' not in member and str(q)==member.rstrip('/'),'Unsafe or aliased archive member '+member)
 target=root.joinpath(*q.parts)
 for part in [target,*target.parents]:
  if part==root.parent:break
  need(not part.is_symlink(),'Refuse archive write through existing symbolic link '+str(part))
 return target
def extract(src,dst,expected_members=None):
 dst=Path(dst).resolve();dst.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(src) as z:
  names=z.namelist();need(len(names)==len(set(names)),'Duplicate archive names')
  if expected_members is not None:need(len(names)==expected_members,'Wrong qualification member count')
  for i in z.infolist():
   safe_target(dst,i.filename)
   need(not stat.S_ISLNK(i.external_attr>>16),'Symbolic-link archive member '+i.filename)
  bad=z.testzip();need(bad is None,'Archive CRC mismatch '+str(bad))
  copied=reused=0
  for i in z.infolist():
   target=safe_target(dst,i.filename)
   if i.is_dir():target.mkdir(parents=True,exist_ok=True);continue
   target.parent.mkdir(parents=True,exist_ok=True)
   with z.open(i) as source:
    if target.exists():
     need(target.is_file(),'Existing received path is not a file '+str(target))
     with target.open('rb') as existing:
      while True:
       b=source.read(1<<20);old=existing.read(1<<20)
       need(b==old,'Refuse to replace different received bytes '+str(target))
       if not b:break
     reused+=1
    else:
     fd,tmp=tempfile.mkstemp(prefix='.received-',dir=target.parent)
     try:
      with os.fdopen(fd,'wb') as f:
       for b in iter(lambda:source.read(1<<20),b''):f.write(b)
      os.replace(tmp,target);copied+=1
     finally:
      if os.path.exists(tmp):os.unlink(tmp)
 return {'archive_members':len(names),'new_files':copied,'exact_existing_files_reused':reused}
def main():
 package=Path(__file__).resolve().parents[2]
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--v3-archive',type=Path,default=package/'dependencies/IMKE-S-Author-Package-20261207-v3.zip')
 a.add_argument('--qualification',type=Path,default=package/'dependencies/IMKE-S-v3-Qualification-Evidence.zip')
 a.add_argument('--output',type=Path,default=package);x=a.parse_args()
 for f,h in [(x.v3_archive,V3_SHA),(x.qualification,Q3_SHA)]:
  if not f.is_file():a.error('Exact private dependency absent: '+str(f)+'. The public edition supplies its complete public parents and narrow current receiving check, not these private originals.')
  need(sha(f)==h,'Exact dependency identity mismatch: '+str(f))
 out=x.output.resolve();out.mkdir(parents=True,exist_ok=True)
 v3_receipt=extract(x.v3_archive,out/'prior');v3=out/'prior/IMKE-S-AUTHOR-20261207-v3'
 for rel,h in [('scientific-core/SCIENCE-MANIFEST.json',V3_CORE),('proposed-public-edition/scientific-core/SCIENCE-MANIFEST.json',V3_PUBLIC_CORE),('proposed-public-edition/PUBLIC-MANIFEST.json',V3_PUBLIC),('scientific-core/methods/receive_inputs.py',V3_RESTORE)]:
  need((v3/rel).is_file() and sha(v3/rel)==h,'Preserved v3 identity mismatch: '+rel)
 # Unchanged predecessor custody helper, with current output paths. The exact
 # dependency chain stays nested in v3; restored source trees are not duplicated.
 cp=subprocess.run([sys.executable,str(v3/'scientific-core/methods/receive_inputs.py'),'--output',str(out)],capture_output=True,text=True)
 if cp.returncode:raise RuntimeError(cp.stderr or cp.stdout)
 inherited=json.loads((out/'INPUT-EXTRACTION-RECEIPT.json').read_text())
 q_receipt=extract(x.qualification,out/'qualification-v3',Q3_MEMBERS)
 need(sha(v3/'scientific-core/methods/receive_inputs.py')==V3_RESTORE,'Restoration mutated preserved v3 utility')
 receipt={'schema':'IMKE-S-v4-complete-source-restoration-v1','status':'EXACT_V3_PREDECESSOR_COMPLETE_ADMITTED_CHAIN_AND_V3_QUALIFICATION_RESTORED',
  'predecessor_subject':'IMKE-S-AUTHOR-20261207-v3','predecessor_archive_sha256':V3_SHA,'predecessor_core_manifest_sha256':V3_CORE,
  'predecessor_public_core_manifest_sha256':V3_PUBLIC_CORE,'predecessor_public_payload_manifest_sha256':V3_PUBLIC,'unchanged_v3_restoration_sha256':V3_RESTORE,
  'qualification_v3_archive_sha256':Q3_SHA,'qualification_v3_members':Q3_MEMBERS,'v3_archive_receiving':v3_receipt,'qualification_v3_receiving':q_receipt,
  'nested_v3_restoration_receipt':inherited,'original_launch_receiving':inherited['original_launch_receiving'],
  'source_roots':'scientific-core/data/INPUT-LOCK.json#/source_roots','historical_S_v3_root':'prior/IMKE-S-AUTHOR-20261207-v3',
  'historical_S_v2_root':'prior/IMKE-S-AUTHOR-20261207-v2','historical_S_v1_root':'prior/IMKE-S-AUTHOR-20261206-v1',
  'qualification_v3_root':'qualification-v3','qualification_v2_root':'qualification-v2','qualification_v1_root':'qualification-v1',
  'same_current_source_routes':['inputs','received','prior','qualification-v1','qualification-v2','qualification-v3'],
  'constituent_scientific_scripts_executed':0,'S_scientific_experiments_executed':0,
  'boundary':'Custody only. Both actual v3 judgments and exposure histories remain received predecessor evidence. Neither v4 acceptance, a newly blind reviewer, publication, native authority nor B readiness is created.'}
 (out/'INPUT-EXTRACTION-RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'status':receipt['status'],'qualification_v3_members':Q3_MEMBERS,'scientific_experiments_executed':0,'source_roots':receipt['same_current_source_routes']}))
if __name__=='__main__':main()
