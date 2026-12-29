"""Check KIND FILE. 0 form ok, 1 malformed, 2 unreadable, 3 valid nonpositive report."""
import argparse, html, json, os, pathlib, re, stat, sys, unicodedata

BLANK = {'\u115f', '\u1160', '\u2800', '\u3164', '\uffa0'}  # signs without a picture that count as letters or symbols

def read(path):
    x = path.stat()
    if not stat.S_ISREG(x.st_mode) or x.st_size>2_000_000: raise ValueError('expected an ordinary file up to 2 MB')
    return path.read_bytes().decode('utf-8-sig')

class Faults(list):
    def __init__(s): super().__init__(); s.warnings = []
    __call__ = list.append
    def warn(s, text): s.warnings.append(text)

def clean(v):
    # Compatibility for check-release only. Never normalize document labels.
    v = unicodedata.normalize('NFKC', html.unescape(v))
    return ''.join(' ' if unicodedata.category(c) == 'Zs' else c for c in v if unicodedata.category(c) != 'Cf' and c not in BLANK)

def live(text, bad):
    out=[]; fence=comment=None
    for n,line in enumerate(text.replace('\r\n','\n').split('\n'),1):
        out.append('')
        if fence:
            if re.fullmatch(rf'[\s>]*{fence[0]}{{{len(fence)},}}\s*',line): fence=None
            continue
        if comment:
            if '-->' not in line: continue
            line=line.partition('-->')[2]; comment=None
        if line.lstrip().startswith('>'): continue
        if m:=re.match(r'(?:\s|(?:[-*+]|\d+[.)])\s)*(`{3,}+|~{3,}+)(?!.*`)',line): fence,start=m[1],n; continue
        if '<!--' in line:
            line=re.sub('<!--.*?-->',' ',line)
            if '<!--' in line: line=line.partition('<!--')[0]; comment=n
            line=line.rstrip()
        out[-1]=line
    if fence or comment: bad(f'line {comment or start}: code block or comment never closed')
    return out

def filled(v):
    v = re.sub(r'<[^<>]*>', '', html.unescape(v or '')).strip(" *_~'\"`")
    return v.lower() not in ('tbd','todo','fixme','xxx','placeholder','n/a') and not re.search(r'{{(?:[A-Z][^{}]*|\.\.\.)}}', v) and any(c.isalnum() and c not in BLANK for c in v)

def num(x):
    return int(x.replace(',', '')) if len(x)<30 and re.fullmatch('[0-9]+|[0-9]{1,3}(,[0-9]{3})+', x) else -1

class Doc:
    def __init__(s, text, bad):
        s.bad, s.path, s.root, s.state, s.read = bad, None, pathlib.Path('.'), None, []
        s.lines = live(text, bad)
        for n,x in enumerate(text.replace('\r\n','\n').split('\n'),1):
            if re.search('[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]', x): s.error(n,'control character')
    def error(s,n,msg): s.bad(f'line {n}: {msg}')
    def regions(s, starts, required='', opens='', first='', heading=True, follows=None):
        """Exact delimiters only. Open bodies have no rows. Keep original line numbers."""
        out, seen, key = {}, {}, first
        for n,x in enumerate(s.lines,1):
            if not x.strip(): continue
            inline=follows and key==follows[0] and x.startswith(follows[1])
            if x in starts or inline:
                key = follows[2] if inline else starts[x]
                if key in seen: s.error(n,'duplicate region '+key)
                seen[key]=n
                if key not in opens.split('|'): out.setdefault(key, [])
                else: key = ''
                if inline: out[key].append((n,x))
            elif heading and x.startswith('##'): s.error(n,'unknown heading')
            elif key: out.setdefault(key, []).append((n,x))
        for k in required.split('|') if required else ():
            if k not in seen: s.bad('missing '+k+' '+next(x for x in starts if starts[x]==k))
        s.starts=seen; s.read.extend(out)
        return out
    def fields(s, rows, required, optional='', na=()):
        keys = required.split('|') if required else []
        names = keys + (optional.split('|') if optional else [])
        f, at = {}, {}
        for n,x in rows:
            k,sep,v = x.partition(':'); v=v.strip()
            if not sep or k not in names: s.error(n,'malformed field, expected '+required); continue
            if k in f: s.error(n,f'duplicate {k}, first at line {at[k]}')
            if not (k in na and v.lower().rstrip('.')=='n/a' or k=='Reconciliation' and v=='TODO' or filled(v)): s.error(n,k+': not filled')
            if any(' '+name+':' in ' '+v.replace('\t',' ') for name in names): s.error(n,'embedded field in '+k)
            f[k],at[k]=v,n
        for k in keys:
            if k not in f: s.bad('missing '+k+':')
        return f,at
    def table(s,rows,head,index=0):
        cols=head.split('|'); seen=set()
        if len(rows)<2: s.bad('missing header or rule '+head)
        for i,(n,x) in enumerate(rows):
            c=[v.strip() for v in x[1:-1].split('|')]
            if not x.startswith('|') or not x.endswith('|') or len(c)!=len(cols): s.error(n,'table width'); continue
            if i==0:
                if c!=cols: s.error(n,'expected '+head)
            elif i==1:
                if not all(re.fullmatch(':?-+:?',v) for v in c): s.error(n,'table rule')
            else:
                if cols[0]=='#' and c[0]!=str(i-1) or c[index] in seen or c==cols: s.error(n,'duplicate or out of order row')
                if not all(map(filled,c)): s.error(n,'table cell not filled')
                seen.add(c[index]); yield n,c

