"""One bounded integration check in a disposable local copy; no baseline mutations."""
from pathlib import Path
import shutil,json,sys,subprocess,hashlib
from apply_overlay import apply_overlay

HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parents[1]/'baseline/IMKE-S-AUTHOR-20261206-v1/scientific-core'
TEMP=HERE/'_overlay_check'; core=TEMP/'scientific-core'
if TEMP.exists(): raise SystemExit('Refusing to overwrite an existing overlay-check directory')
files=['studies/information_knowledge/'+f for f in ['contracts.json','blocks.json','pair-accounting.json','pair-summary.json']]
files+=['data/'+f for f in ['S-CANDIDATES.json','CONFIGURATIONS.json','INQUIRY-COVERAGE.json','DOCUMENTATION-DISPOSITIONS.json','SOURCE-DEPENDENCE.json','NEUTRAL-INTAKE.json']]
baseline_hashes={f:hashlib.sha256((BASE/f).read_bytes()).hexdigest() for f in files}
try:
    for f in files:
        dest=core/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(BASE/f,dest)
    correction=core/'corrections/qf02';correction.mkdir(parents=True)
    for f in ['QF02-MEMBER-DISPOSITIONS.json','QF02-OPERANDS.json']:shutil.copyfile(HERE/f,correction/f)
    receipt=apply_overlay(core)
    after1={f:hashlib.sha256((core/f).read_bytes()).hexdigest() for f in files}
    apply_overlay(core)
    after2={f:hashlib.sha256((core/f).read_bytes()).hexdigest() for f in files}
    assert after1==after2,'Overlay is not idempotent'
    intake=json.loads((core/'data/NEUTRAL-INTAKE.json').read_text())
    assert len(intake['base_and_internal_opportunities'])==128 and len(intake['S_opportunities'])==16
    assert sum('QF02_receiving_disposition' in r for r in intake['base_and_internal_opportunities'])==17
    assert len(json.loads((core/'data/DOCUMENTATION-DISPOSITIONS.json').read_text())['dispositions'])==8
    before_intake=json.loads((BASE/'data/NEUTRAL-INTAKE.json').read_text())
    for r,b in zip(intake['base_and_internal_opportunities'],before_intake['base_and_internal_opportunities']):
        assert {k:v for k,v in r.items() if k!='QF02_receiving_disposition'}==b
    # Import the installed live adapter without any sibling evidence JSON. It must
    # resolve the canonical corrections/qf02 directory rather than this workspace.
    cmd=[sys.executable,'-c','import json; from db15_receiving import receive_db15; print(json.dumps(receive_db15("A3:VIS-P06")[0]["received_values_and_operation"]["probabilities"]))']
    r=subprocess.run(cmd,cwd=core/'studies/information_knowledge',capture_output=True,text=True)
    assert r.returncode==0,r.stderr
    assert json.loads(r.stdout)=={'aligned':'1','opposed':'1/2'}
    for f,h in baseline_hashes.items():assert hashlib.sha256((BASE/f).read_bytes()).hexdigest()==h
    result={'status':'AUTHOR_OVERLAY_CHECK_PASS','install':receipt,'idempotent':True,
      'portable_correction_route':True,'inherited_native_intake_content_unchanged':True,
      'DOC_count':8,'inherited_trace_count':128,'S_opportunity_count':16,
      'baseline_files_unchanged':len(files),'authority':'Preparation check only; no independent judgment'}
    (HERE/'QF02-OVERLAY-CHECK.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
finally:
    shutil.rmtree(TEMP)
