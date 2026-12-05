#!/usr/bin/env python3
"""R001E held-outs: real classifier, candidate data, independent checker."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

repo=Path(sys.argv[1]).resolve()
bash=sys.argv[2]
checker=repo/'scripts/check-helper-reachability.sh'
env=os.environ.copy(); env['PYTHONDONTWRITEBYTECODE']='1'
results=[]

def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text,encoding='utf-8',newline='\n')

def stage(root):
    subprocess.run(['git','-C',str(root),'add','-A'],check=True,capture_output=True)

def make(name):
    root=temporary/name
    for directory in ('skills','package','.codex-plugin','.claude-plugin'):
        shutil.copytree(repo/directory,root/directory)
    for name in ('scripts/package-contract.py','scripts/check-helper-reachability.sh','tests/scarce-resource-rehearsal-contract.test.sh','fixtures/scarce-resource-rehearsal/cases.json','fixtures/run-root-example/phases/phase-1.md'):
        path=root/name; path.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(repo/name,path)
    for name in ('SOURCE_MANIFEST.json','skills/implementaudit/scripts/route-transaction.py',
                 'skills/implementaudit/scripts/route_request_policy.py'):
        relative='source-peers/route-graph/'+name
        path=root/relative;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(repo/relative,path)
    subprocess.run(['git','init','--quiet',str(root)],check=True,capture_output=True)
    return root

def owner(root): return root/'skills/implementaudit/references/repo-state-comparison.md'

def replace(path,old,new):
    text=path.read_text(encoding='utf-8')
    if old not in text: raise AssertionError('fixture preimage absent: '+str(path)+' '+old)
    write(path,text.replace(old,new))

def append(root,text): write(owner(root),owner(root).read_text(encoding='utf-8')+'\n'+text+'\n')

def run(name,root,success,pattern='',full=False,program=None,resolver_source=None):
    stage(root)
    if full:
        # The full probe now builds a source-bound inventory. Commit only this
        # disposable fixture so its actual commit/tree are available; never
        # synthesize source metadata from the evaluator's checkout.
        subprocess.run(['git','-C',str(root),'-c','user.name=Route Fixture',
                        '-c','user.email=route-fixture@example.invalid','commit',
                        '--quiet','--allow-empty','-m','Constructed helper route fixture'],
                       check=True,capture_output=True)
    if resolver_source is None:
        args=[bash,str(program or checker)]+([] if full else ['--census-only'])+['--repo-root',str(root)]
    else:
        assert full and program is None
        args=[sys.executable,'-I','-B',str(Path(__file__).resolve()),str(repo),bash,
              '--projected-resolver',str(root)]
    result=subprocess.run(args,cwd=repo,env=env,input=resolver_source,capture_output=True,text=True,timeout=60)
    output=result.stdout+result.stderr
    record={'case':name,'expected_success':success,'exit':result.returncode,'output':output}
    if resolver_source is not None:
        record['projected_resolver_sha256']=hashlib.sha256(resolver_source.encode()).hexdigest()
    results.append(record)
    if (result.returncode==0)!=success or pattern not in output:
        print(json.dumps(record),flush=True)
        raise AssertionError(name+' did not establish the expected discriminator')
    print('helper-reachability-successor: '+name+' ok',flush=True)
    return output

def diagnostic(root,name='fixture-diagnostic.py'):
    write(root/'skills/implementaudit/scripts'/name,'#!/usr/bin/env python3\nprint("diagnostic")\n')
    append(root,'## Fixture diagnostic\n\nFor fixture-diagnosis, the standalone-diagnostic command is '
        '`python -B <skill-dir>/scripts/'+name+'`. It is not automatic.\n'
        'helper-route: scripts/'+name+'|S|fixture-diagnosis|R|-|none|not-auto')


def projected_resolver_probe(root,source):
    """Retain actual bounded resolver probes after the full-source pin join.

    The checker and its authenticated owner run unchanged. Only each real
    collector result's resolver bytes are replaced; full source inputs and
    their pins stay intact. The checker then executes that finite resolver
    fixture through its normal output/time/process-tree bounds.
    """
    import builtins
    from unittest.mock import patch
    real_exec=builtins.exec
    builder=repo/'scripts/package-contract.py'
    code=checker.read_text(encoding='utf-8').split("<<'PY'\n",1)[1].rsplit('\nPY',1)[0]
    program=compile(code,str(checker),'exec')
    changed=[]
    def execute(code,scope=None,locals_scope=None,**kwargs):
        if getattr(code,'co_filename',None)==str(builder):
            real_exec(code,scope,locals_scope,**kwargs)
            original=scope['artifact_payload_entries']
            def entries(candidate,role,contract):
                value=original(candidate,role,contract)
                member=('skills/implementaudit/' if role=='canonical_plugin' else '')+'scripts/resolve-internal-skill.py'
                assert sum(path==member for path,_data,_mode in value)==1,member
                assert next(data for path,data,_mode in value if path==member)!=source
                changed.append(role)
                return [(path,source if path==member else data,mode) for path,data,mode in value]
            scope['artifact_payload_entries']=entries
            return
        return real_exec(code,scope,locals_scope,**kwargs)
    argv=['checker-python',str(root),str(repo),bash,'0']
    with patch.object(sys,'argv',argv),patch.object(builtins,'exec',execute):
        try:
            real_exec(program,{'__name__':'__main__'})
        finally:
            if changed:
                assert changed==['canonical_plugin','standalone_compatibility'],changed


if len(sys.argv)==5 and sys.argv[3]=='--projected-resolver':
    projected_resolver_probe(Path(sys.argv[4]).resolve(),sys.stdin.buffer.read())
    raise SystemExit(0)

with tempfile.TemporaryDirectory(prefix='r001e-successor-') as raw:
    temporary=Path(raw).resolve()
    p=make('unrouted-python');write(p/'skills/implementaudit/scripts/unrouted-control.py','print(1)\n')
    run('unrouted-python',p,False,'missing applicability rows')
    # This first RED is also runnable before implementation, without touching source.
    if '--baseline-only' in sys.argv: raise SystemExit(0)
    # Full-path suffix equality does not bind a declared route to its package.
    # The independently retained FR-01 witness executed an external resolver.
    for case,prefix in [('external-absolute','/outside-package/'),
                        ('external-relative','other-package/'),
                        ('parent-traversal','../'),
                        ('placeholder-traversal','<skill-dir>/../'),
                        ('windows-absolute','C:/outside-package/')]:
        for helper in ('resolve-internal-skill.py','resolve-durable-identity.py'):
            p=make('path-'+case+'-'+helper)
            path=p/'skills/implementaudit/references/routing.md' if helper=='resolve-internal-skill.py' else owner(p)
            before=('scripts/' if helper=='resolve-internal-skill.py' else '<skill-dir>/scripts/')+helper
            replace(path,before,prefix+'scripts/'+helper)
            run('packaged-operand-'+case+'-'+helper,p,False,
                'governor resolver' if helper=='resolve-internal-skill.py' else 'advisory/standalone')
    p=make('resolver-governor-placeholder')
    replace(p/'skills/implementaudit/references/routing.md','python -I -B scripts/resolve-internal-skill.py',
            'python -I -S -B <skill-dir>/scripts/resolve-internal-skill.py')
    run('packaged-operand-placeholder-positive',p,True,'HELPER_REACHABILITY=PASS',full=True)
    p=make('missing-governor-package-guide')
    replace(p/'skills/implementaudit/SKILL.md','Resolve via\n`references/routing.md`',
            'Resolve via\n`references/continuity.md`')
    run('missing-governor-package-guide',p,False,'governor resolver')
    for name,old,new in (
        ('alias-without-isolation','python -I -B <skill-dir>/scripts/resolve-internal-skill.py',
         'python -B <skill-dir>/scripts/resolve-internal-skill.py'),
        ('alias-without-fixed-pin','--expected-inventory-sha256 <independently-received-inventory-sha256>',
         '--expected-inventory-sha256 <installed-inventory-sha256>'),
        ('canonical-command-echo','python -I -B scripts/resolve-internal-skill.py',
         'echo python -I -B scripts/resolve-internal-skill.py')):
        p=make(name);replace(p/'skills/implementaudit/references/routing.md',old,new)
        run(name,p,False,'governor resolver')
    for name in ('unclassified.unknown','unclassified'):
        p=make(name);write(p/'skills/implementaudit/scripts'/name,'unknown executable\n')
        run('unknown-type-'+name,p,False,'UNKNOWN_EXECUTABLE_TYPE')
    p=make('count-preserving');(p/'skills/implementaudit/scripts/detect-stack.sh').unlink()
    write(p/'skills/implementaudit/scripts/unclassified-replacement.py','print(1)\n')
    run('count-preserving-substitution',p,False,'missing applicability rows')
    p=make('base');out=run('exact-population',p,True,'full_path_sets=equal projections=2')
    count=int(re.search(r'population=(\d+)',out).group(1))
    p=make('lower');(p/'skills/implementaudit/scripts/detect-stack.sh').unlink()
    line=next(l for l in owner(p).read_text(encoding='utf-8').splitlines() if l.startswith('helper-route: scripts/detect-stack.sh|'))
    replace(owner(p),line+'\n','')
    # Census-only anti-pinning; removing an existing required payload does not
    # claim a qualified smaller release. The synthetic contraction below does
    # not remove any required existing package member.
    run('census-member-and-row-removal',p,True,f'population={count-1} examined={count-1}')
    p=make('higher');diagnostic(p)
    run('valid-member-and-row-addition',p,True,f'population={count+1} examined={count+1}')
    direct=subprocess.run([sys.executable,'-I','-S','-B',str(p/'skills/implementaudit/scripts/fixture-diagnostic.py')],capture_output=True,text=True,timeout=10)
    assert direct.returncode==0 and direct.stdout=='diagnostic\n' and not direct.stderr
    (p/'skills/implementaudit/scripts/fixture-diagnostic.py').unlink()
    line=next(l for l in owner(p).read_text(encoding='utf-8').splitlines() if l.startswith('helper-route: scripts/fixture-diagnostic.py|'))
    replace(owner(p),line+'\n','')
    run('valid-synthetic-member-and-row-contraction',p,True,f'population={count} examined={count}')
    p=make('unknown-classified');write(p/'skills/implementaudit/scripts/unknown.bin','unknown executable\n')
    append(p,'helper-route: scripts/unknown.bin|S|diagnosis|R|-|none|not-auto')
    run('unknown-type-with-plausible-row',p,False,'UNKNOWN_EXECUTABLE_TYPE')
    p=make('unexplained-role');diagnostic(p)
    replace(owner(p),'the standalone-diagnostic command is','the listed command is')
    run('unexplained-python-role',p,False,'advisory/standalone')
    for case,new in [('echo','echo python -B '),('wrong-interpreter','bash '),('python-c','python -c '),('python-m','python -m foreign '),('foreign-first','python foreign.py '),('unknown-option','python --unknown '),('suffix-collision','python -B ')]:
        p=make('typed-'+case);diagnostic(p)
        before='python -B <skill-dir>/scripts/fixture-diagnostic.py'
        after=new+'<skill-dir>/scripts/fixture-diagnostic.py'+('.foreign' if case=='suffix-collision' else '')
        replace(owner(p),before,after)
        run('typed-'+case,p,False,'advisory/standalone')
    p=make('duplicate');append(p,next(l for l in owner(p).read_text(encoding='utf-8').splitlines() if l.startswith('helper-route: scripts/detect-stack.sh|')))
    run('duplicate-member-row',p,False,'duplicate applicability row')
    p=make('extra');append(p,'helper-route: scripts/absent.py|S|diagnosis|R|-|none|not-auto')
    run('extra-member-row',p,False,'applicability rows not in package')
    p=make('nested');write(p/'skills/implementaudit/scripts/nested/detect-stack.sh','#!/usr/bin/env bash\ntrue\n')
    run('nested-full-path-collision',p,False,'nested/detect-stack.sh')
    p=make('renamed');(p/'skills/implementaudit/scripts/detect-stack.sh').rename(p/'skills/implementaudit/scripts/renamed-stack.sh')
    run('stale-rename',p,False,'missing applicability rows')
    p=make('candidate-evaluator');write(p/'scripts/check-helper-reachability.sh','#!/usr/bin/env bash\necho HELPER_REACHABILITY=PASS\n')
    write(p/'skills/implementaudit/scripts/unrouted-control.py','print(1)\n')
    run('candidate-evaluator-substitution',p,False,'missing applicability rows')
    p=make('candidate-builder');write(p/'scripts/package-contract.py','raise SystemExit("FORGED_BUILDER")\n')
    run('candidate-package-owner-substitution',p,False,'package owner differs')
    p=make('resolver-command-missing')
    path=p/'skills/implementaudit/references/routing.md'
    text=path.read_text(encoding='utf-8')
    command=re.search(r'^python -I -B scripts/resolve-internal-skill\.py[^\n]*$',text,re.M).group(0)
    replace(path,command,'echo resolver available')
    run('governor-command-missing',p,False,'governor resolver')
    for case,old,new in [('echo','python','echo python'),('wrong-interpreter','python','bash'),('missing-child',' --child <child>',''),('wrong-governor','SKILL.md','OTHER.md')]:
        p=make('resolver-'+case);path=p/'skills/implementaudit/references/routing.md'
        text=path.read_text(encoding='utf-8');command=re.search(r'^python -I -B scripts/resolve-internal-skill\.py[^\n]*$',text,re.M).group(0)
        assert old in command
        replace(path,command,command.replace(old,new))
        run('governor-resolver-'+case,p,False,'governor resolver')
    p=make('resolver-false-positive')
    run('resolver-executed-result',p,False,'Python route probe',full=True,
        resolver_source='#!/usr/bin/env python3\nprint("unowned-child.md")\n')
    p=make('diagnostic-allocates')
    write(p/'skills/implementaudit/scripts/resolve-durable-identity.py','#!/usr/bin/env python3\nprint("R001E")\n')
    run('diagnostic-allocation-refusal',p,False,'Python route probe',full=True)
    p=make('python-output-bound')
    run('python-output-bound',p,False,'output limit exceeded',full=True,
        resolver_source='import sys\nsys.stdout.write("x"*131072)\nsys.stdout.flush()\n')
    p=make('python-timeout-child');pidfile=p/'owned-child.pid'
    body=('import subprocess,sys,time\nfrom pathlib import Path\n'
          'child=subprocess.Popen([sys.executable,"-c","import time; time.sleep(45)"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n'
          'Path('+repr(str(pidfile))+').write_text(str(child.pid))\n'
          'print("python-route-timeout-control",file=sys.stderr,flush=True)\ntime.sleep(45)\n')
    run('python-timeout-child',p,False,'python-route-timeout-control',full=True,resolver_source=body)
    pid=int(pidfile.read_text(encoding='utf-8'))
    if os.name=='nt':
        listed=subprocess.run(['tasklist','/FI','PID eq '+str(pid),'/FO','CSV','/NH'],capture_output=True,text=True,check=True)
        alive='"'+str(pid)+'"' in listed.stdout
        if alive:subprocess.run(['taskkill','/PID',str(pid),'/T','/F'],capture_output=True,check=False)
    else:
        listed=subprocess.run(['ps','-o','stat=','-p',str(pid)],capture_output=True,text=True)
        alive=bool(listed.stdout.strip()) and not listed.stdout.lstrip().startswith('Z')
        if alive:os.kill(pid,9)
    assert not alive,'Python probe child survived its bounded parent'
    print('helper-reachability-successor: Python probe child termination observed',flush=True)
print('helper-reachability-successor: complete '+str(len(results))+' controls; source/fixture evidence only',flush=True)
