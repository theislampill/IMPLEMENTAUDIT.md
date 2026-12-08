#!/usr/bin/env python3
"""One fresh diagnostic; STATE/ROADMAP reads are separate workflow actions."""
import datetime, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

SOURCE=Path.cwd().resolve()
OUTPUT=Path(os.environ['RUNNER_TEMP']).resolve()/'commission03-timeout-diagnostic'
CONTROLLER='commission03-diagnostic04'
HEAD=os.environ['GITHUB_SHA']
HELPER=SOURCE/'skills/implementaudit/scripts/claim-run.sh'
STAGE=sys.argv[1]
assert STAGE in ('prepare','read-state','read-roadmap','execute','retain')
assert len(HEAD)==40 and all(c in '0123456789abcdef' for c in HEAD)
assert os.environ['GITHUB_REF']=='refs/heads/diagnostic/commission03-imke-timeout-20261208'
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==HEAD
if STAGE=='prepare':
    assert not OUTPUT.exists()
    OUTPUT.mkdir(mode=0o700)
    (OUTPUT/'bootstrap').mkdir()
    records=[]
else:
    assert OUTPUT.is_dir() and not OUTPUT.is_symlink()
    records=json.loads((OUTPUT/'commands.json').read_text()) if (OUTPUT/'commands.json').is_file() else []