def heads(names): return {'## '+k:k for k in names.split('|')}
def parts(n,x,sep=';'): return [(n,y.strip()) for y in x.split(sep)]
def unique(d,n,seen,key):
    if key in seen: d.error(n,'duplicate '+key[:50])
    seen.add(key)

SPEC='Scope|Non-scope|Constraints / invariants|Acceptance criteria|Rollback/removal path|Evidence plan|Generated artifact plan|Graphify sidecar status|ActiveGraph sidecar status|Release/provenance gate status'
def spec(d,bad):
    header='Classification|Owner/source'
    r=d.regions({k+':':k for k in SPEC.split('|')},SPEC,first='header',heading=False); rows=r.pop('header',[])
    start=next((i for i,(_,x) in enumerate(rows) if x.partition(':')[0] in header.split('|')),len(rows))
    f,a=d.fields(rows[start:],header)
    if 'Classification' in f and f['Classification'] not in ('mixed','brownfield','greenfield'): d.error(a['Classification'],'classification')
    if list(r)!=SPEC.split('|'): bad('spec section order')
    for k,v in r.items(): list(bullets(d,k,v))

def bullets(d,k,rows):
    seen=set()
    if not rows: d.bad('empty '+k)
    for n,x in rows:
        if k=='Maintenance notes' and seen and re.fullmatch(r'  [^\W\d_][^:\[\]]*',x) and filled(x): continue
        v=x[2:]
        if k=='Acceptance criteria' and v.startswith(('[ ] ','[x] ')): v=v[4:]
        if not x.startswith('- ') or not filled(v) or re.search(r'[\[\]]',v) and k not in ('Mandatory commands','Implementation steps'):
            d.error(n,k+' item not filled or invalid'); continue
        unique(d,n,seen,v); yield n,v

def local(d,v):
    p=pathlib.Path(v.strip('`'))
    if str(p).startswith(('\\\\','//')): return
    for base in (d.path.parent if d.path else d.root,d.root):
        f=base/p
        if not f.is_symlink() and f.is_file() and any(f.resolve().is_relative_to(root.resolve()) for root in (d.root, d.path.parent if d.path else d.root)): return f

CENSUS='population_definition|population_size|examined_count|enumeration_source'
def claim(d,n,row,report=False):
    f,_=d.fields(parts(n,row.replace(' | ',';') if report else row),'claim|coverage','evidence|capture|range|omission|'+CENSUS)
    cov=f.get('coverage')
    if cov not in ('full','partial'): d.error(n,'invalid coverage')
    if cov=='partial' and not {'range','omission','capture'}<=f.keys() or cov=='full' and ('range' in f or 'omission' in f): d.error(n,'range: and omission: for partial capture only')
    if report and 'capture' in f and not local(d,f['capture']): d.error(n,'capture: no file that is there')
    if 'capture' not in f and 'evidence' not in f: d.error(n,'claim needs evidence or capture')
    if any(k in f for k in CENSUS.split('|')):
        if not all(k in f for k in CENSUS.split('|')+['capture']): d.error(n,'incomplete census')
        size,seen=num(f.get('population_size','')),num(f.get('examined_count',''))
        if min(size,seen)<0: d.error(n,'census integers')
        elif not size: d.error(n,'population_size >= 1')
        elif seen>size: d.error(n,'examined_count > population')
        src=f.get('enumeration_source','')
        args=src.split()
        if '|' in args or any(t.split('=')[0] in ('--max-count','--max-results','-m','-quit') for t in args): d.error(n,'truncate or native result limit')
        if args[:1]==['gh'] and args[2:3]==['list'] and num(src.replace('--limit=','--limit ').partition('--limit ')[2].partition(' ')[0])<=size: d.error(n,'--limit must be strictly greater')
        if src.startswith('explicit-list('):
            items=[x.strip() for x in src[14:-1].split(',')]
            if not src.endswith(')') or len(items)!=size or len(set(items))!=size or not all(map(filled,items)): d.error(n,'explicit-list member count, duplicate or empty member')
    return f.get('claim','')

