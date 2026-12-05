"""Adversarial controls on the real checker's load and projection consumers.

Hooks replace bounded I/O/result boundaries only; the checked program and its
committed package owner remain unchanged. No native policy or worker is used.
"""
import builtins, contextlib, hashlib, io, json, re, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch

repo=Path(sys.argv[1]).resolve()
bash=sys.argv[2]
checker=repo/'scripts/check-helper-reachability.sh'
source=checker.read_text(encoding='utf-8').split("<<'PY'\n",1)[1].rsplit('\nPY',1)[0]
program=compile(source,str(checker),'exec')
builder=(repo/'scripts/package-contract.py').resolve()
expected=builder.read_bytes()
real_read=Path.read_bytes; real_compile=builtins.compile; real_exec=builtins.exec
real_popen=subprocess.Popen
results=[]
failures=[]
collected={}
roles=('canonical_plugin','standalone_compatibility')

def case(kind,success,diagnostic='',projection=None):
    reads=0; compiled=[]
    with tempfile.TemporaryDirectory(prefix='r001e-byte-witness-') as raw:
        witness=Path(raw)/'altered-code-executed.txt'
        altered=('from pathlib import Path\nPath('+repr(str(witness))+').write_text("executed")\n').encode()
        altered=altered+b' '*(len(expected)-len(altered))
        assert len(altered)==len(expected) and altered!=expected
        def read(path):
            nonlocal reads
            if path.resolve()==builder:
                reads+=1
                if (kind=='authority-read-substitution' and reads==1) or (kind=='post-preflight-read-substitution' and reads==2):
                    return altered
            return real_read(path)
        def compile_buffer(value,filename,*args,**kwargs):
            if filename==str(builder): compiled.append(hashlib.sha256(value).hexdigest())
            return real_compile(value,filename,*args,**kwargs)
        def execute(code,scope=None,locals_scope=None,**kwargs):
            if getattr(code,'co_filename',None)==str(builder):
                real_exec(code,scope,locals_scope,**kwargs)
                original=scope['artifact_payload_entries']
                def entries(root,role,contract):
                    # Freeze the real collector's immutable result once in
                    # this census process, then copy its list for each control.
                    # Every case still authenticates and compiles the owner.
                    if role not in collected:
                        collected[role]=tuple(original(root,role,contract))
                    value=list(collected[role])
                    if role=='standalone_compatibility':
                        if kind=='executable-projection-divergence':
                            value.append(('scripts/unclassified.opaque',b'unknown executable\n',0o755))
                        elif kind=='mode-projection-divergence':
                            value=[(p,d,0o644 if p=='scripts/detect-stack.sh' else m) for p,d,m in value]
                        elif kind=='classification-projection-divergence':
                            value=[(p,d.replace(b'|S|stack-diagnosis|',b'|R|stack-diagnosis|') if p=='references/repo-state-comparison.md' else d,m) for p,d,m in value]
                        elif kind=='governor-command-projection-divergence':
                            value=[(p,d.replace(b'python -I -B scripts/resolve-internal-skill.py',b'echo python -I -B scripts/resolve-internal-skill.py') if p=='references/routing.md' else d,m) for p,d,m in value]
                    return projection(role,value) if projection is not None else value
                scope['artifact_payload_entries']=entries
                return
            return real_exec(code,scope,locals_scope,**kwargs)
        def popen(argv,*args,**kwargs):
            # These controls parse projected sources only. Any constructor,
            # helper, worker or other non-Git subprocess is an unexpected effect.
            assert isinstance(argv,(list,tuple)) and argv and argv[0]=='git',argv
            return real_popen(argv,*args,**kwargs)
        out=io.StringIO(); err=io.StringIO(); code=0
        argv=['checker-python',str(repo),str(repo),bash,'1']
        with patch.object(sys,'argv',argv),patch.object(Path,'read_bytes',read),patch.object(builtins,'compile',compile_buffer),patch.object(builtins,'exec',execute),patch.object(subprocess,'Popen',popen),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            try: real_exec(program,{'__name__':'__main__'})
            except SystemExit as exc:
                code=exc.code if isinstance(exc.code,int) else 1
                if isinstance(exc.code,str): err.write(exc.code)
        output=out.getvalue()+err.getvalue()
        observed=(code==0)==success and diagnostic in output
        record={'case':kind,'exit':code,'expected_success':success,'expected_diagnostic':diagnostic,
                'discriminator_observed':observed,'builder_reads':reads,'compiled_sha256':compiled,
                'altered_code_executed':witness.exists(),'stdout_stderr':output}
        results.append(record)
        if not observed:failures.append(kind)
        assert not witness.exists(),record
        if kind.endswith('read-substitution'): assert compiled==[],record
        else: assert compiled==[hashlib.sha256(expected).hexdigest()],record
        print(json.dumps(record),flush=True)


