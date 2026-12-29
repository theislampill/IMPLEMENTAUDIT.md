import io,json,os,pathlib,sys,tempfile,time
_t=pathlib.Path(tempfile.mkdtemp())      # nothing here may look at the real logs or lists of this user
for _k in('CODEX_HOME','CLAUDE_CONFIG_DIR','LOCALAPPDATA','XDG_STATE_HOME'):os.environ[_k]=str(_t/_k)
sys.dont_write_bytecode=True;sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2] / 'skills' / 'implementaudit' / 'scripts'));import obeya as o
assert all(_t in x.parents for x in(o.HOME,o.CLAUDE,o.state_file()))
T=1798420000
def msg(s,t):return json.dumps(dict(timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t)),type='event_msg',payload=dict(type='item_completed',item=dict(type='AgentMessage',content=[dict(type='Text',text=s)]))))+'\n'
b=lambda s:'```ini\n'+s.replace(' ','\n')+'\n```\n\nSome words.\n\n'
p=pathlib.Path(tempfile.mkdtemp())/'x.jsonl';w=lambda s,m='a':open(p,m,encoding='utf8',newline='').write(s)
w(msg(b('CHILD_TASK=A STATUS=OPEN PURPOSE=x'),T)+'not json ```ini\n');th=o.Thread(p);assert th.read()==1
full=msg(b('CHILD_TASK=A STATUS=RETURNED RESULT=FINAL ACCEPTED=NO JOINED=NO')+b('CHILD_TASK=A STATUS=RETURNED ACCEPTED=YES JOINED=NO')+b('CHILD_TASK=A EVENT=JOIN STATUS=RETURNED ACCEPTED=YES JOINED=YES'),T+9)
w(full[:200]);assert th.read()==0                                   # half a line is not read
w(full[200:]);assert th.read()==3 and len(th.tasks)==1 and len(th.tasks[0].frames)==4
a=th.tasks[0];assert [x[1] for x in a.track(0)]==['done','wait','wait','wait'] and [x[1] for x in a.track(3)]==['done']*4
w(msg(b('CHILD_TASK=B STATUS=OPEN')+b('CHILD_TASK=B STATUS=RETURNED ACCEPTED=YES JOINED=YES'),T+10));th.read();assert [x[1] for x in th.tasks[1].track(1)]==['done','skipped','skipped','done']   # a jump is visible
w(msg(b('CHILD_TASK=A STATUS=OPEN'),T+11));th.read();assert len(th.tasks)==3 and len(a.frames)==4                  # same name again is a new card
w(msg(b('CHILD_TASK=E STATUS=OPEN PURPOSE=\x1b[2Jevil\x07'),T+12));th.read();L,_=o.screen(th,100,60,T+20);assert '\x1b[2J' not in ''.join(L) and '\x07' not in ''.join(L)
act=lambda k,t:json.dumps(dict(timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t)),type='event_msg',payload=dict(type='item_completed',item=dict(type='SubAgentActivity',kind=k,agent_path='/root/w1'))))+'\n'
w(act('started',T));th.read();assert th.workers['w1'][0]=='run';w(act('completed',T+1));th.read();assert th.workers['w1'][0]=='idle'
for W,H in((40,12),(80,24),(100,48),(200,60)):
    for tiny in(0,1):
        for sc in(0,3,99):
            L,_=o.screen(th,W,H,T+20,sc,tiny);assert len(L)==H and all(len(o.ANSI.sub('',x))<=W for x in L),(W,H,len(L))
for k in th.tasks:k.at=len(k.frames)-1
L,v=o.screen(th,100,60,T+999,every=False);assert 'B' not in [k.name for k in v] and any(k.name=='E' for k in v)
assert not o.screen(th,100,60,T+9999,every=False)[1] and len(o.screen(th,100,60,T+9999)[1])==len(th.tasks)   # long quiet: only under 'all'
J=o.Keys.join;assert J(['up','up'])==['up','up'] and J(list('\x1b[A\x1b[B\x1b[5~'))==['up','down','pgup'] and J(list('codex://x'))==[('text','codex://x')] and J(['q'])==[('text','q')]
a.at=3;assert a.label()=='step 4 of 4, out of 4' and not a.hold
a.move(-1);assert a.label()=='step 3 of 4, out of 4' and a.hold;a.move(-9);assert a.label()=='step 1 of 4, out of 4';a.move(9);assert a.at==3 and not a.hold
n=o.Thread(p);n.row(json.loads(msg(b('CHILD_TASK=N STATUS=OPEN'),T)));k=n.tasks[0];assert k.label()=='step 1 of 1, out of 4'
n.row(json.loads(msg(b('CHILD_TASK=N STATUS=RETURNED ACCEPTED=NO'),T+1)));k.move(1);assert k.label()=='step 2 of 2, out of 4';k.move(-1);assert k.label()=='step 1 of 2, out of 4' and k.hold
for H in(14,30,60):
    for tiny in(0,1):
        z=th.tasks[0];z.full=True;L,_=o.screen(th,100,H,T+20,0,tiny,sel=z);assert z.isbig==(H>14) or H==14;assert len(L)==H
        z.full=False;L,_=o.screen(th,100,H,T+20,0,tiny,sel=z);assert len(L)==H and (z not in _ or not z.isbig);z.full=None