MARKERS=('IMPLEMENTAUDIT_PHASE_START','IMPLEMENTAUDIT_PHASE_VERIFY','AGENTS_UPDATE_DECISION','CONTINUITY_DECISION','IMPLEMENTAUDIT_PHASE_DONE')
HEADER='Task|Type|Run root|Baseline ref|Owner/source|Depends on phases'
MORE='Phase|Audit object|Auditing operation|Terminal object state to prove|Thinking ref|Mandatory commands|Scarce resource budget|Acceptance criteria|Evidence required|unit_independence|change_class|Quality route|Audit categories|Finding row contract|Repo-content-as-data|Read-only audit-object closure|Intent docs|Quick/bounded audit|Deep pressure|Deep coverage disclosure|Security pressure|Branch/diff scope|Plan lifecycle|Execute isolation|Reconciliation status|Issue publication'
REHEARSE='Rehearsal receipt|Rehearsal launch|Rehearsal producer stub|Rehearsal command hash|Rehearsal terminal artifact|Rehearsal environment keys'
SIDE='Graphify trigger and terrain use|Graphify freshness evidence|Graphify broadening/failure class|Graphify live-file confirmation|ActiveGraph checkpoint/mirror used|ActiveGraph evidence boundary|Sidecar outputs in tracked source|Sidecar outputs in the package'
LISTS='Current state excerpts|Work|Implementation steps|STOP conditions|Acceptance criteria|Mandatory commands|Evidence required|Maintenance notes'
OPEN='Why|Rollback / defer path|Cleanliness override, if any|Notes'
PHASE=heads(OPEN+'|'+LISTS+'|Scope boundaries|Graphify / ActiveGraph / Markdown fallback status')
PHASE.update(zip(MARKERS,['header','verify','agents','continuity','done']))
for name,endings in {
    'Implementation steps':[' (ordered)'],'STOP conditions':[' (plan-specific)'],'Evidence required':[' in transcript'],
    'Acceptance criteria':[' (all must pass)',' (all must pass — verify each in transcript)',' (all must pass - verify each in transcript)'],
    'Mandatory commands':[' (run each; surface last ~10 lines + exit code in transcript)',' (run each; include expected success shape, surface last ~10 lines + exit code in transcript)',' (run each; capture whole output to the run root, then surface an excerpt + producer exit code)']}.items():
    for ending in endings: PHASE['## '+name+ending]=name

def phase(d,bad):
    r=d.regions(PHASE,'header|'+LISTS+'|Scope boundaries|Rollback / defer path|verify|agents|continuity|done',OPEN)
    f,a=d.fields(r.get('header',[]),HEADER,MORE+'|'+REHEARSE)
    budget=f.get('Scarce resource budget','none')
    for k in REHEARSE.split('|'):
        if (budget=='none')!=(f.get(k,'none')=='none'): d.error(a.get(k,a.get('Scarce resource budget',1)),'budget conflicts with '+k)
    if budget!='none':
        if not re.fullmatch('[1-9][0-9]* .+',budget): d.error(a['Scarce resource budget'],'budget')
        if not re.fullmatch('[a-fA-F0-9]{64}',f.get('Rehearsal command hash','')): d.error(a.get('Rehearsal command hash',1),'no digest')
        if not re.fullmatch('[A-Z_][A-Z_0-9]*(, *[A-Z_][A-Z_0-9]*)*',f.get('Rehearsal environment keys','')): d.error(a.get('Rehearsal environment keys',1),'keys only, never a value')
    d.fields(r.get('Scope boundaries',[]),'In scope|Out of scope','Impact set')
    short='Phase' not in f and 'Acceptance criteria' not in f and 'Graphify / ActiveGraph / Markdown fallback status' not in r
    if short and not any(x.startswith('- ') for _,x in r.get('Work',[])) and 'Work' in d.read: d.read.remove('Work')
    if not any(x.startswith(('- ', 'Decision:', 'Status:')) for k in ('verify','agents','continuity','done') for _,x in r.get(k,[])) and 'Acceptance criteria' not in f:
        d.read[:]=[k for k in d.read if k not in ('verify','agents','continuity','done')]
    items={k:list(bullets(d,k,r[k])) for k in LISTS.split('|') if k in d.read}
    units=[(n,x) for n,x in items.get('Work',[]) if x.startswith('Unit ')]
    for i,(n,x) in enumerate(units,1):
        if not x.startswith(f'Unit {i}: ') or not filled(x.partition(':')[2]): d.error(n,'unit number or value')
    if 'unit_independence' in f or 'change_class' in f:
        ind=f.get('unit_independence','')
        if not {'unit_independence','change_class'}<=f.keys(): bad('declare both together')
        if ind!='independent' and not ((m:=re.fullmatch(r'ordered\(([^()]+)\)',ind)) and filled(m[1])): d.error(a.get('unit_independence',1),'unit_independence must be independent or ordered(reason)')
        if f.get('change_class') not in 'reversible-local reversible-local-multi reversible-deployed irreversible-local irreversible-external unknown'.split(): d.error(a.get('change_class',1),'invalid change_class')
    elif len(units)>=3: bad('3+ declared units need a class')
    for i,(n,x) in enumerate(items.get('Implementation steps',[]),1):
        m=re.fullmatch(rf'Step {i}: ([^;\[\]]+) [—-] (.*)',x)
        if not m or not filled(m[1]): d.error(n,'step number or title'); continue
        keys='target|change|verify|expected'; step,_=d.fields(parts(n,m[2]),keys)
        if list(step)!=keys.split('|'): d.error(n,'exact target, change, verify: and expected: in order')
    captures=commands(d,items.get('Mandatory commands',[]))
    seen=set(); side=r.get('Graphify / ActiveGraph / Markdown fallback status')
    for n,x in items.get('Evidence required',[]):
        if x.startswith('Markdown fallback: '):
            if side is not None: d.error(n,'duplicate Markdown fallback')
            side=[(n,x)]
        elif ':' in x.split(';')[0] and re.fullmatch('[A-Za-z_]+ *',x.partition(':')[0]) or ';' in x: unique(d,n,seen,claim(d,n,x))
    keys='Markdown fallback' if 'Graphify / ActiveGraph / Markdown fallback status' not in r else 'Graphify|ActiveGraph|Markdown fallback'
    sf,sa=d.fields(side or [],keys,SIDE)
    for k,v in sf.items():
        if k.startswith('Sidecar outputs') and v!='no' or k=='Markdown fallback' and not re.fullmatch(r'(yes|no)( \(.+\))?',v): d.error(sa[k],k)
    total=len(items.get('Acceptance criteria',[]))
    if 'Acceptance criteria' in f and num(f['Acceptance criteria'])!=total: d.error(a['Acceptance criteria'],'criteria count')
    if 'Phase' in f and not ((m:=re.fullmatch(r'([0-9]+) of ([0-9]+) [—-] (.+)',f['Phase'])) and 0<num(m[1])<=num(m[2]) and filled(m[3])): d.error(a['Phase'],'phase number')
    if list(d.starts)[:1]!=['header'] or list(d.starts)[-4:]!=['verify','agents','continuity','done']: bad('phase marker order')
    if 'verify' in d.read: transcript(d,r,total,f.get('Phase','').partition(' ')[0],captures)

