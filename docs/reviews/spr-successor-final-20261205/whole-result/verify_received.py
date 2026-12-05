#!/usr/bin/env python3
"""Read-only immutable-object receiving for the fresh whole-result SPR review."""
import collections
import hashlib
import json
import pathlib
import posixpath
import re
import subprocess

REPO = pathlib.Path('/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md')
OUT = pathlib.Path('/tmp/spr-successor-20261205/reviews/whole')
RECOVERY = pathlib.Path('/tmp/spr-successor-20261205/recovery')
C = '99658af477e2e17206f9fa044edaa20f4aa21a3b'
B = 'c7fe463c940e97fe543b6f46850faf75ce7afb81'
FILING = 'f0ea4d3bd11fa3cf8fe676d9a0373327ebfeb458'
R = 'docs/research/native-receiving/spr-current-20261205'
S = 'docs/research/genealogy/current-programme/v1/families/spr/current'
inputs = {}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO)

def raw(path, commit=C):
    b = git('show', f'{commit}:{path}')
    inputs[f'{commit}:{path}'] = {'bytes': len(b), 'sha256': sha(b)}
    return b

def obj(path, commit=C):
    return json.loads(raw(path, commit))

result = {'scope': 'Immutable-object custody/population/applicability checks only; no product execution, source mutation, acceptance, integration or closure.', 'implementation_commit': C, 'implementation_tree': git('rev-parse', C+'^{tree}').decode().strip(), 'filing_commit': FILING, 'filing_tree': git('rev-parse', FILING+'^{tree}').decode().strip(), 'checks': {}, 'rows': [], 'synthesis_entries': [], 'input_bindings': inputs}
decision = obj(R+'/INCORPORATION-DECISIONS.json')
rows = decision['rows']
by_lineage = {l: [x for x in rows if x['lineage'] == l] for l in ('L1','L2','L3')}
science = {l:obj(S+f'/SPR-{l}-CURRENT-PROPERTIES.json') for l in by_lineage}
native_paths = set()
for l, lr in by_lineage.items():
    sr = science[l]
    ids = [x['id'] for x in lr]
    sids = [x['id'] for x in sr['records']]
    assert ids == sids and len(ids) == len(set(ids))
    for i,(a,b) in enumerate(zip(lr,sr['records'])):
        assert a['source_pointer'] == b['source_pointer'] == f'/properties/{i}'
        assert a['source_ledger_sha256'] == sr['source_ledger_sha256']
        assert a['name'] == b['title']
        for key in ['guard_and_meaning','cheaper_path','native_owners','actual_argument','related_observations','observation_limit','scientific_limits','evidence_rule']:
            assert key in a and a[key], (a['id'],key)
        owners = a['native_owners']
        paths = list(owners.values()) if isinstance(owners,dict) else [x['path'] for x in owners]
        native_paths.update(paths)
        result['rows'].append({'id':a['id'],'lineage':l,'source_pointer':a['source_pointer'],'source_ledger_sha256':a['source_ledger_sha256'],'incorporation_decision':a['incorporation_decision'],'cluster':a['cluster'],'owners':paths,'related_observations':a['related_observations'],'guard_and_meaning':a['guard_and_meaning'],'observation_limit':a['observation_limit'],'row_sha256_canonical_json':sha(json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()),'source_identity_name_pointer_hash_join':'PASS'})
    assert raw(S+f'/SPR-{l}-CURRENT-PROPERTIES.json',B) == raw(S+f'/SPR-{l}-CURRENT-PROPERTIES.json',C)
for p in native_paths:
    assert raw(p)
counter = collections.Counter(x['incorporation_decision'] for x in rows)
assert dict(counter) == decision['counts']
assert decision['population']['duplicate_relationships'] == {'ERE-C0219':'ERE-C0110','ERE-C0311':'ERE-C0015'}
assert decision['population']['superseded_distinct'] == 'ERE-C0223'
result['checks']['population'] = {'result':'PASS','rows':len(rows),'lineage_counts':{l:len(v) for l,v in by_lineage.items()},'distinct_claims':len(rows)-len(decision['population']['duplicate_relationships']),'duplicate_relationships':decision['population']['duplicate_relationships'],'superseded_distinct':'ERE-C0223','all_scientific_json_unchanged_from_baseline':True,'counts':dict(counter),'lineage_dispositions':{l:dict(collections.Counter(x['incorporation_decision'] for x in lr)) for l,lr in by_lineage.items()}}