# orphans and nesting
p2=p.with_name('y.jsonl');p2.write_bytes(b'');y=o.Thread(p2);put=lambda s:y.row(json.loads(s));last=lambda:y.tasks[-1]
ts=lambda t:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t));call=lambda n,w,t:json.dumps(dict(timestamp=ts(t),payload=dict(type='function_call',namespace='collaboration',name=n,arguments=json.dumps(dict(target=w)))))
stop=lambda w,t:json.dumps(dict(timestamp=ts(t),payload=dict(type='item_completed',item=dict(type='SubAgentActivity',kind='completed',agent_path='/root/'+w))))
put(msg(b('PARENT_HOLON=Lead CHILD_TASK=P STATUS=OPEN'),T));P=last();put(call('followup_task','w1',T+1));y.alive=T+8990;assert y.crew(P)=='work' and y.is_open(P,T+9000) and not y.is_open(P,T+19000)      # running worker: never hidden
put(msg(b('PARENT_HOLON=P CHILD_TASK=C STATUS=OPEN'),T+2));c=last();put(call('spawn_agent','w2',T+3));assert c.parent is P and P.kids==[c]
put(stop('w1',T+100));assert y.crew(P)=='stopped' and not y.orphan(P,T+200) and y.orphan(P,T+800) and y.is_open(P,T+800)                     # child still open keeps the parent
put(call('followup_task','w1',T+300));assert y.crew(P)=='stopped' and y.orphan(P,T+800)                                                                             # a new job of the same worker does not revive it
assert y.crew(c)=='work';put(stop('w1',T+350));put(stop('w2',T+400));assert y.orphan(c,T+1100) and not y.is_open(P,T+1100) and not o.screen(y,100,40,T+1100,every=False)[1]
L,v=o.screen(y,100,40,T+1100);assert v==[P,c] and 'never closed' in ''.join(L)
put(msg(b('PARENT_HOLON=Lead CHILD_TASK=P STATUS=RETURNED ACCEPTED=YES JOINED=YES'),T+1200));assert 'already joined' in o.kids(P)
put(msg(b('PARENT_HOLON=C CHILD_TASK=P STATUS=RETURNED'),T+1201));assert P.parent is None and P.joined and 'names the parent C' in last().doubt and o.reached(P.frames[-1][1])>={'JOINED'}      # another parent: a separate unclear card, no circle, P keeps its end
put(msg(b('SKILL_SELECTED=implementaudit PURPOSE=x'),T+1300));assert y.skill[0]=='implementaudit' and len(y.tasks)==3
# active or not
p3=p.with_name('z.jsonl');ev=lambda n,t:json.dumps(dict(timestamp=ts(t),type='event_msg',payload=dict(type=n)),separators=(',',':'))+'\n'
p3.write_text(ev('task_started',T));z=o.Thread(p3);z.read();assert z.status(T+5)[1]=='on' and z.status(T+700)[1]=='odd'
p3.open('a').write(ev('token_count',T+650));z.read();assert z.status(T+700)[1]=='on'
p3.open('a').write(ev('task_complete',T+660));z.read();assert z.status(T+661)[1]=='off' and 'finished' in z.status(T+661)[0]
p3.open('a').write(ev('task_started',T+670)+ev('turn_aborted',T+680));z.read();assert 'stopped' in z.status(T+681)[0]
for W,H in((40,6),(80,24)):L=o.empty(W,H,'x');assert len(L)==H and all(len(o.ANSI.sub('',x))<=W for x in L)
# recent list
rp=p.with_name('recent.json');A,B2,C2=(x*8+'-0000-0000-0000-000000000000' for x in 'abc');q1,q2=o.Recent(rp),o.Recent(rp);n0=time.time();real=o.HOME;o.HOME=p.parent/'s';day=o.HOME/'2026/12/28';day.mkdir(parents=True)
(day/f'r-{A}.jsonl').write_text(ev('task_started',n0-5));(day/f'r-{B2}.jsonl').write_text(ev('task_started',n0-90000)+ev('task_complete',n0-87000));os.utime(day/f'r-{B2}.jsonl',(n0-87000,)*2)
mk=lambda i:(lambda t:(t.read(),t)[1])(o.Thread(o.find(i)))
q1.add(A,mk(A));q2.add(B2,mk(B2));assert q1.ids()==[A]                                        # silent for more than 24 hours: not added
rp.write_text(json.dumps([B2,A,C2,'junk',7]));q1.check();assert q1.ids()==[A] and [x[4] for x in q1.rows(n0)]==['hot']   # silent, missing and broken ones go
rp.write_text('broken');assert q1.ids()==[];q2.add(A,mk(A));assert q1.ids()==[A] and not list(rp.parent.glob('*.tmp'))
assert mk(B2).heat(n0)[0]=='cold, continue?' and mk(B2).heat(n0-86900)[0]=='still warm' and mk(A).heat(n0+900)[2]=='warm'
# a listed thread that nobody opened here is never read: only its name and file time
q3=o.Recent(rp);rp.write_text(json.dumps([A,B2]));rd=o.Thread.read_;ti=o.HOME.parent/'session_index.jsonl'
def no(*a):raise AssertionError('read a thread that was not opened')
ti.write_text('broken line\n'+''.join(json.dumps(x)+'\n' for x in(dict(id=A,thread_name='Mine'),dict(id=C2,thread_name='about '+A),dict(thread_name=A),dict(id=A,thread_name='Mine now'))))
o.Thread.read_=no
try:q3.check()
finally:o.Thread.read_=rd
assert q3.ids()==[A] and not q3.th and q3.rows(time.time())[0][:3]==(A,'Mine now','still hot') and o.title(B2)=='';ti.unlink()
o.HOME=real
for W,H in((40,8),(84,24),(110,50)):L=o.empty(W,H,'',9,[(A,'Name '*30,'cold, continue?','finished 13h 02m ago','cold')]*3,1);assert len(L)==H and all(len(o.ANSI.sub('',x))<=W for x in L)
# a worker's own log beats a missing 'completed'
real=o.HOME;o.HOME=p.parent/'w';day=o.HOME/'2026/12/28';day.mkdir(parents=True);wid='d'*8+'-0000-0000-0000-000000000000';wl=day/f'r-{wid}.jsonl'
p4=p.with_name('v.jsonl');p4.write_bytes(b'');v4=o.Thread(p4);pv=lambda s:v4.row(json.loads(s))
pv(msg(b('PARENT_HOLON=Lead CHILD_TASK=J1 STATUS=OPEN WORKER=/root/wa')+b('PARENT_HOLON=Lead CHILD_TASK=J2 STATUS=OPEN WORKER=/root/wb'),T))
for w_,i_ in(('wa',wid),('wb','e'*36)):pv(call('spawn_agent',w_,T+1));pv(json.dumps(dict(timestamp=ts(T+1),payload=dict(type='item_completed',item=dict(type='SubAgentActivity',kind='started',agent_path='/root/'+w_,agent_thread_id=i_)))))
j1,j2=v4.tasks;assert v4.members(j1)=={('wa',1)} and v4.members(j2)=={('wb',1)}                       # opened together, each keeps its own worker
wl.write_text(ev('task_started',T+2));v4.verify(T+10);assert v4.crew(j1)=='work'
os.utime(wl,(T+2,)*2);v4.verify(T+30);assert v4.crew(j1)=='work'                                          # its log is not opened, only its file time counts
rd=o.Thread.read_
def no(*a):raise AssertionError('a worker log was opened')
o.Thread.read_=no;_io=io.open
class Spy:
    def __call__(s,f,*a,**k):assert str(f)!=str(wl),'a worker log was opened';return _io(f,*a,**k)