def commands(d,rows):
    seen=set(); modes=set(); acceptance=set(); captures={}
    controls='paraphrase_control|inversion_control|forbidden_instruction_phrases'
    for n,x in rows:
        p=re.split(' [—-] ',x,maxsplit=1)
        if len(p)!=2 or not filled(p[0]): d.error(n,'command and fields'); continue
        cmd,tail=p; unique(d,n,seen,cmd)
        f,_=d.fields(parts(n,tail),'expected','property|scope|coverage|capture|acceptance|'+controls)
        prop=f.get('property'); modes.add((bool(prop),'coverage' in f))
        if not f.get('expected'): d.error(n,'expected success')
        if prop and prop not in ('behavioral','structural','provenance'): d.error(n,'invalid evidence property')
        if bool(prop)!=bool(f.get('scope')): d.error(n,'property and scope:')
        if prop=='behavioral': acceptance.add('acceptance' in f)
        if 'acceptance' in f and (prop!='behavioral' or f['acceptance'] not in ('free-text','non-textual')): d.error(n,'bad `acceptance:`')
        if any((f.get('acceptance')=='free-text')!=(k in f) for k in controls.split('|')): d.error(n,'free-text controls')
        if 'coverage' in f or 'capture' in f:
            if f.get('coverage')!='full': d.error(n,'invalid coverage, partial is diagnostic only')
            if not f.get('capture'): d.error(n,'capture: required')
            elif f['capture'] in captures: d.error(n,'duplicate capture')
            else: captures[f['capture']]=n; captured(cmd,f,lambda msg:d.error(n,msg))
    if len(modes)>1: d.bad('mixes tagged and untagged commands')
    if len(acceptance)>1: d.bad('missing `acceptance:`')
    if (False,False) in modes: d.bad.warn('legacy commands')
    return captures

def captured(cmd,f,bad):
    dest=re.escape(f['capture'].strip("'\"")); path=rf'''['"]?{dest}['"]?'''
    if re.search(r'(?<!\S)\*>',cmd): return bad('PowerShell redirection')
    if re.match(r'(head|tail) ',cmd): return bad('window instead of whole capture')
    if re.search(r'\| *(head|tail|Select-Object) .+ >',cmd): return bad('write before the truncating stage')
    if re.search(r' (?:1?>|&>) *'+path+r'(?: 2>&1)?(?:[;&]| [&|])',cmd): return bad('one verification producer')
    if re.fullmatch(r'[^;|&>]+ (?:1?> *'+path+r' 2>&1|&> *'+path+')',cmd): return
    if re.search(r' 1?> *'+path+'$',cmd): return bad('capture both stdout and stderr')
    if m:=re.fullmatch(r'(set -o pipefail; *)?[^;|&>]+ 2>&1 *\| *tee +'+path+'(.*)',cmd):
        if m[1] and re.fullmatch(r'(?: *\| *[^;|&]+)?',m[2]) or re.fullmatch(r'; *(?:exit \$\{PIPESTATUS\[0\]\}|(\w+)=\$\{PIPESTATUS\[0\]\}; *exit \$\1)',m[2]): return
        return bad('producer exit authority')
    bad('missing whole capture')