syn = obj(R+'/SYNTHESIS-INCORPORATION.json')
ss = syn['source_analysis']
expected = {'directions':63,'questions':20,'stronger_hypotheses':19,'configurations':12,'transitions':21,'rejected_novelty':10,'useful_partials':3}
source_bindings = 0
for name,n in expected.items():
    items=ss[name]
    assert len(items)==n and len({v['id'] for v in items})==n
    for v in items:
        sources=v.get('sources') or [v['source']]
        source_bindings += len(sources)
        for s in sources:
            assert s['pointer'].startswith('/') and re.fullmatch('[a-f0-9]{64}',s['sha256'])
        assert v['native_owner_refs']
        for own in v['native_owner_refs']:
            assert own in ss['native_owner_dictionary']
        for k in ['binding_guard','known_supplied_field','receiving_consequence_and_limits','integration_rationale']:
            assert v.get(k), (name,v['id'],k)
        result['synthesis_entries'].append({'kind':name,'id':v['id'],'sources':sources,'native_owner_refs':v['native_owner_refs'],'downstream_consumers':v.get('downstream_consumers'),'source_status':v.get('source_status'),'candidate_qualification':v.get('candidate_qualification'),'entry_sha256_canonical_json':sha(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())})
assert all(v['source_status']=='EXAMINED_UNRESOLVED' for v in ss['stronger_hypotheses'])
assert all(v['source_status']=='REJECTED_AS_NEW_PROPERTY' for v in ss['rejected_novelty'])
assert len(ss['direction_groups'])==32
result['checks']['synthesis']={'result':'PASS','populations':expected,'entries':sum(expected.values()),'direction_groups':32,'source_bindings':source_bindings,'all_stronger_hypotheses_unresolved':True,'all_novelty_rejected':True,'historical_pending_labels_explicitly_scoped':syn['input_scope'],'actual_evidence_application_limit':syn['evidence_applicability']}

manifest=obj(R+'/EVIDENCE-MANIFEST.json')
manifest_results=[]
for e in manifest['files']:
    p=posixpath.normpath(R+'/'+e['path'])
    b=raw(p)
    assert len(b)==e['bytes'] and sha(b)==e['sha256'],p
    manifest_results.append({'path':p,'bytes':len(b),'sha256':sha(b),'result':'PASS'})
result['checks']['evidence_manifest']={'result':'PASS','entries':len(manifest_results),'unique_paths':len({x['path'] for x in manifest_results}),'files':manifest_results}

native=obj(R+'/evidence/candidate/native-source-bindings.json')
native_results=[]
for p,h in native['candidate_source'].items():
    observed=raw(p,'4e586eff5b7b179b2630399a61b4a0296c6f897c')
    final=raw(p,C)
    base=raw(p,B)
    assert sha(observed)==h
    assert sha(base)==native['baseline'][p]
    native_results.append({'path':p,'baseline_sha256':sha(base),'observed_source_sha256':sha(observed),'final_sha256':sha(final),'final_equals_observed':final==observed})
result['checks']['native_bindings']={'result':'PASS','bindings':native_results,'changed_since_original_observed_subject':[x['path'] for x in native_results if not x['final_equals_observed']],'change_interpretation':'P/F/A receive DRF additions; repository-state comparison also receives DRF history. Subject-specific changed-source/composed-response reviews must supply applicability, not pretend whole-file equality.'}

composed=(RECOVERY/'pr333-comments.json')
comments=json.loads(composed.read_text())
compose_comment=next(x['body'] for x in comments if x['id']==7437199211)
section=compose_comment.split('## Complete SOURCE-MANIFEST.json',1)[1].split('## Complete FREEZE.json',1)[0]
composition_manifest=json.loads(re.search(r'```json\s*(.*?)```',section,re.S).group(1))
result['checks']['composed_observation_manifest']=composition_manifest
for e in composition_manifest['files']:
    b=raw(e['source_path'])
    assert len(b)==e['bytes'] and sha(b)==e['sha256']