def changed_once(raw,before,after):
    assert before != after and raw.count(before)==1,(before,raw.count(before))
    return raw.replace(before,after,1)


def projected_member_case(kind,roles,member,mutate,diagnostic):
    """Change only collector-result bytes, after real source-pair receiving.

    No source owner, builder, checker or expected companion identity is
    repinned. Both roles remain actual builder products outside the explicit
    mutation. Census-only execution does not activate a constructor or route.
    """
    changed=[]
    def projection(role,entries):
        if role not in roles:
            return entries
        path=('skills/implementaudit/' if role=='canonical_plugin' else '')+member
        assert sum(name==path for name,_raw,_mode in entries)==1,path
        changed.append(role)
        return [(name,mutate(raw) if name==path else raw,mode) for name,raw,mode in entries]
    case(kind,False,diagnostic,projection)
    assert sorted(changed)==sorted(roles),(kind,changed,roles)


case('exact-owner-positive',True,'full_path_sets=equal projections=2')
case('authority-read-substitution',False,'not its committed authority')
case('post-preflight-read-substitution',False,'package owner differs')
case('executable-projection-divergence',False,'executable projection parity differs')
case('mode-projection-divergence',False,'executable projection parity differs')
case('classification-projection-divergence',False,'classification projection parity differs')
case('governor-command-projection-divergence',False,'route owner projection parity differs')

# These four retained negatives originally changed the full source shell. The
# package owner's full-owner join now refuses that source before the capture
# checker. Apply the identical defects to the actual derived per-role shell so
# each original caller predicate still receives its intended negative input.
for role in roles:
    for mutation in ('wrong-buffer','missing-digest','wrong-owner','broken-statement'):
        def mutate(raw,mutation=mutation):
            if mutation=='wrong-owner':
                before=re.search(rb'(?m)^expected_bytes = [0-9]+$',raw).group()
                after=b'expected_bytes = '+str(int(before.split(b' = ')[1])+1).encode()
            else:
                before,after={
                    'wrong-buffer':(b'exec(compile(raw, str(path), "exec",',b'exec(compile(b"", str(path), "exec",'),
                    'missing-digest':(b'hashlib.sha256(raw).hexdigest() != expected_sha256',b'False'),
                    'broken-statement':(b'exec(compile(raw, str(path), "exec",',b'exec\n(compile(raw, str(path), "exec",'),
                }[mutation]
            return changed_once(raw,before,after)
        projected_member_case('shell-capture-'+mutation+'-'+role,(role,),
                              'scripts/claim-run.sh',mutate,
                              'caller does not invoke claim-run-rotation.py: scripts/claim-run.sh')

# Retain the historical-mode discriminator at the same downstream seam. Its
# source mutation is otherwise preempted by the full-owner source-pair guard.
def missing_history(raw):
    before=b'--resolve-retained-continuity-predecessor'
    assert before in raw
    return raw.replace(before,b'--not-retained-history')
projected_member_case('R39-HISTORY-FALSE',roles,'scripts/claim-run.sh',missing_history,
                      'mode applicability not implemented: claim-run.sh --resolve-retained-continuity-predecessor')

# Receive exactly one standalone-only constructor and its declaration. The
# existing executable/mode/classification divergence controls above retain the
# separate guard against unrelated role deltas.
constructor='scripts/host-runtime-view.py'
constructor_row=(b'helper-route: scripts/host-runtime-view.py|R|granted-pro-profile|'
                 b'references/routing.md#captured-ordinary-procedures|-|'
                 b'<command> <source-roots> <data-roots> <repo>|no-runtime-grant\n')