o.open=Spy();v4.verify(T+4000);assert (v4.crew(j1),v4.crew(j2))==('unknown','unknown') and 'state unknown' in o.about(v4,j1,T+4000) and '2 unknown' in o.ANSI.sub('','\n'.join(o.screen(v4,100,40,T+4000)[0]))
os.utime(wl,(T+4000,)*2);v4.verify(T+4010);assert v4.crew(j1)=='work' and v4.crew(j2)=='unknown'
del o.open;o.Thread.read_=rd
pv(call('followup_task','wa',T+4050));v4.verify(T+4060);assert v4.workers['wa'][0]=='run'                 # an old ending does not end a new job
o.HOME=real
# blocked tasks leave the cards but stay named at the top
p5=p.with_name('b.jsonl');p5.write_bytes(b'');b5=o.Thread(p5);pb=lambda s:b5.row(json.loads(s))
pb(msg(b('PARENT_HOLON=Lead CHILD_TASK=H1 STATUS=OPEN')+b('PARENT_HOLON=H1 CHILD_TASK=H2 STATUS=OPEN'),T));pb(msg(b('CHILD_TASK=H2 STATUS=RETURNED RESULT=REFUSED ACCEPTED=NO JOINED=NO'),T+5));h1,h2=b5.tasks
for k in b5.tasks:k.at=len(k.frames)-1
assert h2.bad=='refused' and not b5.is_open(h2,T+100) and b5.is_open(h1,T+700) and 'ended refused' in o.kids(h1)
V=lambda n,t:[k.name for k in b5.view(n,t)];top_=lambda t,v=1:'\n'.join(o.ANSI.sub('',x) for x in o.screen(b5,100,40,t,view=v)[0])
assert (V(1,T+700),V(2,T+700),V(3,T+700))==(['H1'],['H2'],[]) and 'ANDON H2' in top_(T+700) and 'ended refused, audit-andon not fired' in top_(T+700,2) and 'ANDON H2,' not in top_(T+700,2) and V(2,T+90000)==[]
pb(msg(b('CHILD_TASK=H1 STATUS=RETURNED RESULT=FINAL ACCEPTED=YES JOINED=YES'),T+750));assert V(2,T+760)==['H1','H2'] and V(3,T+760)==[]          # joined too early is not 'finished'
pb(msg(b('CHILD_TASK=H2 STATUS=RETURNED RESULT=FINAL ACCEPTED=YES JOINED=YES'),T+800));assert V(2,T+810)==['H2'] and 'but REFUSED was returned' in b5.broken(h2)      # a refusal is not turned into a success by a join
pb(msg(b('PARENT_HOLON=H1 CHILD_TASK=H2 STATUS=OPEN'),T+820));pb(msg(b('CHILD_TASK=H2 EVENT=JOIN STATUS=RETURNED RESULT=FINAL ACCEPTED=YES JOINED=YES'),T+830));assert V(2,T+900)==[] and V(3,T+900)==['H1','H2','H2'] and 'Nothing needs andon' in top_(T+900,2) and 'ANDON H' not in top_(T+900)
for v_ in(0,1,2,3):
    for W,H in((40,12),(100,40)):L,_=o.screen(b5,W,H,T+700,view=v_);assert len(L)==H and all(len(o.ANSI.sub('',x))<=W for x in L)
# what happened after something broke
p6=p.with_name('f.jsonl');p6.write_bytes(b'');f6=o.Thread(p6);pf=lambda s:f6.row(json.loads(s));f6.turn=('task_started',T)
for n_ in('TRY1','LONE','HAND2'):pf(msg(b(f'PARENT_HOLON=Lead CHILD_TASK={n_} STATUS=OPEN')+b(f'CHILD_TASK={n_} STATUS=RETURNED RESULT=BLOCKED ACCEPTED=NO JOINED=NO'),T))
f6.alive=T+3000;fo=lambda i,t=T+3000:f6.follow(f6.tasks[i],t);assert [fo(i)[0] for i in(0,1,2)]==['alone']*3 and f6.verdict(T+3000)[0].startswith('MAYBE ASK LEAD')
pf(msg(b('PARENT_HOLON=Lead CHILD_TASK=TRY2 STATUS=OPEN')+b('PARENT_HOLON=Lead CHILD_TASK=VHAND3 STATUS=OPEN'),T+10));pf(msg('I looked at LONE again.',T+20))
assert f6.view(3,T+3000)==[] and [fo(i)[0] for i in(0,1,2)]==['seen','seen','alone'] and 'TRY2 may be the next try, but nothing links them' in fo(0)[1] and all(x in f6.verdict(T+3000)[0] for x in('MAYBE ASK','HAND2','LONE','TRY1'))        # VHAND3 is not a retry of HAND2
pf(msg('HAND2 is noted.',T+30));assert f6.verdict(T+3000)[0].startswith('MAYBE ASK');f6.alive=T+100;assert f6.verdict(T+100)[0].startswith('JUST BROKE');      # being mentioned is not being picked up
f6.alive=T;assert 'stuck' in f6.verdict(T+3000)[0];f6.turn=('task_complete',T);assert 'has stopped' in f6.verdict(T+3000)[0]
# closed by the parent: finished, not broken, and clearly not joined
p7=p.with_name('c.jsonl');p7.write_bytes(b'');c7=o.Thread(p7);pc=lambda s:c7.row(json.loads(s))
pc(msg(b('PARENT_HOLON=Lead CHILD_TASK=H8 STATUS=OPEN')+b('PARENT_HOLON=H8 CHILD_TASK=kid STATUS=OPEN')+b('CHILD_TASK=kid STATUS=RETURNED RESULT=REFUSED ACCEPTED=NO JOINED=NO'),T));pc(msg(b('CHILD_TASK=H8 STATUS=RETURNED RESULT=BLOCKED ACCEPTED=NO JOINED=NO'),T+5))
assert len(c7.view(2,T+9))==2;pc(msg(b('CHILD_TASK=H8 STATUS=RETURNED RESULT=BLOCKED DISPOSITION=SUPERSEDED ACCEPTED=NO JOINED=NO'),T+10))
for k in c7.tasks:k.at=len(k.frames)-1
assert [k.name for k in c7.view(2,T+20)]==['kid'] and [k.name for k in c7.view(3,T+20)]==['H8'] and c7.view(1,T+20)==[];x='\n'.join(o.ANSI.sub('',z) for z in o.screen(c7,100,40,T+20,view=3)[0]);assert 'replaced by a newer try' in x
pc(msg(b('PARENT_HOLON=Lead CHILD_TASK=H9 STATUS=OPEN'),T+30));assert [k.name for k in c7.view(2,T+40)]==['kid'] and 'followed by H9, but nobody named this one' in o.about(c7,c7.tasks[1],T+40)      # a new H8 does not account for its child
pc(msg(b('PARENT_HOLON=H8 CHILD_TASK=kid STATUS=OPEN'),T+50));assert c7.view(2,T+60)==[]
# audit-andon takes a broken task over
p8=p.with_name('d.jsonl');p8.write_bytes(b'');d8=o.Thread(p8);pd=lambda s:d8.row(json.loads(s));N=lambda n:[k.name for k in d8.view(n,T+90)]
for n_ in('JOB1','JOB10'):pd(msg(b(f'PARENT_HOLON=Lead CHILD_TASK={n_} STATUS=OPEN')+b(f'CHILD_TASK={n_} STATUS=RETURNED RESULT=BLOCKED ACCEPTED=NO JOINED=NO'),T))
assert N(2)==['JOB1','JOB10']
pd(msg(b('PARENT_HOLON=Lead CHILD_TASK=cord1 CHILD_SKILL_SELECTED=audit-andon ANDON_FOR=JOB1 STATUS=OPEN LOAD=UNVERIFIED'),T+20))
for k in d8.tasks:k.at=len(k.frames)-1
assert N(2)==['JOB10'] and N(3)==['JOB1'] and N(1)==['cord1'] and 'handed to audit-andon cord1' in o.about(d8,d8.tasks[0],T+30) and 'not fired' in o.about(d8,d8.tasks[1],T+30)
pd(msg(b('CHILD_TASK=cord1 STATUS=RETURNED RESULT=FINAL ACCEPTED=YES JOINED=YES'),T+35));d8.tasks[2].at=1;assert sorted(N(2))==['JOB1','JOB10'] and N(3)==['cord1'] and 'diagnosed by cord1, but no fix or next try is visible' in o.about(d8,d8.tasks[0],T+36)      # a diagnosis is not a fix
pd(msg(b('PARENT_HOLON=Lead CHILD_TASK=JOB1 STATUS=OPEN PURPOSE=next try'),T+37));assert N(2)==['JOB10'] and 'JOB1' in N(1) and 'JOB1' in N(3) and 'andon joined, next try JOB1' in o.about(d8,d8.tasks[0],T+38)
pd(msg(b('PARENT_HOLON=Lead CHILD_TASK=JOB2 STATUS=OPEN'),T+40));assert N(2)==['JOB10'] and 'JOB2' in N(1) and 'next try JOB1' in o.about(d8,d8.tasks[0],T+50)
# one name is not one task
def mk9(*B,at=T):
    f=p.with_name(f'i{time.time_ns()}.jsonl');f.write_bytes(b'');z=o.Thread(f)
    for n,s in enumerate(B):z.row(json.loads(msg(b(s),at+n)))
    for k in z.tasks:k.at=len(k.frames)-1
    z.path_=f;return z