def transcript(d,r,total,phase_id,captures):
    results=set(); exits=set(); counts=[]; mode=0; failed=[]; modern=False
    for n,x in r.get('verify',[]):
        if re.fullmatch('Phase [0-9]+ acceptance criteria:',x) and not mode:
            if phase_id and x.split()[1]!=phase_id: d.error(n,'phase number')
            mode=1
        elif mode==1 and x=='Mandatory commands:': mode=2
        elif mode==2 and re.fullmatch(r'Cleanliness \(.+\):',x): mode=3
        elif mode==1 and (m:=re.fullmatch(r'- \[(pass|fail)\] ([^:\[\]]+): ([^\[\]]+)',x)) and filled(m[2]) and filled(m[3]):
            unique(d,n,results,m[2]); failed.extend([n] if m[1]=='fail' else [])
        elif mode==2 and (m:=re.fullmatch(r'- (.+?) (producer )?exit ([0-9]+)(.*)',x)) and filled(m[1]):
            unique(d,n,exits,m[1]); failed.extend([n] if num(m[3])!=0 else [])
            if m[2] and m[4].startswith('; '):
                modern=True; v,_=d.fields(parts(n,m[4][2:]),'coverage|capture|excerpt')
                if v.get('coverage')!='full' or captures.pop(v.get('capture'),None) is None: d.error(n,'command result coverage or capture')
            elif not m[4].startswith(': ') or not filled(m[4][2:]): d.error(n,'exit evidence')
        elif mode==3: counts.append((n,x))
        else: d.error(n,'verify row')
    if len(results)!=total or not exits or modern and captures: d.bad('verify count or command results')
    clean='- Debug prints added|- Session debug-markers added (todo/fixme/xxx)|- Dead imports added'
    f,a=d.fields(counts,clean+'|Sidecar|Remaining risk|Trust-prior count|Re-verified count','Audit category coverage|Reconciliation|Authorization boundary')
    if f.get('Reconciliation','not applicable') not in ('DONE','BLOCKED','IN PROGRESS','TODO','STALE','DRIFTED','FIXED INDEPENDENTLY','not applicable'): d.error(a['Reconciliation'],'reconciliation')
    for k in clean.split('|')+['Trust-prior count','Re-verified count']:
        if k in f and num(f[k])<0: d.error(a[k],'count')
    if sum(num(f.get(k,'')) for k in ('Trust-prior count','Re-verified count'))!=total: d.bad('verification counts')
    for key,extra,choices in [('agents','Scope|Evidence location|Conflict or owner-decision note',('updated','not warranted','OWNER DECISION')),('continuity','Evidence boundary',('none','AGENTS.md','memory note','OWNER DECISION'))]:
        if key in r:
            v,at=d.fields(r[key],'Decision|Reason|'+extra,na=extra.split('|'))
            if 'Decision' in v and v['Decision'] not in choices: d.error(at['Decision'],'Decision')
    v,at=d.fields(r.get('done',[]),'Status|Evidence|Follow-up')
    if v.get('Status') not in ('done','changed','blocked','deferred','unverified'): d.error(at.get('Status',1),'invalid Status')
    if f.get('Reconciliation') in ('BLOCKED','IN PROGRESS','TODO','STALE','DRIFTED'): failed.append(a['Reconciliation'])
    if v.get('Status')=='done':
        for n in failed: d.error(n,'conflict with done')

