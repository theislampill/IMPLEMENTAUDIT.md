#!/usr/bin/env python3
"""Replay v3's affected finite receiving, without reopening accepted science.

This works in the private or proposed public edition. It does not execute any
A1/A2/A3 suite, QF02/QF03 investigation, field trial or native implementation.
"""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def execute(args):
 r=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True)
 if r.returncode:raise RuntimeError(r.stderr+'\n'+r.stdout)
 return r.stdout.strip()
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument('--output',type=Path);p=a.parse_args();core=p.core.resolve();v3=core/'corrections/v3';results=[]
 with tempfile.TemporaryDirectory(prefix='imke-s-v3-receiving-') as td:
  temp=Path(td);cc=temp/'v3';shutil.copytree(v3,cc,ignore=shutil.ignore_patterns('__pycache__'))
  cases=[
   ('native_receiving',[cc/'native/receiving.py','--inputs',cc/'native/INPUTS.json','--output',cc/'native/RESULTS.json'],'native/RESULTS.json'),
   ('currentness',[cc/'currentness/currentness_receiving.py','--input',cc/'currentness/receiving-inputs.json','--output',cc/'currentness/receiving-results.json'],'currentness/receiving-results.json'),
   ('currentness_extension',[cc/'currentness_extension/receiving.py','--input',cc/'currentness_extension/INPUTS.json','--output',cc/'currentness_extension/RESULTS.json'],'currentness_extension/RESULTS.json'),
   ('residual_audit',[cc/'residual_audit/receiving.py','--inputs',cc/'residual_audit/INPUTS.json','--output',cc/'residual_audit/RESULTS.json'],'residual_audit/RESULTS.json'),
   ('context_view',[cc/'context_view/receiving.py','--input',cc/'context_view/INPUTS.json','--output',cc/'context_view/RESULTS.json'],'context_view/RESULTS.json'),
   ('finite_native_ports',[cc/'root/finite_ports.py','--inputs',cc/'root/finite-port-inputs.json','--out',cc/'root/finite-port-results.json'],'root/finite-port-results.json'),
   ('additional_partial_ports',[cc/'root/additional_receiving.py','--inputs',cc/'root/additional-inputs.json','--out',cc/'root/additional-results.json'],'root/additional-results.json')]
  cases.append(('qualitative_root_packet',[cc/'root/qualitative_packet.py','--input',cc/'root/qualitative-packet-inputs.json','--output',cc/'root/qualitative-packet-results.json'],'root/qualitative-packet-results.json'))
  for name,args,rel in cases:
   stdout=execute(args);actual=cc/rel;expected=v3/rel
   if actual.read_bytes()!=expected.read_bytes():raise ValueError('Actual receiving output differs: '+rel)
   results.append({'instrument':name,'status':'EXACT_OUTPUT_MATCH','output':'corrections/v3/'+rel,'sha256':sha(actual),'stdout':stdout})
  resultpath=temp/'register-check.json'
  execute([core/'methods/receiving_registry.py','--core',core,'--output',resultpath,'--discriminators'])
  results.append({'instrument':'complete_explicit_receiving_register','status':'PASS','checks':json.loads(resultpath.read_text())})
 report={'schema':'IMKE-S-v3-focused-replay','status':'AFFECTED_RECEIVING_REPLAY_PASS',
  'edition_manifest_sha256':sha(core/'SCIENCE-MANIFEST.json') if (core/'SCIENCE-MANIFEST.json').exists() else None,
  'results':results,'constituent_suites_rerun':0,'accepted_QF02_QF03_suites_rerun':0,'unchanged_S_suites_rerun':0,'new_empirical_trials':0,
  'scientific_acceptance':False,'limit':'Exact finite receiving and current register consistency cannot establish external truth, native efficacy, scholarly novelty or independent terminal acceptance.'}
 if p.output:p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'status':report['status'],'finite_instruments':len(cases),'scientific_acceptance':False}))
if __name__=='__main__':main()