st=lambda z,t=T+100:[(k.pname,k.name,z.state(k,t)) for k in z.tasks]
BASE=('PARENT_HOLON=Lead CHILD_TASK=A STATUS=OPEN','PARENT_HOLON=Lead CHILD_TASK=B STATUS=OPEN','PARENT_HOLON=A CHILD_TASK=leaf STATUS=OPEN','PARENT_HOLON=B CHILD_TASK=leaf STATUS=OPEN')
z=mk9(*BASE,'CHILD_TASK=leaf CONSUMING_PARENT=B STATUS=RETURNED RESULT=r ACCEPTED=YES JOINED=YES');assert st(z)[2:]==[('A','leaf','active'),('B','leaf','finished')] and [k.parent.name for k in z.tasks[2:]]==['A','B']
z=mk9(*BASE,'CHILD_TASK=leaf STATUS=RETURNED ACCEPTED=YES JOINED=YES');assert [x[2] for x in st(z)[2:]]==['active','active','andon'] and 'could belong to 2 tasks' in o.about(z,z.tasks[4],T+100)
z=mk9(*BASE[:3],'PARENT_HOLON=B CHILD_TASK=leaf STATUS=RETURNED ACCEPTED=YES JOINED=YES');assert z.tasks[2].parent is z.tasks[0] and st(z)[2][2]=='active' and st(z)[3][2]=='andon'      # no new parent, no false end
bad='STATUS=RETURNED RESULT=BLOCKED ACCEPTED=NO JOINED=NO';z=mk9(*BASE[:2],'PARENT_HOLON=A CHILD_TASK=T1 STATUS=OPEN',f'PARENT_HOLON=A CHILD_TASK=T1 {bad}','PARENT_HOLON=B CHILD_TASK=T2 STATUS=OPEN');assert st(z)[2][2]=='andon'      # T2 is another parent's task
z=mk9(*BASE[:2],'PARENT_HOLON=A CHILD_TASK=T1 STATUS=OPEN',f'PARENT_HOLON=A CHILD_TASK=T1 {bad}','PARENT_HOLON=A CHILD_TASK=T2 STATUS=OPEN');assert [x[2] for x in st(z)[2:]]==['andon','active']      # a higher number is no link
z=mk9(*BASE[:2],'PARENT_HOLON=A CHILD_TASK=T1 STATUS=OPEN',f'PARENT_HOLON=A CHILD_TASK=T1 {bad}','PARENT_HOLON=A CHILD_TASK=T1 STATUS=OPEN');assert [x[2] for x in st(z)[2:]]==['finished','active']
z=mk9(*BASE[:1],f'CHILD_TASK=A STATUS=RETURNED RESULT=r DISPOSITION=REJECTED ACCEPTED=NO JOINED=NO');assert st(z)[0][2]=='andon' and 'ended rejected' in o.about(z,z.tasks[0],T+9)      # a rejection leaves the need open
z=mk9(*BASE[:1],'CHILD_TASK=A STATUS=RETURNED RESULT=r DISPOSITION=PENDING ACCEPTED=NO JOINED=NO');assert st(z)[0][2]=='active'
z=mk9(*BASE[:1],'CHILD_TASK=A STATUS=BLOCKED_BY_OWNER ACCEPTED=NO JOINED=NO');assert st(z)[0][2]=='andon'
z=mk9(*BASE[:1],f'CHILD_TASK=A {bad}','PARENT_HOLON=A CHILD_TASK=c CHILD_SKILL_SELECTED=audit-andon STATUS=OPEN');assert [x[2] for x in st(z)]==['finished','active'];z.row(json.loads(msg(b('CHILD_TASK=c STATUS=RETURNED RESULT=r DISPOSITION=REJECTED ACCEPTED=NO JOINED=NO'),T+9)));assert [x[2] for x in st(z)]==['andon','andon']
z=mk9('PARENT_HOLON=Lead CHILD_TASK=state STATUS=OPEN',f'CHILD_TASK=state {bad}','PARENT_HOLON=Lead CHILD_TASK=c CHILD_SKILL_SELECTED=audit-andon STATUS=OPEN PURPOSE=check the state of the logs');assert st(z)[0][2]=='andon'      # a word in a sentence is no link
z.alive=T+90000;assert st(z,T+90100)[0][2]=='andon';z.alive=0;assert st(z,T+90100)[0][2]=='quiet'      # it does not leave by age while the thread lives
z=mk9('PARENT_HOLON=Lead CHILD_TASK=X1 STATUS=OPEN',f'CHILD_TASK=X1 {bad}','PARENT_HOLON=Lead CHILD_TASK=X'+'9'*5000+' STATUS=OPEN');assert st(z)[0][2]=='andon' and o.about(z,z.tasks[0],T+9)
z=mk9('PARENT_HOLON=P CHILD_TASK=leaf STATUS=OPEN','CHILD_TASK=leaf STATUS=RETURNED RESULT=r ACCEPTED=NO JOINED=NO','PARENT_HOLON=Lead CHILD_TASK=P STATUS=OPEN');assert z.tasks[0].parent is z.tasks[1]
z=mk9('PARENT_HOLON=check_rows CHILD_TASK=rec CHILD_TASK_KIND=GOVERNED_CHILD_SKILL CHILD_SKILL_SELECTED=audit-state STATUS=OPEN');assert z.root=='The agent'      # the parent is a task of the older thread
z=mk9(BASE[0],'CHILD_TASK=A EVENT=JOIN STATUS=RETURNED ACCEPTED=YES JOINED=YES');assert 'no block ever named the result' in o.about(z,z.tasks[0],T+9)
z=mk9(*BASE);assert '4 quiet, a shows them' in '\n'.join(o.ANSI.sub('',x) for x in o.screen(z,120,40,T+9000,view=1)[0])
z=mk9(*BASE[:1],'PARENT_HOLON=A CHILD_TASK=x STATUS=OPEN','CHILD_TASK=A STATUS=OPEN DISPOSITION=SUPERSEDED');assert [x[2] for x in st(z)]==['finished','active']      # an open child is not closed by its parent
z=mk9(*BASE[:1],'CHILD_TASK=A STATUS=OPEN DISPOSITION=REJECTED','PARENT_HOLON=Lead CHILD_TASK=A STATUS=OPEN');assert [(k.attempt,z.state(k,T+100)) for k in z.tasks]==[(1,'finished'),(2,'active')] and not z.tasks[0].closed
z=mk9('CHILD_TASK=late STATUS=OPEN','PARENT_HOLON=P CHILD_TASK=late STATUS=RETURNED ACCEPTED=NO','PARENT_HOLON=Lead CHILD_TASK=P STATUS=OPEN');assert len(z.tasks)==2 and z.root=='Lead'
z=mk9('PARENT_HOLON=P CHILD_TASK=late STATUS=OPEN','PARENT_HOLON=Lead CHILD_TASK=P STATUS=OPEN');assert z.tasks[0].parent is z.tasks[1] and z.root=='Lead'      # the child was announced first
z=mk9(*BASE[:2],'PARENT_HOLON=A CHILD_TASK=row STATUS=OPEN','PARENT_HOLON=A CONSUMING_PARENT=B CHILD_TASK=row EVENT=JOIN STATUS=RETURNED ACCEPTED=YES JOINED=YES');assert [x[2] for x in st(z)[2:]]==['active','andon'] and 'names two parents, A and B' in z.tasks[3].doubt
z=mk9(*BASE[:3],'PARENT_HOLON=P CHILD_TASK=far STATUS=OPEN');assert o.path(z,z.tasks[2])==['Lead','A','leaf'] and o.path(z,z.tasks[3])==['P','far'] and z.root=='Lead'      # an unknown parent renames nothing else
# two broken twins and one audit-andon
two=(*BASE,f'CHILD_TASK=leaf CONSUMING_PARENT=A {bad}',f'CHILD_TASK=leaf CONSUMING_PARENT=B {bad}');C_='CHILD_TASK=c CHILD_SKILL_SELECTED=audit-andon ANDON_FOR=leaf STATUS=OPEN'
z=mk9(*two,'PARENT_HOLON=Lead '+C_);assert [x[2] for x in st(z)[2:4]]==['andon']*2;z=mk9(*two,'PARENT_HOLON=A '+C_);assert [x[2] for x in st(z)[2:4]]==['finished','andon']
# steps that do not fit stay visible
R_1='CHILD_TASK=A STATUS=RETURNED RESULT=r1 CONSUMING_FRONTIER=f1 ACCEPTED=';tr=lambda z:dict(z.tasks[0].track(99))
z=mk9(BASE[0],R_1+'NO JOINED=NO PARENT_COMPLETE=NO',R_1+'YES JOINED=YES PARENT_COMPLETE=YES');assert tr(z)['JOINED']=='skipped' and 'never announced' in o.about(z,z.tasks[0],T+9)
z=mk9(BASE[0],R_1+'NO JOINED=NO','EVENT=JOIN '+R_1.replace('r1','r2')+'YES JOINED=YES');assert tr(z)['JOINED']=='odd' and 'joined result r2, but r1 was returned' in o.about(z,z.tasks[0],T+9)
z=mk9(BASE[0],R_1+'NO JOINED=NO','EVENT=JOIN '+R_1.replace('f1','f2')+'YES JOINED=YES');assert tr(z)['JOINED']=='odd'
z=mk9(BASE[0],R_1+'NO',R_1+'YES JOINED=NO','EVENT=JOIN '+R_1+'YES JOINED=YES PARENT_COMPLETE=NO',R_1+'YES JOINED=YES PARENT_COMPLETE=YES');assert set(tr(z).values())=={'done'}
z=mk9(*BASE[:1],'PARENT_HOLON=A CHILD_TASK=x STATUS=OPEN','CHILD_TASK=x STATUS=RETURNED ACCEPTED=YES JOINED=YES PARENT_COMPLETE=YES');assert '1 child joined with a step missing' in o.kids(z.tasks[0])
z=mk9(BASE[0],R_1+'NO JOINED=NO','EVENT=JOIN DISPOSITION=REJECTED '+R_1+'YES JOINED=YES');assert tr(z)['JOINED']=='odd' and st(z)[0][2]=='andon' and 'also says REJECTED' in o.about(z,z.tasks[0],T+9)
# tabs, numbers and list agree; an ancestor is shown but not counted
z=mk9(*BASE,'CHILD_TASK=A STATUS=OPEN DISPOSITION=SUPERSEDED');X_=o.screen(z,110,60,T+100,view=1);assert ' 1 ACTIVE 3 ' in '\n'.join(o.ANSI.sub('',x) for x in X_[0]) and len(X_[1])==4 and 'kept for its children' in '\n'.join(X_[0])
for z in(z,mk9(*two),mk9(*BASE)):
    for t_ in(T+100,T+4000,T+90000):
        c_=[z.state(k,t_) for k in z.tasks];assert len(z.view(2,t_))==c_.count('andon') and len(z.view(3,t_))==c_.count('finished') and c_.count('active')<=len(z.view(1,t_))