IMPACT='IMPLEMENTAUDIT_RESPEC_IMPACT_SET'
CARRIER='| # | Carrier | Kind | Status | Evidence |'
INV='| # | Invariant | Enforced by | Present in replacement? | Evidence |'
def impact(d,bad):
    r=d.regions({IMPACT:'header',CARRIER:'carriers','## Invariants carried forward':'instructions',INV:'invariants'},'header|carriers|instructions|invariants','instructions',first='before')
    if 'before' in r: d.error(r['before'][0][0],'expected impact marker')
    if list(d.starts)!=['header','carriers','instructions','invariants']: bad('missing marker or incorrect impact order')
    f,a=d.fields(r.get('header',[]),'Change|Declared by|Population size|Enumeration method|Literal carriers|Literal count|Stem/dirname additional carriers|Stem/dirname additional count|Replacement|Replacement path')
    if len(f)!=10: return
    if f['Enumeration method']!='literal + stem/dirname': d.error(a['Enumeration method'],'enumeration')
    names=[]
    for k in ('Literal','Stem/dirname additional'):
        value=f[k+' carriers']; items=[] if value=='none' else [x.strip() for x in value.split(',')]
        if len(items)!=num(f[k+' count']) or not all(map(filled,items)): d.error(a[k+' count'],'carrier count')
        if set(items)&set(names) or len(set(items))!=len(items): d.error(a[k+' carriers'],'carrier named twice')
        names+=items
    if not names or len(names)!=num(f['Population size']): d.error(a['Population size'],'counts do not reconcile')
    def table(key,head):
        return list(d.table([(d.starts.get(key,1),head)]+r.get(key,[]),head[2:-2].replace(' | ','|'),1))
    rows=table('carriers',CARRIER)
    if len(rows)!=len(names): bad('carrier row count')
    if set(names)!={c[1] for n,c in rows}: bad('carrier union')
    for n,(_,name,kind,status,proof) in rows:
        m=re.fullmatch(r'applied|owner-assigned|out-of-scope\(([^)]+)\)|deferred\((?:deferred|transferred|owner-assigned|risk-accepted|validated-resolved): ([^)]+)\)',status)
        if kind not in 'code doc memory issue milestone manifest'.split() or not m or not all(filled(x) for x in m.groups() if x): d.error(n,f'carrier {name}: invalid kind or status')
        if proof.strip('*_` ')=='none': d.error(n,'requires Evidence')
    inv=table('invariants',INV); path=f['Replacement path']
    if f['Replacement']=='no' and path=='none' and not inv: return
    if inv and f['Replacement']=='no': d.error(inv[0][0],'unexpected invariant')
    if f['Replacement']!='yes' or path=='none' or not inv: return d.error(a['Replacement'],'replacement requires path and at least one invariant')
    p=d.path.parent/path
    if path.startswith(('\\\\','//')) or not p.is_file(): return d.error(a['Replacement path'],'not inspectable')
    text='\n'.join(live(read(p),bad))
    for n,(_,name,by,yes,proof) in inv:
        if yes!='yes' or not proof.startswith('contains:') or not filled(proof[9:]) or proof[9:] not in text: d.error(n,'absent invariant')

TABLES={'Findings Ledger':'#|Finding|Priority|Owner/source|Action|Status|Evidence|Follow-up','Smoke A / Smoke B':'Check|Smoke A result|Smoke B result|Evidence type|Delta|Remaining risk','Claim Rows (proof-level discipline)':'Claim|Scope|Proof level|Evidence basis|Freshness|Upgrade condition','Public Capability Projection (when activated)':'Topic|Audience/job|Authority and placements|Abstraction/route|Current-state transition|Evidence'}
NOTES='Goal|Input Basis|Changed Files|Andon / Hansei|Commands Run|Evidence Boundary|Remaining Caveats|Authorization Boundary|Suggested Commit Message When No Commit Authorized|Notes'
ENDS=('AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE','AUDIT_HANDOFF','ANDON_HANDOFF')
QUAL='AUDIT_START_ANCHOR|AUDIT_VERIFY_ANCHOR|equivalent_config_attempts|stochasticity_budget|terminal_qualification'
def report(d,bad):
    r=d.regions(heads('Verdict|Open|Evidence|Terminal Marker Order|Qualification|'+NOTES+'|'+'|'.join(TABLES)),'Verdict',NOTES,follows=('Public Capability Projection (when activated)','AUDIT_START_ANCHOR:','Qualification'))
    verdict=r.get('Verdict',[]); placed={n for k in ('Verdict','Terminal Marker Order') for n,_ in r.get(k,[])}
    for n,x in enumerate(d.lines,1):  # the same exact line elsewhere would be a second answer that nobody reads
        if n not in placed and (x.startswith('Verdict-stamp:') or x.strip() in ENDS): d.error(n,'stamp or end marker outside its region')
    if not verdict: bad('missing Verdict-stamp')
    for i,(n,x) in enumerate(verdict):
        m=re.fullmatch(r'Verdict-stamp: (-1|0|1) \| (.+)',x)
        if i or not m or not filled(m[2]) or '|' in m[2] or 'Verdict-stamp:' in m[2] or set(m[2].split()).intersection(MARKERS+ENDS): d.error(n,'one Verdict-stamp with a plain reason')
        else: d.verdict=int(m[1])
    for k,h in TABLES.items():
        if k in r:
            for n,c in d.table(r[k],h):
                if k.startswith('Claim') and not re.fullmatch('PL[1-7]',c[2]): d.error(n,'proof level')
    if 'Qualification' in r:
        f,a=d.fields(r['Qualification'],QUAL)
        for k,v in f.items():
            if k.endswith('_ANCHOR') and not re.fullmatch('[0-9a-f]{40}',v): d.error(a[k],k)
        t,_,p=f.get('equivalent_config_attempts','').partition('/'); b=f.get('stochasticity_budget','none')
        if not 0<=num(p)<=num(t) or not num(t): d.error(a.get('equivalent_config_attempts',1),'attempt count')
        if b!='none' and num(b)<0: d.error(a['stochasticity_budget'],'budget')
        if f.get('terminal_qualification') not in ('PROVISIONAL','QUALIFIED') or f['terminal_qualification']=='QUALIFIED' and (not num(p) or num(t)>1 and b=='none'): d.error(a.get('terminal_qualification',1),'qualification')
    for k in ('Open','Evidence'):
        seen=set()
        for n,x in r.get(k,[]):
            if k=='Open':
                f,_=d.fields(parts(n,x.removeprefix('- '),'|'),'blocker|blocked_scope|unblocked_work','justification|terminal|negative-capability|probe_methods|probe_evidence|falsification_attempted|next_probe_or_abandon')
                if 'blocker' in f: unique(d,n,seen,f['blocker']); absent(f,lambda msg:d.error(n,msg))
            elif x.startswith('| ') and x.endswith(' |'): unique(d,n,seen,claim(d,n,x[2:-2],True))
            else: d.error(n,'expected evidence row')
    if 'Terminal Marker Order' in r:
        rows=r['Terminal Marker Order']; markers=[x for n,x in rows]
        if markers not in (['AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE'],['ANDON_HANDOFF'],['AUDIT_HANDOFF']) or markers[:1]==['AUDIT_COMPLETE'] and getattr(d,'verdict',0)!=1:
            for n,x in rows: d.error(n,'terminal order')
            if not rows: bad('empty terminal markers')

