"""Run only v3's focused receiving calculations; no predecessor suite is run.

This instrument writes results beside itself. Use the packet's reproduce.py
--convergence-only entry point to execute it in an isolated temporary copy.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
LANES={'diagnosis':'diagnostic_receiving.py','graph':'graph_receiving.py','other_ports':'other_receiving.py'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    outputs={}
    identities=[]
    for lane,script in LANES.items():
        directory=HERE/lane
        run=subprocess.run([sys.executable,str(directory/script)],cwd=directory,text=True,capture_output=True,timeout=60)
        if run.returncode:
            raise RuntimeError(lane+': '+run.stdout+'\n'+run.stderr)
        outputs[lane]=json.loads((directory/'results.json').read_text())
        for name in [script,'inputs.json']:
            p=directory/name
            identities.append({'path':p.relative_to(HERE).as_posix(),'sha256':digest(p)})
    result={
        'schema':'IMKE.A2.existing-operand-receiving.v1',
        'role':'Author convergence evidence; not either independent terminal function',
        'scope':'Receiving existing scientific operands at CMP01/CMP02 and directly dependent ports; no reproduction or reopening of prior nine suites',
        'calculations':outputs,'instrument_and_input_identities':identities,
        'evidence_ceiling':'Exact finite receiving and explicitly labeled parametric derivations; no external adequacy, source-algorithm qualification, benchmark or native capability.',
        'weak_admission_boundary':'The actual missing Safe(both_failed) menu remains absent and the weak-domain common-action branch remains incomplete.',
        'prior_science_rule':'Underlying source fixtures, accepted disciplinary mechanisms and their original evidence remain unchanged.'}
    (HERE/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'RECEIVING_CALCULATIONS_COMPLETED','lanes':list(outputs),'predecessor_suites_run':0}))

if __name__=='__main__':main()