metadata_path=OUTPUT/'bootstrap/context.json'
metadata=json.loads(metadata_path.read_text()) if metadata_path.is_file() else {}
run_root=SOURCE/metadata['run_relative'] if metadata.get('run_relative') else None

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def capture(label,argv,require_zero=True):
    start=now();out=OUTPUT/(label+'.stdout');err=OUTPUT/(label+'.stderr')
    with out.open('xb') as stdout,err.open('xb') as stderr:
        result=subprocess.run([str(x) for x in argv],cwd=SOURCE,stdout=stdout,stderr=stderr)
    row={'label':label,'argv':[str(x) for x in argv],'cwd':str(SOURCE),'started':start,'finished':now(),'exit':result.returncode}
    for role,path in [('stdout',out),('stderr',err)]:
        row[role]={'path':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    records.append(row)
    (OUTPUT/'commands.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(row),flush=True)
    if require_zero and result.returncode:
        print(err.read_text(errors='backslashreplace'),file=sys.stderr,flush=True)
        raise RuntimeError(label+' refused; no dependent execution')
    return result.returncode,out.read_bytes()

status=1;failure=None
try:
    if STAGE=='prepare':
        capture('00-source',['git','show','--no-patch','--format=fuller','HEAD'])
        claim_base=SOURCE/'.IMPLEMENTAUDIT/runs'
        admitted=(not claim_base.exists() or (claim_base.is_dir() and not claim_base.is_symlink() and not any(claim_base.iterdir())))
        metadata={'source_head':HEAD,'run_relative':None,'controller':CONTROLLER,
                  'run_id':os.environ['GITHUB_RUN_ID'],'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],
                  'claim_base_relative':'.IMPLEMENTAUDIT/runs','claim_namespace_admitted':admitted,
                  'claim_population_before':[] if admitted else 'not empty or not ordinary; claim will not execute'}
        metadata_path.write_text(json.dumps(metadata,indent=2)+'\n')
        assert admitted, 'fresh owned claim namespace is not available'
        _,claimed=capture('01-claim',['bash',HELPER,'--controller',CONTROLLER,'commission03 diagnostic04'])
        relative=claimed.decode().strip()
        assert relative.startswith('.IMPLEMENTAUDIT/runs/') and '\n' not in relative
        run_root=SOURCE/relative
        assert run_root.resolve().is_relative_to(SOURCE/'.IMPLEMENTAUDIT/runs')
        metadata['run_relative']=relative
        metadata_path.write_text(json.dumps(metadata,indent=2)+'\n')
        purpose=('Attribute measured active owner-process work inside the identified canonical read calls in the exact first three '
                 'closure-deferral canonical controls, using the exact paired companion/launcher diagnostic source binding and retained reviewed observers in one disposable fixture. '
                 'This is the owner-authorized Commission03 PR349 bounded diagnostic; C3 publication payload, '
                 'acceptance predicates, time bounds and product source remain unchanged.')
        next_action='Execute the exact reviewed owner-process diagnostic once and retain actual complete or partial owner/reader traces, measured process-work summaries and failed or successful result'
        capture('02-author',[sys.executable,'-B',SOURCE/'fixtures/controller-initialization/author_checkpoint.py',
            '--repo',SOURCE,'--run-root',relative,'--source',SOURCE,'--purpose',purpose,'--next-action',next_action])
        _,inspected=capture('03-inspect',['bash',HELPER,'--inspect-controller-initialization',CONTROLLER,'--run-root',relative])
        token=json.loads(inspected)['initialization_token']
        capture('04-activate',['bash',HELPER,'--activate-controller',CONTROLLER,'--run-root',relative,'--expected-initialization',token])
        event='github-'+os.environ['GITHUB_RUN_ID']+'-attempt-'+os.environ['GITHUB_RUN_ATTEMPT']+'-fresh-diagnostic04'
        capture('05-invalidate',['bash',HELPER,'--invalidate-continuity',CONTROLLER,'--boundary','new-session','--event',event])
        status=0
    elif STAGE in ('read-state','read-roadmap'):
        assert metadata['source_head']==HEAD and metadata['controller']==CONTROLLER
        role='STATE' if STAGE=='read-state' else 'ROADMAP'
        label='06-read-state' if role=='STATE' else '07-read-roadmap'
        if role=='ROADMAP':
            assert json.loads((OUTPUT/'stage-result-read-state.json').read_text())['exit']==0
        _,raw=capture(label,['cat',run_root/(role+'.md')])
        print(raw.decode(),flush=True)
        status=0
    elif STAGE=='execute':
        assert metadata['source_head']==HEAD and metadata['controller']==CONTROLLER
        for stage in ('prepare','read-state','read-roadmap'):
            assert json.loads((OUTPUT/('stage-result-'+stage+'.json')).read_text())['exit']==0
        _,resumed=capture('08-resume',['bash',HELPER,'--resume-controller',CONTROLLER,'--boundary','new-session','--epoch','G0001'])
        receipt=resumed.decode().strip()
        assert receipt.startswith('refs/implementaudit/continuity-receipts/') and '@' in receipt and '\n' not in receipt
        capture('09-verify',['bash',HELPER,'--verify-resume-receipt',receipt])
        capture('10-require',['bash',HELPER,'--require-current-continuity',CONTROLLER])
        print('VERIFIED_CONTINUITY_RECEIPT '+receipt+'; fresh controller '+CONTROLLER+'; G0001; one reviewed diagnostic is next.',flush=True)
        _,phase=capture('11-phase-read',['cat',run_root/'phases/phase-1.md'])
        capture('12-phase-validation',['bash',SOURCE/'skills/implementaudit/scripts/validate-phase.sh',run_root/'phases/phase-1.md'])
        print('IMPLEMENTAUDIT_PHASE_START\nPhase: 1 — bounded hosted diagnostic04',flush=True)
        for field in ('Task:','Type:','Run root:','Baseline ref:','Owner/source:','Audit object:'):
            lines=[line for line in phase.decode().splitlines() if line.startswith(field)]
            assert len(lines)==1, 'phase header is ambiguous: '+field
            print(lines[0],flush=True)
        print('SMOKE_A: actual source '+HEAD+' and fresh claim/currentness received; exact runtime pins are checked and captured by the harness before its first fixture setup. No diagnostic result is yet claimed.',flush=True)
        harness=SOURCE/'.github/commission03-timeout-diagnostic/diagnose_first_three.py'
        status,_=capture('13-diagnostic',[sys.executable,'-B',harness,'--execute','--source',SOURCE,'--output',OUTPUT/'occurrence01'],False)
        result=OUTPUT/'occurrence01/RESULT.json'
        if result.is_file():
            data=json.loads(result.read_text())
            print(json.dumps({k:data.get(k) for k in ('actual_control_count','unittest_success','diagnostic_capture_complete','reader_capture_status','child_trace','reader_trace','owner_trace','receiving_errors')},indent=2),flush=True)
        else:
            status=1;failure='No diagnostic RESULT.json; reached evidence retained.'
    else:
        # A refused claim may leave a real partial root. Retain the entire
        # exclusively admitted new namespace even when no successful path was returned.
        retained=[]
        if metadata.get('claim_namespace_admitted'):
            claim_base=SOURCE/metadata['claim_base_relative']
            if claim_base.exists():
                assert claim_base.is_dir() and not claim_base.is_symlink()
                for reached in sorted(claim_base.iterdir()):
                    assert reached.is_dir() and not reached.is_symlink()
                    assert reached.resolve().parent==claim_base.resolve()
                    target=OUTPUT/'bootstrap/claimed-roots'/reached.name
                    shutil.copytree(reached,target)
                    retained.append({'source':str(reached),'retained':target.relative_to(OUTPUT).as_posix()})
        (OUTPUT/'bootstrap/reached-claims.json').write_text(json.dumps({'claim_success':bool(metadata.get('run_relative')),'retained':retained,'scope':'Actual reached fresh preparation; retention does not assert activation or currentness.'},indent=2)+'\n')
        code,refs=capture('14-actual-refs',['git','for-each-ref','--format=%(refname) %(objectname)','refs/implementaudit'],False)
        assert code==0
        objects=OUTPUT/'bootstrap/objects';objects.mkdir()
        for line in refs.decode('ascii').splitlines():
            name,oid=line.split(' ')
            assert len(oid)==40 and all(c in '0123456789abcdef' for c in oid)
            body=subprocess.run(['git','cat-file','blob',oid],cwd=SOURCE,capture_output=True)
            (objects/(oid+'.blob')).write_bytes(body.stdout)
            (objects/(oid+'.stderr')).write_bytes(body.stderr)
            assert body.returncode==0
        files=[]
        for path in sorted(OUTPUT.rglob('*')):
            if path.is_file():
                raw=path.read_bytes()
                files.append({'path':path.relative_to(OUTPUT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        (OUTPUT/'LAUNCH-RESULT.json').write_text(json.dumps({'finished':now(),'source_head':HEAD,'context':metadata,
            'stages':[json.loads(p.read_text()) for p in sorted(OUTPUT.glob('stage-result-*.json'))],
            'scope':'One instrumented diagnostic, not unchanged-source qualification or historical failure attribution. Fresh controller evidence is not original Commission03 custody. No audit completion is asserted.',
            'files':files},indent=2)+'\n')
        status=0
except BaseException as exc:
    status=1;failure=type(exc).__name__+': '+str(exc)
    print(failure,file=sys.stderr,flush=True)
finally:
    with (OUTPUT/('stage-result-'+STAGE+'.json')).open('x') as handle:
        json.dump({'stage':STAGE,'finished':now(),'exit':status,'failure':failure,'source_head':HEAD},handle,indent=2)
        handle.write('\n')
    print('COMMISSION03_DIAGNOSTIC_STAGE_FINISHED '+STAGE+' exit='+str(status),flush=True)
sys.exit(status)