# an attack on r3: every one of these was wrong there
bad='STATUS=RETURNED RESULT=BLOCKED ACCEPTED=NO JOINED=NO';join='EVENT=JOIN STATUS=RETURNED RESULT=r ACCEPTED=YES JOINED=YES'
z=mk9(BASE[0],f'CHILD_TASK=A {bad}','CHILD_TASK=A DISPOSE=VERIFIED');assert st(z)[0][2]=='andon'                                          # a later note does not take the outcome back
z=mk9(BASE[0],f'CHILD_TASK=A {join}','CHILD_TASK=A DISPOSE=VERIFIED');assert st(z)[0][2]=='finished' and z.tasks[0].joined
z=mk9(BASE[0],'PARENT_HOLON=A CHILD_TASK=c STATUS=OPEN',f'CHILD_TASK=c {bad}');z.turn=('task_started',T);z.alive=T+3000;assert z.verdict(T+3000)[0].startswith('MAYBE ASK')      # an open parent is not a follow-up
z=mk9(BASE[0],f'CHILD_TASK=A {bad}');z.say('All other work goes on.',T+9);assert not z.tasks[0].seen;z.say('Now A, again.',T+9);assert z.tasks[0].seen
z=mk9(BASE[0],'PARENT_HOLON=A CHILD_TASK=x STATUS=OPEN',f'CHILD_TASK=x {bad}','PARENT_HOLON=A CHILD_TASK=x STATUS=OPEN','CHILD_TASK=x STATUS=RETURNED RESULT=r','CHILD_TASK=x STATUS=RETURNED RESULT=r ACCEPTED=YES',f'CHILD_TASK=x {join}',f'CHILD_TASK=A {join}');kw=o.ANSI.sub('',o.kids(z.tasks[0]));assert st(z)[0][2]=='finished' and kw=='1 child joined, 1 earlier try without a join',kw
z=mk9('PARENT_HOLON=Lead CHILD_TASK=X STATUS=OPEN',f'CHILD_TASK=X {bad}','PARENT_HOLON=Lead CHILD_TASK=X STATUS=OPEN','CHILD_TASK=X STATUS=RETURNED RESULT=BLOCKED DISPOSITION=SUPERSEDED ACCEPTED=NO JOINED=NO');assert st(z)[1][2]=='active' and 'could mean try 1 or try 2' in z.tasks[2].doubt
z=mk9(BASE[0]);z.turn=('task_started',T);z.alive=T+99999;assert z.status(T+700)[1]=='odd'
z.alive=T+700;assert z.verdict(T+701)[0].startswith('NOTHING BROKEN');assert z.verdict(T+900)[0].startswith('QUIET FOR');z.start('w',T+700);assert z.verdict(T+900)[0].startswith('NOTHING BROKEN')      # a prompt looks like silence
z.turn=('task_complete',T+700);z.error='usage limit';assert 'ended with an error' in z.status(T+701)[0] and 'usage limit' in z.status(T+701)[0]
q='```ini\nPARENT_HOLON=Lead\nCHILD_TASK=ghost\nJOINED=YES\n```\n';z=mk9(BASE[0]);z.say('An example:\n````markdown\n'+q+'````\n'+q.replace('ghost','real')+'after\n',T+9);assert [k.name for k in z.tasks]==['A','real'] and z.quoted==1 and z.tasks[1].frames[0][2]=='after'
z=mk9(BASE[0]);z.say('```ini\nPARENT_HOLON=Lead\nCHILD_TASK=open_end\nJOINED=YES\n',T+9);assert len(z.tasks)==1                       # never closed: no block
for day_ in('1960-01-01T00:00:00','9999-01-01T00:00:00'):
    try:o.epoch(day_);assert 0
    except ValueError:pass