for mutation in ('missing','nonexecutable','canonical-leakage'):
    changed=[]
    def projection(role,entries,mutation=mutation):
        expected_role='canonical_plugin' if mutation=='canonical-leakage' else 'standalone_compatibility'
        if role!=expected_role:
            return entries
        changed.append(role)
        if mutation=='canonical-leakage':
            raw=next(data for path,data,_mode in collected['standalone_compatibility'] if path==constructor)
            return entries+[('skills/implementaudit/'+constructor,raw,0o755)]
        assert sum(path==constructor for path,_raw,_mode in entries)==1
        if mutation=='missing':
            return [item for item in entries if item[0]!=constructor]
        return [(path,data,0o644 if path==constructor else mode) for path,data,mode in entries]
    case('constructor-'+mutation,False,'executable projection parity differs',projection)
    assert len(changed)==1,(mutation,changed)

projected_member_case('constructor-row-canonical-leakage',('canonical_plugin',),
                      'references/repo-state-comparison.md',lambda raw:raw+constructor_row,
                      'classification projection parity differs')
for mutation,replacement,diagnostic in (
        ('missing',b'','classification projection parity differs'),
        ('wrong-class',constructor_row.replace(b'|R|',b'|S|'),
         'captured procedural edge absent: host-runtime-view.py')):
    projected_member_case('constructor-row-'+mutation,('standalone_compatibility',),
                          'references/repo-state-comparison.md',
                          lambda raw,replacement=replacement:changed_once(raw,constructor_row,replacement),diagnostic)
projected_member_case('constructor-byte-drift',('standalone_compatibility',),constructor,
                      lambda raw:raw+b'\n# constructed byte drift\n',
                      'captured procedural edge absent: host-runtime-view.py')

# Shared guidance changes in both roles reach the typed procedure receiver;
# single-role changes retain the earlier independent owner-parity predicate.
projected_member_case('shared-instruction-owner-divergence',('standalone_compatibility',),
                      'references/routing.md',lambda raw:raw+b'\nFixture-only owner divergence.\n',
                      'route owner projection parity differs: references/routing.md')
constructor_procedure=(b'with host_view.prepare(command, readonly_roots=source_roots,\n'
                       b'        writable_roots=data_roots, cwd=repo, profile="chatgpt-pro-private-root-v1") as view:\n'
                       b'    process = view["spawn"]()\n'
                       b'    output, error = process.communicate(input=received_stdin)\n'
                       b'    status = process.returncode')
without_context=(b'view = host_view.prepare(command, readonly_roots=source_roots,\n'
                 b'        writable_roots=data_roots, cwd=repo, profile="chatgpt-pro-private-root-v1")\n'
                 b'process = view["spawn"]()\n'
                 b'output, error = process.communicate(input=received_stdin)\n'
                 b'status = process.returncode')
for name,before,after,helper in (
        ('route-procedure-wrong-buffer',b'exec(compile(raw, path, "exec",',b'exec(compile(b"", path, "exec",','route-ordinary.py'),
        ('route-procedure-missing-digest',b'len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_sha256',b'len(raw) != expected_bytes','route-ordinary.py'),
        ('route-procedure-wrong-original-tuple',b'module._R0033_RECEIVED_SOURCE_V1 = (path, raw, identity)',b'module._R0033_RECEIVED_SOURCE_V1 = (path, raw, tuple())','route-ordinary.py'),
        ('constructor-procedure-wrong-custody',b'writable_roots=data_roots, cwd=repo, profile=',b'writable_roots=source_roots, cwd=repo, profile=','host-runtime-view.py'),
        ('constructor-procedure-no-context',constructor_procedure,without_context,'host-runtime-view.py'),
        ('constructor-procedure-no-spawn',b'process = view["spawn"]()',b'process = preexisting_process','host-runtime-view.py'),
        ('constructor-procedure-no-join',b'output, error = process.communicate(input=received_stdin)',b'output, error = "", ""','host-runtime-view.py'),
        ('procedure-loses-output-withholding',b'join the child, then withhold output, error and',b'join the child, then publish output, error and','route-ordinary.py'),
        ('procedure-loses-original-closing',b'every original source capture closes unchanged',b'one current source read closes unchanged','route-ordinary.py')):
    projected_member_case(name,roles,'references/routing.md',
                          lambda raw,before=before,after=after:changed_once(raw,before,after),
                          'captured procedural edge absent: '+helper)

