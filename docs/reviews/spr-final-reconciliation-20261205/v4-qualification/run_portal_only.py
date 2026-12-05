from pathlib import Path
import datetime, hashlib, json, os, subprocess, sys
root=Path('/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md')
base=Path('/tmp/spr-successor-20261205/portal-contract-repair-20261205')
output=base/'focused-portal-v4'
assert not output.exists()
paths=['scripts/portal-event-capture.py','tests/work-graph-verifier-cases.py','docs/maintenance/R0035-PORTABLE-VERIFIER.md']
def hashes():
 return {p:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for p in paths for b in [(root/p).read_bytes()]}
record={'schema':'spr.portal-contract-focused-execution.v1','baseline_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'scope':'Existing finite actual portal route; no full-canonical equivalence or native acceptance','argv':[sys.executable,'-B','tests/work-graph-verifier-cases.py','--portal-only','--retain-fixtures',str(output)],'cwd':str(root),'environment_override':{'PYTHONDONTWRITEBYTECODE':'1'},'sources_before':hashes(),'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(base/'FOCUSED-PORTAL-START.json').write_text(json.dumps(record,indent=2)+'\n')
with (base/'focused-portal.stdout.log').open('wb') as stdout,(base/'focused-portal.stderr.log').open('wb') as stderr:
 process=subprocess.run(record['argv'],cwd=root,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),stdout=stdout,stderr=stderr)
record.update(exit_code=process.returncode,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources_after=hashes())
record['reviewed_sources_unchanged']=record['sources_before']==record['sources_after']
record['streams']={p.name:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for p in [base/'focused-portal.stdout.log',base/'focused-portal.stderr.log'] for b in [p.read_bytes()]}
(base/'FOCUSED-PORTAL-RESULT.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2),flush=True)
raise SystemExit(process.returncode)