z=o.Thread(p.with_name('deep.jsonl'))
for n_ in range(700):z.row(json.loads(msg(b(f'PARENT_HOLON=d{n_-1} CHILD_TASK=d{n_} STATUS=OPEN'),T)))
assert len(z.tasks)==700 and len(o.screen(z,100,40,T+5,view=0)[0])==40                                                                      # a very deep chain
f=p.with_name('gone.jsonl');f.write_text(msg(b(BASE[0]),T));z=o.Thread(f);z.read();f.unlink()
try:z.read();assert 0
except OSError:assert 'cannot be read now' in z.status(T+5)[0] and z.verdict(T+5)[1]==o.R
f.write_text(msg(b(BASE[0]),T));z.read();assert 'cannot be read' not in z.status(T+5)[0]
z=o.Thread(p.with_name('large.jsonl'))
for n_ in range(2000):z.row(json.loads(msg(b(f'PARENT_HOLON=Lead CHILD_TASK=j{n_}x STATUS=OPEN')+(b(f'CHILD_TASK=j{n_}x {bad}') if n_%10==0 else ''),T+n_)))
z.alive=T+2000;t0=time.perf_counter();o.screen(z,110,48,T+2001,view=2);took=time.perf_counter()-t0;assert took<2,took                           # 2,000 tasks, 200 broken
# damaged and replaced logs
f=p.with_name('dm0.jsonl');f.write_bytes(b'missing row data\n'+msg(b(BASE[0]),T).encode());z=o.Thread(f);z.read();assert len(z.tasks)==1 and z.damaged==1
f=p.with_name('dmg.jsonl');f.write_text(msg(b(BASE[0]),T)+'{"timestamp":"2026-99-99T00:00:00Z","x":1}\n'+msg(b(BASE[1]),T+1));z=o.Thread(f);z.read();assert len(z.tasks)==2 and z.damaged==1 and '1 damaged' in '\n'.join(o.screen(z,100,40,T+5)[0])
f.write_text(msg(b('PARENT_HOLON=Lead CHILD_TASK=N STATUS=OPEN'),T+2));z.read();assert [k.name for k in z.tasks]==['N'] and 'was replaced' in '\n'.join(o.screen(z,100,40,T+5)[0])
x_=lambda n:(ev('task_started',T)+'x'*300+'\n'+msg(b(f'PARENT_HOLON=Lead CHILD_TASK={n} STATUS=OPEN'),T)).encode()
f.write_bytes(x_('AAA'));z=o.Thread(f);z.read();f.write_bytes(x_('BBB'));z.read();assert [k.name for k in z.tasks]==['BBB'] and z.notice      # same size, same beginning
f.open('ab').write(msg(b('PARENT_HOLON=Lead CHILD_TASK=CCC STATUS=OPEN'),T+1).encode());z.notice='';z.read();z.read();assert len(z.tasks)==2 and not z.notice
z=mk9(*two);z.skill=('implementaudit','a long purpose '*20);z.damaged=3;z.notice='The log was replaced.'
for H in range(8,30):
    for v_ in(0,1,2,3):L,_=o.screen(z,40,H,T+9,view=v_);assert len(L)==H and all(o.wide(x)<=40 for x in L) and (H<10 or any('ANDON' in x for x in L)),(H,v_,len(L))
# wide letters and tiny windows
z=mk9(*BASE,'PARENT_HOLON=Lead CHILD_TASK=宽宽宽宽宽 STATUS=OPEN PURPOSE='+'漢字🙂é'*60)
for W,H in((32,8),(40,10),(80,24),(110,50)):
    for v_ in(0,1):
        L,_=o.screen(z,W,H,T+9,view=v_,sel=z.tasks[4]);assert len(L)==H and all(o.wide(x)<=W for x in L),(W,H)
    L,_=o.reader(z,z.tasks[4],W,H,T+9,0);assert len(L)==H and all(o.wide(x)<=W for x in L)
# scrolling: all the way up and down, the list never disappears
z=mk9(*(f'PARENT_HOLON=Lead CHILD_TASK=t{i} STATUS=OPEN' for i in range(40)));sel=None;sc=0;show=lambda a,b_:o.screen(z,100,24,T+60,a,False,False,'',b_,1)[1];got=set();full=len(show(0,None))
for up in(True,False,True):
    for _ in range(60):sel,sc=o.pick(up,sel,sc,40,show);sc=o.settle(sc,sel,show);v=show(sc,sel);got|={k.name for k in v};assert len(v)>=full-3 and (sel is None or sel in v),(len(v),full)