def absent(f,bad):
    name = f['blocker']; need = lambda k, why: filled(f.get(k)) and f[k].casefold() != 'none' or bad(f'blocker {name}: {why} needs {k}:')
    need('blocked_scope', 'it'); need('unblocked_work', 'it') if f.get('unblocked_work', '').casefold() != 'none' else need('justification', 'unblocked_work: none')
    if f.get('terminal') == 'blocked-non-verdict': need('next_probe_or_abandon', 'blocked-non-verdict')
    if (says := f.get('negative-capability', 'false')) not in ('true', 'false'): bad(f'blocker {name}: negative-capability: is true or false')
    if says != 'true': return
    need('falsification_attempted', 'negative-capability'); ways = [x.strip().casefold() for x in f.get('probe_methods', '').split(',')]
    proof = [re.fullmatch(r'([^:;=]+)::([a-z0-9][a-z0-9-]*)=>(.+)', x.strip(), re.I) for x in f.get('probe_evidence', '').split(';')]
    if len(ways) < 2 or not all(map(filled, ways)) or not all(proof) or [m[1].strip().casefold() for m in proof] != ways or not all(filled(m[3]) and m[3].strip().casefold() != 'none' for m in proof): return bad(f'blocker {name}: negative-capability needs two or more probe_methods: and for each one `method::kind=>evidence` in probe_evidence:')
    for i, what in ((1, 'methods'), (2, 'kinds of method'), (3, 'evidence')):
        if len({m[i].strip().casefold() for m in proof}) < len(proof): bad(f'blocker {name}: the {what} are the same, that is one look and not two')

CLASSES='failed-criterion regression hung-command substituted-command owner-unclear generated-artifact-mismatch stale-sidecar policy-conflict impossible-criterion evidence-mismatch transport-infrastructure misplacement false-closure'
ROUTES='no lift|current run only|project docs|project AGENTS.md/CLAUDE.md|checker or deterministic test|template|reusable skill or command|implementaudit product issue|owner-authorized cross-project continuity|checker|deterministic test'
def routing(d,bad):
    r=d.regions({'## Andon log':'Andon','AUDIT_COMPLETE':'end','## Notes':'Notes'},opens='end|Notes',first='notes',heading=False)
    d.read[:]=[k for k in d.read if k!='notes']
    rows=r.get('notes',[]); found={}; record=[]
    for n,x in rows:
        k,_,v=x.partition(':')
        if k in ('Lesson-lift','Qualifying trigger','No-lift') and ':' in x:
            if k in found: d.error(n,'exactly ONE '+k)
            found[k]=n; d.read.append(k)
            if k=='Lesson-lift': record.append((n,v))
            elif not filled(v) or re.search(r'; *(?:decision|destination|reason|Lesson-lift):',v): d.error(n,k+' requires a single value')
        elif record: record.append((n,x))
        elif found: d.error(n,'unexpected routing row')
    if 'No-lift' in found and len(found)>1: d.error(found['No-lift'],'conflicting routes')
    if 'Qualifying trigger' in found and not record: d.error(found['Qualifying trigger'],'trigger without a Lesson-lift')
    if record:
        fields=[]
        for n,x in record:
            pieces=x.split(';')
            for i,y in enumerate(pieces):
                if i==0 and fields and not tail and re.fullmatch(r'[\w][^:=\[\]]*',y) and fields[-1][1].partition(':')[0] in ('reason','destination','lesson observed'): fields[-1]=(fields[-1][0],fields[-1][1]+' '+y.strip())
                elif y.strip() or i<len(pieces)-1: fields.append((n,re.sub(r'^(reason|lesson observed) =',r'\1:',y.strip())))
            tail=x.endswith(';')
        v,a=d.fields(fields,'decision|reason|destination','lesson observed|target|authority|encoding written|mechanically active|installed current|enforcement state|red exercise|recurrence class|cited as countermeasure|later prevention evidence',('authority','installed current','recurrence class'))
        dest=v.get('destination'); choice=v.get('decision')
        if dest not in ROUTES.split('|'): d.error(a.get('destination',n),'destination')
        if choice!=('no-lift' if dest=='no lift' else 'lift'): d.error(a.get('decision',n),'decision')
        for k in ('encoding written','mechanically active','installed current','cited as countermeasure'):
            if k in v and v[k] not in ('yes','no','n/a'): d.error(a[k],k)
        if choice=='no-lift' and (v.get('mechanically active')=='yes' or v.get('enforcement state')=='ACTIVE'): d.error(a['decision'],'no-lift conflicts with active')
        if dest in ('checker','checker or deterministic test','deterministic test'):
            active=v.get('enforcement state')=='ACTIVE'
            if active and v.get('encoding written')=='no' or v.get('enforcement state') not in ('ACTIVE','ADOPTED_UNENFORCED') or v.get('mechanically active')!=('yes' if active else 'no') or not active and v.get('cited as countermeasure')=='yes': d.error(a.get('mechanically active',n),'enforcement state')
            if active:
                p=local(d,v.get('target',''))
                if not p or not p.resolve().is_relative_to(d.root.resolve()) or not p.stat().st_size: d.error(a.get('target',n),'target missing/empty')
                if not re.fullmatch('.+ exit[ =][1-9][0-9]*',v.get('red exercise','')): d.error(a.get('red exercise',n),'red exercise')
    def routing_log(d,regions): quirks(d,((n,c[1],*c[3:6]) for n,c in d.table(regions.get('Andon',[]),'#|Occ|Phase|Class|Abnormality|Countermeasure|Rerun evidence|Outcome')))
    if 'Andon' in r: routing_log(d,r)
    if d.state and d.state!=d.path:
        state=read(d.state); d.read.append('state Andon')
        if d.state.suffix=='.json': quirks(d,((i,x['id'],x['class'],x['detail'],x['outcome']) for i,x in enumerate(json.loads(state)['andon'],1)),True)
        else: routing_log(d,Doc(state,bad).regions({'## Andon log':'Andon'},'Andon',heading=False))

