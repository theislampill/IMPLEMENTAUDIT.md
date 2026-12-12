#!/usr/bin/env python3
"""Replay only the four S finite instruments in temporary copies, not A campaigns."""
import argparse,hashlib,json,platform,shutil,subprocess,sys,tempfile
from pathlib import Path
RUNS=[
 ('root','run-studies.py',['study-inputs.json'],'study-results.json'),
 ('information_models','constructions.py',['construction-inputs.json'],'construction-results.json'),
 ('information_knowledge','finite_cases.py',[],'finite-results.json'),
 ('models_knowledge','action_cover.py',['action-cover-inputs.json'],'action-cover-results.json')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stable(x):
 if isinstance(x,dict):return {k:stable(v) for k,v in x.items() if k not in {'python','python_version'}}
 if isinstance(x,list):return [stable(v) for v in x]
 return x
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--output',type=Path);a=ap.parse_args()
 results=[]
 for branch,script,inputs,output in RUNS:
  src=a.core/'studies'/branch
  with tempfile.TemporaryDirectory(prefix='imke-s-replay-') as td:
   tmp=Path(td)
   for n in [script,*inputs]:shutil.copyfile(src/n,tmp/n)
   r=subprocess.run([sys.executable,str(tmp/script)],cwd=tmp,text=True,capture_output=True,timeout=60)
   if r.returncode:raise RuntimeError(branch+': '+r.stderr[-3000:])
   expected=json.loads((src/output).read_text());actual=json.loads((tmp/output).read_text())
   if stable(expected)!=stable(actual):raise AssertionError('Reproduced scientific output differs: '+branch)
   results.append({'study':branch,'script':script,'script_sha256':sha(src/script),
    'inputs':{n:sha(src/n) for n in inputs},'expected_result_sha256':sha(src/output),
    'replayed_result_sha256':sha(tmp/output),'result':'EXACT_SCIENTIFIC_CONTENT_MATCH',
    'version_fields':'Only python/python_version fields are excluded from semantic comparison; result bytes are separately hashed.'})
 out={'status':'S_FINITE_REPLAY_PASS','python':platform.python_version(),'studies':results,
  'scope':'Temporary-copy execution of S standard-library finite constructions only. No inherited A suite, external observation, native target or independent scientific review. A replay is not a new empirical sample.'}
 if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()