assert len(got)==40
z=mk9(' '.join(['PARENT_HOLON=Lead CHILD_TASK=same0 STATUS=OPEN']));z.row(json.loads(msg(''.join(b(f'PARENT_HOLON=Lead CHILD_TASK=s{i} STATUS=OPEN') for i in range(12)),T+5)))      # opened in the same message
show=lambda a,b_:o.screen(z,100,60,T+60,a,True,False,'',b_,1)[1];first=show(0,None)
assert all(show(0,k)==first for k in z.tasks);sel=z.tasks[0];sc=0
for _ in range(12):sel,sc=o.pick(False,sel,sc,13,show)
assert sel is z.tasks[-1]
# Claude Code
C0=o.CLAUDE;o.CLAUDE=p.parent/'cl';sid='c'*8+'-1111-1111-1111-111111111111';cf=o.CLAUDE/'proj'/f'{sid}.jsonl';sub=o.CLAUDE/'proj'/sid/'subagents'/'agent-abc123def.jsonl';sub.parent.mkdir(parents=True)
J_=lambda **k:json.dumps(k,separators=(',',':'))+'\n';asst=lambda t,stop,*c,**k:J_(parentUuid='x',isSidechain=False,message=dict(type='message',role='assistant',content=list(c),stop_reason=stop),type='assistant',timestamp=ts(t),**k);usr=lambda t,c,**k:J_(isSidechain=False,type='user',message=dict(role='user',content=c),timestamp=ts(t),**k);tx=lambda s:dict(type='text',text=s)
cf.write_text(J_(type='custom-title',customTitle='My work')+usr(T,'hello')+asst(T+1,'tool_use',tx(b('PARENT_HOLON=Boss CHILD_TASK=Q1 STATUS=OPEN')))+asst(T+2,'tool_use',dict(type='tool_use',id='u1',name='Agent',input=dict(description='check it',prompt='p')))+usr(T+3,[dict(type='tool_result',tool_use_id='u1',content='ok')],toolUseResult=dict(agentId='abc123def',status='async_launched')))
sub.write_text(usr(T+3,'p').replace('"isSidechain":false','"isSidechain":true'))
assert o.find(sid)==cf and o.find('abc123def')==sub and o.find('../../x')is None;c1=o.Thread(o.find(sid));c1.read();c1.verify(T+9)
assert (c1.app,c1.title,c1.root,c1.status(T+9)[1])==('Claude Code','My work','Boss','on') and c1.crew(c1.tasks[0])=='work'
cf.open('a').write(J_(type='queue-operation',operation='enqueue',timestamp=ts(T+19),content='somebody quotes <task-notification>\n<task-id>abc123def</task-id>\n<status>completed</status>'));c1.read();assert c1.crew(c1.tasks[0])=='work'
c0=o.Thread(cf);c0.read();c0.claude(J_(type='queue-operation',operation='enqueue',timestamp=ts(T+20),content='<task-notification>\n<task-id>abc123def</task-id>\n<status>failed</status>\n</task-notification>').encode());assert c0.broken(c0.tasks[0])=='a worker was stopped by the app' and c0.state(c0.tasks[0],T+31)=='andon'      # the parent's own log says it, no worker log is opened
cf.open('a').write(J_(type='queue-operation',operation='enqueue',timestamp=ts(T+20),content='<task-notification>\n<task-id>abc123def</task-id>\n<status>completed</status>\n</task-notification>'))
sub.open('a').write(asst(T+20,'end_turn',tx('done')).replace('"isSidechain":false','"isSidechain":true'));cf.open('a').write(asst(T+30,'end_turn',tx(b('CHILD_TASK=Q1 STATUS=RETURNED ACCEPTED=YES JOINED=YES'))));c1.read();c1.verify(T+31)
assert c1.crew(c1.tasks[0])=='stopped' and c1.status(T+31)[1]=='off' and len(c1.view(3,T+99))==1
cf.open('a').write(usr(T+40,'<command-name>/x</command-name>')+usr(T+41,'note',isMeta=True));c1.read();assert c1.status(T+42)[1]=='off'
cf.open('a').write(usr(T+50,'go')+usr(T+51,[tx('[Request interrupted by user]')]));c1.read();assert 'stopped' in c1.status(T+52)[0]
cf.open('a').write(asst(T+60,'stop_sequence',tx('API Error'),isApiErrorMessage=True));c1.read();assert c1.error
fake=usr(T+70,'the text says {\\"type\\":\\"assistant\\"} and ```ini CHILD_TASK=evil```');cf.open('a').write(fake);c1.read();assert len(c1.tasks)==1       # what the user typed is no block
# two workers with one description, a summary the app wrote, quoted markers, a time inside a tool result
cf.write_text(usr(T,'go')+asst(T+2,'tool_use',*[dict(type='tool_use',id=i_,name='Agent',input=dict(description='look',prompt='p')) for i_ in('v1','v2')])+usr(T+3,[dict(type='tool_result',tool_use_id='v1',content='ok')],toolUseResult=dict(status='completed',agentId='x'*9)));c2=o.Thread(cf);c2.read();assert sorted(v[0] for v in c2.workers.values())==['idle','run']
cf.open('a').write(usr(T+4,[dict(type='tool_result',tool_use_id='v2',content='x "<command-name>" and "[Request interrupted by user]"')],toolUseResult=dict(status='completed',agentId='y'*9,timestamp='2031-01-01T00:00:00Z')));c2.read();assert {v[0] for v in c2.workers.values()}=={'idle'} and c2.turn[0]=='task_started' and c2.alive==T+4
cf.open('a').write(usr(T+5,['<command-name>',{}] and [tx('about "<command-name> and "[Request interrupted by user')]));c2.read();assert c2.turn==('task_started',T+5)
cf.open('a').write(asst(T+6,'end_turn',tx('done'))+usr(T+7,'This session is being continued',isCompactSummary=True));c2.read();assert c2.status(T+8)[1]=='off'
o.CLAUDE=C0
# a word after the join, or a join that does not name its result, is not forgotten
JN='CHILD_TASK=A EVENT=JOIN STATUS=RETURNED RESULT=r ACCEPTED=YES JOINED=YES'
for d_ in('REJECTED','SUPERSEDED'):
    z=mk9(BASE[0],'CHILD_TASK=A STATUS=RETURNED RESULT=r',JN,f'CHILD_TASK=A DISPOSITION={d_}');assert z.broken(z.tasks[0])==f'joined, but a later block says {d_}' and st(z)[0][2]=='andon' and dict(z.tasks[0].track(9))['JOINED']=='odd',z.broken(z.tasks[0])
z=mk9(BASE[0],'CHILD_TASK=A STATUS=RETURNED RESULT=r',JN.replace('RESULT=r ',''));assert 'its join does not say which result was joined, r was returned before' in o.ANSI.sub('',o.about(z,z.tasks[0],T+9))
z=mk9(B_0:='PARENT_HOLON=Lead CHILD_TASK=PP STATUS=OPEN','PARENT_HOLON=PP CHILD_TASK=A STATUS=OPEN','CHILD_TASK=A STATUS=RETURNED RESULT=r',JN.replace('RESULT=r ',''));assert 'step missing' in o.kids(z.tasks[0])
# one step view: the card, the state and the parent say the same
import itertools
OP='PARENT_HOLON=PP CHILD_TASK=A STATUS=OPEN';RT='CHILD_TASK=A STATUS=RETURNED RESULT=r';AC=RT+' ACCEPTED=YES';JO='CHILD_TASK=A EVENT=JOIN STATUS=RETURNED RESULT=r ACCEPTED=YES JOINED=YES';SK=OP+' CHILD_SKILL_SELECTED=audit-assess';LD='CHILD_TASK=A LOAD=VERIFIED'
RF=RT.replace('=r','=REFUSED');RJ=RF+' DISPOSITION=REJECTED ACCEPTED=NO JOINED=NO'
def look(*bs):
    z=mk9('PARENT_HOLON=Lead CHILD_TASK=PP STATUS=OPEN',*bs);k=[x for x in z.tasks if x.name=='A'][-1]
    return ''.join(dict(done='+',odd='!',skipped='?',wait='.')[v] for _,v in k.track(99)),z.state(k,T+20),o.ANSI.sub('',o.kids(z.tasks[0])),z,k
