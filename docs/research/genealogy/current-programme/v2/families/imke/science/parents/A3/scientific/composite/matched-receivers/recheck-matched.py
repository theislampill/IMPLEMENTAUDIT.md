#!/usr/bin/env python3
"""Recheck retained receiving evidence and arithmetic; never regenerate model responses."""
import hashlib,json,re
from fractions import Fraction as F
from pathlib import Path
BASE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ptr(d,p):
 for k in p.strip('/').split('/'):d=d[int(k)] if isinstance(d,list) else d[k]
 return d
def run():
 protocol=load(BASE/'PROTOCOL.json');oracle=load(BASE/'predeclared-oracle.json');assessment=load(BASE/'AUTHOR-ASSESSMENT.json');atoms=load(BASE/'content-atoms.json');content=[tuple(x) for x in atoms['knowledge_atoms']+atoms['task_atoms']]
 assert sha(BASE/'PROTOCOL.json')==assessment['protocol_sha256']
 assert sha(BASE/'predeclared-oracle.json')==protocol['oracle_sha256']==assessment['oracle_sha256']
 assert sha(BASE/'content-atoms.json')==protocol['knowledge_atoms_sha256']
 # Recompute the finite oracle independently of each participant's response.
 for task,p in [('A',F(0)),('B',F(1,4)),('C',F(9,10))]:
  actual={'cache':float(1+40*p),'fresh':7,'checked':float(F(3,2)+(1-p)+7*p)};assert actual==oracle[task]['costs']
 assert float(1+40*F(1,4)*F(1,10))==oracle['D']['costs']['cache']==2
 assert (4-1)/10==oracle['E']['boundary_q']==.3
 assert str(F(7-4)/F(17,2))==oracle['F']['boundary_f']=='6/17'
 assert oracle['G']['N3']['checked']==18+4*3==30 and oracle['G']['N10']['checked']==18+4*10==58
 assert oracle['G']['break_even']==18/(7-4)==6 and oracle['G']['first_strict_saving_integer']==7
 for w,x,y in [('world1',[2]*9+[22],[5]*10),('world2',[4]*10,[2]*9+[32])]:
  calc=lambda a:float(F(sum(a),len(a))+20*F(sum(z>10 for z in a),len(a)))
  assert calc(x)==oracle['H'][w]['X'] and calc(y)==oracle['H'][w]['Y']
 records=[]
 for cond,row in zip(protocol['conditions'],assessment['observations']):
  code=cond['condition'];assert code==row['condition'];path=BASE/cond['path'];text=path.read_text();assert sha(path)==cond['sha256']==row['input_sha256']
  if code=='R17':parsed=re.findall(r'^(K\d+|[A-H]): (.*)$',text,re.M)
  elif code=='R29':parsed=re.findall(r'^\| (K\d+|[A-H]) \| (.*) \|$',text,re.M)
  else:
   decoded=json.loads(text);parsed=[(x['id'],x['content']) for x in decoded['knowledge_records']]+[(x['id'],x['question']) for x in decoded['task_records']]
  assert parsed==content and len(content)==17
  response=BASE/row['response_path'];d=load(response);assert sha(response)==row['response_sha256'] and set(d)==set('ABCDEFGH')
  assert response.stat().st_size==row['response_utf8_bytes'] and path.stat().st_size==row['input_utf8_bytes']
  for check in row['numeric_recovery_checks']:
   actual=ptr(d,check['response_pointer']);assert isinstance(actual,(int,float)) and abs(actual-check['expected'])<1e-12
  records.append({'condition':code,'content_atoms_equal':True,'response_identity_matches':True,'numeric_fields_recovered':len(row['numeric_recovery_checks']),'author_scored_cases':row['cases_satisfying_all_required_criteria'],'input_utf8_bytes':row['input_utf8_bytes'],'response_utf8_bytes':row['response_utf8_bytes']})
 return {'status':'PASS','study':'C-W06','scope':'Rechecks exact retained input/response identities, identical content atoms, finite oracle arithmetic and selected numeric response fields. Does not regenerate model behavior or independently judge every author-scored semantic requirement.','observations':records}
if __name__=='__main__':
 result=run();(BASE/'observation-recheck.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,indent=2))