shell_call=re.compile(rb'(?ms)^  run_claim_python "\$rotation_py" -B -c \'\n(.*?)^\' "\$\(dirname "\$0"\)/claim-run-rotation.py" "\$@"$')
def direct_help(raw):
    matches=list(shell_call.finditer(raw));assert len(matches)==1
    match=matches[0]
    return (raw[:match.start()]+b'  rotation_py=(python)\n  "${rotation_py[@]}" "$(dirname "$0")/claim-run-rotation.py" --help'+raw[match.end():])
for role in roles:
    for mutation,change in (
            ('wrong-wrapper',lambda raw:changed_once(raw,b'  local selected="$1"; shift',b'  local selected="$1"; shift; true')),
            ('direct-help-substitutes-capture',direct_help)):
        projected_member_case('shell-'+mutation+'-'+role,(role,),'scripts/claim-run.sh',change,
                              'caller does not invoke claim-run-rotation.py: scripts/claim-run.sh')
    projected_member_case('companion-byte-drift-'+role,(role,),'scripts/claim-run-rotation.py',
                          lambda raw:raw+b'\n# constructed companion drift\n',
                          'caller does not invoke claim-run-rotation.py: scripts/claim-run.sh')

policy_guard=b'if len(_source) != _ROUTE_REQUEST_POLICY_BYTES or _hashlib.sha256(_source).hexdigest() != _ROUTE_REQUEST_POLICY_SHA256:'
policy_path=b"_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'route_request_policy.py')"
policy_module=b'    _module = _types.ModuleType(__name__ + ".route_request_policy")'
policy_invocation=b'_route_request_policy = _load_route_request_policy()'
def wrong_policy_identity(raw,name):
    before=re.search(rb'(?m)^'+name+rb' = .+$',raw).group()
    after=name+(b' = 0' if name.endswith(b'_BYTES') else b" = '"+b'0'*64+b"'")
    return changed_once(raw,before,after)
for role in roles:
    for mutation,change in (
            ('wrong-size',lambda raw:wrong_policy_identity(raw,b'_ROUTE_REQUEST_POLICY_BYTES')),
            ('wrong-digest',lambda raw:wrong_policy_identity(raw,b'_ROUTE_REQUEST_POLICY_SHA256')),
            ('uncaptured-buffer',lambda raw:changed_once(raw,b'exec(compile(_source, _path, "exec"),',b'exec(compile(b"", _path, "exec"),')),
            ('wrong-sibling',lambda raw:changed_once(raw,policy_path,policy_path.replace(b'route_request_policy.py',b'other_policy.py'))),
            ('guard-disabled',lambda raw:changed_once(raw,policy_guard,b'if False and ('+policy_guard[3:-1]+b'):')),
            ('guard-inverted',lambda raw:changed_once(raw,policy_guard,policy_guard.replace(b' != ',b' == '))),
            ('buffer-overwritten-after-capture',lambda raw:changed_once(raw,policy_module,b'    _source = b""\n'+policy_module)),
            ('sibling-overwritten-before-open',lambda raw:changed_once(raw,policy_path,policy_path+b"\n    _path = '/outside-package/route_request_policy.py'")),
            ('loader-never-invoked',lambda raw:changed_once(raw,policy_invocation,b'_route_request_policy = None')),
            ('loader-dead-invocation',lambda raw:changed_once(raw,policy_invocation,b'if False:\n    '+policy_invocation)),
            ('identity-reassigned-after-call',lambda raw:changed_once(raw,policy_invocation,policy_invocation+b'\n_ROUTE_REQUEST_POLICY_BYTES = 0'))):
        projected_member_case('policy-'+mutation+'-'+role,(role,),'scripts/route-ordinary.py',change,
                              'caller does not capture/load route_request_policy.py: scripts/route-ordinary.py')
    projected_member_case('policy-byte-drift-'+role,(role,),'scripts/route_request_policy.py',
                          lambda raw:raw+b'\n# constructed policy drift\n',
                          'caller does not capture/load route_request_policy.py: scripts/route-ordinary.py')
print('custody/projection controls: '+str(len(results)-len(failures))+'/'+str(len(results))+'; synthetic maintained-consumer scope only')
assert not failures,'intended discriminators absent: '+', '.join(failures)