def quirks(d,entries,state=False):
    most=os.environ.get('IMPLEMENTAUDIT_QUIRK_THRESHOLD','2')
    if most not in ('0','2'): d.bad('invalid quirk threshold')
    seen={}
    for n,occ,cls,what,done in entries:
        if not state and cls not in CLASSES.split(): d.error(n,'Andon class')
        m=re.fullmatch(r'Blocker: environment-quirk \((.+)\)',what)
        if m and cls!='transport-infrastructure': d.error(n,'must use Class transport-infrastructure')
        facts=seen.setdefault(m[1],{}).setdefault(occ,{}) if m else {}
        for _,part in parts(n,done):
            k,sep,v=part.partition(':')
            if sep and k in ('Workaround','Not memoized'):
                if k in facts: d.error(n,'duplicate disposition')
                if not filled(v): d.error(n,k+' requires nonempty reason')
                facts[k]=n
        if len(facts)>1: d.error(n,'conflicting dispositions')
    for sign,occ in seen.items():
        if most=='0' or len(occ)<2: continue
        facts=list(occ.values())[1]
        if not facts: d.bad('second occurrence without Workaround or Not memoized')
        elif 'Workaround' in facts:
            sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent/'engine'))
            try: from store import root_of; f=root_of(d.root)/'.IMPLEMENTAUDIT/host-notes.md'
            finally: sys.path.pop(0)
            rows=([v.strip() for v in x.split('|')] for x in read(f).splitlines()) if f.is_file() else []
            count=sum(len(c)==4 and c[1]==sign and all(map(filled,c[:3])) and c[3].startswith('first-seen-run: ') and filled(c[3][15:]) for c in rows)
            if count!=1: d.error(facts['Workaround'],f'need one host-note, found {count}')

def main(argv=None):
    kinds=dict(phase=phase,spec=spec,lesson=routing,report=report,impact=impact)
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('kind',choices=kinds); p.add_argument('file',type=pathlib.Path); p.add_argument('--repo-root',type=pathlib.Path,default='.'); p.add_argument('--state-file',type=pathlib.Path)
    a=p.parse_args(argv); bad=Faults()
    try:
        d=Doc(read(a.file),bad); d.path=a.file; d.root=a.repo_root; d.state=a.state_file; kinds[a.kind](d,bad)
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as e: print('CANNOT CHECK',e,file=sys.stderr); return 2
    for x in bad.warnings: print(x,file=sys.stderr)
    for x in bad: print('REFUSED:',x,file=sys.stderr)
    if bad: return 1
    if a.kind=='report' and d.verdict!=1: print('NONPASS report',d.verdict); return 3
    print(a.kind,'ok:',', '.join(d.read) or 'no closed regions','(form only, nothing more)'); return 0

if __name__=='__main__': sys.exit(main())