MATRIX=[((OP,RT,AC,JO),'++++','finished','its child joined'),
 ((SK,LD,RT,AC,JO),'+++++','finished','its child joined'),
 ((SK,RT,AC,JO),'+?+++','finished','1 child joined with a step missing'),
 ((OP,RT,JO),'++?+','finished','1 child joined with a step missing'),
 ((OP,AC,JO),'+?++','finished','1 child joined with a step missing'),
 ((OP,RT,AC,JO.replace('ACCEPTED=YES','ACCEPTED=NO')),'++!+','andon','1 child joined with a contradiction'),
 ((OP,RT,AC,JO,'CHILD_TASK=A ACCEPTED=NO'),'++!+','andon','1 child joined with a contradiction'),
 ((OP,RT,AC,JO,'CHILD_TASK=A JOINED=NO'),'+++!','andon','1 child ended with a contradiction'),
 ((OP,RT,AC,JO.replace('JOINED=YES','JOINED=NO')),'+++!','andon','1 child ended with a contradiction') ,
 ((OP,RT,AC,JO,'CHILD_TASK=A DISPOSITION=REJECTED'),'+++!','andon','1 child joined with a contradiction'),
 ((OP,RF),'++..','andon','1 child ended refused'),((OP,RF,RJ),'++..','andon','1 child ended refused'),
 ((OP,RF,RJ,JO.replace('=r','=REFUSED')),'++?!','andon','1 child joined with a contradiction'),
 ((OP,RF,RJ,OP,RT,AC,JO),'++++','finished','1 child joined, 1 earlier try without a join'),
 ((OP,'CHILD_TASK=A STATUS=BLOCKED',RT,AC,JO),'++++','finished','its child joined'),      # the worker returned after all
 ((SK,LD,'CHILD_TASK=A LOAD=FAILED'),'+!...','andon','1 child ended with a contradiction')]
for bs,steps_,state_,words in MATRIX:
    got=look(*bs)[:3]
    assert got==(steps_,state_,words),(bs,got,(steps_,state_,words))
z=look(OP,'CHILD_TASK=A STATUS=BLOCKED ACCEPTED=NO JOINED=NO','PARENT_HOLON=PP CHILD_TASK=B STATUS=OPEN',RF.replace('=A','=B'),RJ.replace('=A','=B'))
assert z[2]=='2 children ended without a usable result: 1 blocked, 1 refused' and [''.join(v[0] for _,v in k.track(9)) for k in z[3].tasks[1:]]==['dwww','ddww']
n_=0
for bs in itertools.chain.from_iterable(itertools.product((LD,RT,RF,AC,JO,RJ,'CHILD_TASK=A ACCEPTED=NO','CHILD_TASK=A STATUS=BLOCKED','CHILD_TASK=A JOINED=NO',JO.replace('=r','=q'),'CHILD_TASK=A DISPOSITION=REJECTED'),repeat=i) for i in range(1,5)):
    v,state_,words,z,k=look(SK,*bs);n_+=1
    assert (words=='its child joined')==(set(v)=={'+'}),(bs,v,words)                        # green at the parent only if every step is green
    assert ('!' in v)==('contradiction' in words) or k.bad and '!' in v,(bs,v,words)
    assert '!' not in v or state_=='andon' and z.broken(k),(bs,v,state_)                     # a red step always needs somebody
    assert not k.bad or state_=='andon',(bs,v,state_)
    if state_=='finished':assert k.joined,(bs,v)
assert n_==11+11**2+11**3+11**4
# what became of the children: a contradiction or a missing step stays visible at the parent
B_='PARENT_HOLON=Lead CHILD_TASK=PP STATUS=OPEN';C_='PARENT_HOLON=PP CHILD_TASK={0} STATUS=OPEN';J2='CHILD_TASK={0} EVENT=JOIN STATUS=RETURNED RESULT={1} ACCEPTED=YES JOINED=YES'
z=mk9(B_,C_.format('x'),'CHILD_TASK=x STATUS=RETURNED RESULT=a',J2.format('x','b'),C_.format('y'),'CHILD_TASK=y STATUS=RETURNED RESULT=c','CHILD_TASK=y STATUS=RETURNED RESULT=c ACCEPTED=YES',J2.format('y','c'));kw=o.ANSI.sub('',o.kids(z.tasks[0]))
assert kw=='1 child joined with a contradiction, 1 child joined' and z.broken(z.tasks[1])=='joined result b, but a was returned' and not z.broken(z.tasks[2]),kw
z=mk9(B_,C_.format('x'),'CHILD_TASK=x STATUS=RETURNED RESULT=r DISPOSITION=REJECTED ACCEPTED=YES JOINED=YES',J2.format('PP','p'));assert 'contradiction' in o.kids(z.tasks[0]) and 'all' not in o.kids(z.tasks[0])
_e={k:os.environ.get(k) for k in('LOCALAPPDATA','XDG_STATE_HOME')};_v='LOCALAPPDATA' if os.name=='nt' else 'XDG_STATE_HOME'
def at_(x):os.environ[_v]=str(x);return o.state_file()
_h=o.HOME,o.CLAUDE;o.HOME,o.CLAUDE=p.parent/'cx/sessions',p.parent/'cl/projects'
try:
    assert at_(p.parent/'st')==p.parent/'st/obeya/recent.json'
    assert [at_(x) for x in(pathlib.Path(o.__file__).parent,p.parent/'cx',p.parent/'cx/sessions/2030',p.parent/'cl/projects','relative')]==[None]*5      # never in the program or the logs
finally:
    o.HOME,o.CLAUDE=_h
    for k,v_ in _e.items():os.environ.pop(k,None) if v_ is None else os.environ.__setitem__(k,v_)
assert not o.Recent(None).ids() and o.Recent(None).save(lambda L:L)is None
# long texts and the tree
g=o.Thread(p2);G=lambda s:g.row(json.loads(s));long=' '.join(f'word{i}' for i in range(120))
G(msg('```ini\nPARENT_HOLON=Lead\nCHILD_TASK=PP\nSTATUS=OPEN\n```\n\n'+long+'\n\nSecond part ends HERE.',T))
for n_,pa in(('K1','PP'),('K2','PP'),('G1','K1'),('Z','Lead')):G(msg(b(f'PARENT_HOLON={pa} CHILD_TASK={n_} STATUS=OPEN PURPOSE=why'),T+1))
R_=lambda L:'\n'.join(o.ANSI.sub('',x) for x in L);P_=g.tasks[0]
for k in g.tasks:k.full=False
x=R_(o.screen(g,100,40,T+5,sel=g.tasks[3])[0]);assert ' ├─ K1' in x and ' │  └─▶G1' in x and ' └─ K2' in x and 'Lead › PP › K1 › G1' in x and 'waiting for 2 children' in x,x
P_.full=True;x=R_(o.screen(g,100,26,T+5,sel=P_)[0]);assert 'shift+↓' in x and 'word119' not in x
x=R_(o.screen(g,100,60,T+5,sel=P_)[0]);assert 'word119' in x and 'HERE' not in x                                # free lines are used
seen='';off=0
while 1:
    L,got=o.reader(g,P_,60,12,T+5,off);assert len(L)==12 and got<=off and all(len(o.ANSI.sub('',x))<=60 for x in L);seen+=R_(L)
    if 'end of text' in L[-1]:break
    off+=1
assert all(f'word{i}' in seen for i in range(120)) and 'HERE' in seen and '├─ K1' in seen                         # nothing is lost
for W,H in((40,14),(80,30),(110,70)):
    for k in g.tasks:
        L,_=o.screen(g,W,H,T+5,sel=k);assert len(L)==H and all(len(o.ANSI.sub('',x))<=W for x in L)
assert J(list('\x1b[1;2B\x1b[1;2A'))==['more','less']
print('all checks passed')