result['checks']['composed_observation_six_files_match_final']=True
result['checks']['composed_to_final_native_delta']=git('diff','--name-only','285b4d337f5d16a98a66680f5e6684c55031061d',C,'--','skills/').decode().splitlines()
assert not result['checks']['composed_to_final_native_delta']
result['checks']['filing_to_frozen_native_delta']=git('diff','--name-only',C,FILING,'--','skills/').decode().splitlines()

for p in sorted(RECOVERY.glob('*.json')):
    b=p.read_bytes();inputs[str(p)]={'bytes':len(b),'sha256':sha(b)}
result['checks']['final_tree_equals_terminal_checkout']=git('rev-parse',C+'^{tree}')==git('rev-parse','9f2e21f3d864f5c6d7a8706095b7da05c01bc702^{tree}')
assert result['checks']['final_tree_equals_terminal_checkout']
result['checks']['immutable_commit_parents']={x:git('show','-s','--format=%P',x).decode().strip().split() for x in [C,'9f2e21f3d864f5c6d7a8706095b7da05c01bc702',FILING]}
result['checks']['incorporation_records_unchanged_since_original_integrated_review']={p:raw(R+'/'+p,'f1cb3b8c56969b76d59951c1359380beb5791e80')==raw(R+'/'+p,C) for p in ['INCORPORATION-DECISIONS.json','SYNTHESIS-INCORPORATION.json']}
q='docs/reviews/spr-filing-correction-20261205/qualification'
terminal={}
for run_id,job_id in [('47519602657','145672746916'),('47513282963','145653154689')]:
    le=obj(f'{q}/{run_id}/job-{job_id}.log.json',FILING)
    lb=le['body'].encode('utf-8')
    assert len(lb)==le['original_utf8_bytes'] and sha(lb)==le['original_sha256']
    rm=obj(f'{q}/{run_id}/run-{run_id}.json',FILING)
    jm=obj(f'{q}/{run_id}/jobs-{run_id}.json',FILING)
    tm=obj(f'{q}/{run_id}/terminal-{run_id}.json',FILING)
    assert rm['status']=='completed' and rm['conclusion']=='success'
    assert jm['total_count']==1 and len(jm['jobs'])==1
    job=jm['jobs'][0]
    assert str(job['id'])==job_id and len(job['steps'])==13
    assert all(x['status']=='completed' and x['conclusion']=='success' for x in job['steps'])
    assert tm['log_bytes']==len(lb) and tm['log_sha256']==sha(lb)
    lines=le['body'].splitlines()
    assert len(lines)==tm['log_lines']
    for d in tm['decisive_lines']:
        assert lines[d['line']-1]==d['text']
    assert 'verify-package: ok' in le['body']
    assert 'check-validation-registry: ok (91 tests; one canonical CI route)' in le['body']
    structured=[]
    for i,line in enumerate(lines,1):
        candidate=re.sub(r'^\ufeff?\S+Z\s+', '', line)
        if candidate.startswith('{'):
            try:
                v=json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(v,dict):structured.append({'line':i,'value':v})
    terminal[run_id]={'result':'PASS for terminal custody/status/application checks','recorded_head':rm['head_sha'],'job_id':job_id,'steps':len(job['steps']),'log_bytes':len(lb),'log_lines':len(lines),'log_sha256':sha(lb),'structured_dictionaries':len(structured),'decisive_lines':tm['decisive_lines'],'source_receiving':tm['source_receiving'],'setup':tm['setup'],'final_policy_observation':tm['final_policy_observation']}
assert terminal['47519602657']['structured_dictionaries']==47
assert terminal['47513282963']['structured_dictionaries']==47
result['checks']['terminal_occurrences']=terminal
result['status']='PASS for all completed identity/population/evidence-custody checks; semantic judgment remains the separate reviewer report.'
(OUT/'immutable-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
summary={k:v for k,v in result['checks'].items() if k not in ['evidence_manifest','native_bindings','composed_observation_manifest','immutable_commit_parents','terminal_occurrences']}
summary['terminal_occurrences']={k:{x:y for x,y in v.items() if x not in ['decisive_lines','source_receiving','setup','final_policy_observation']} for k,v in terminal.items()}
summary['evidence_manifest']={'entries':len(manifest_results),'all_match':True}
summary['source_bindings_recorded']=len(inputs)
print(json.dumps(summary,ensure_ascii=False,indent=2))
