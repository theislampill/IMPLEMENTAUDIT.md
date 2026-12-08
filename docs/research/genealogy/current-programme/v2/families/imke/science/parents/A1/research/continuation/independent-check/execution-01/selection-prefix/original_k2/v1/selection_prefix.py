#!/usr/bin/env python3
"""Reproduce finite A1 scientific witnesses. Python standard library only.
No network, installed database, model API or native repository is used.
"""
from pathlib import Path
from itertools import combinations
from copy import deepcopy
import json, hashlib, platform, sys
root=Path(__file__).resolve().parent
inputs=json.loads((root/'inputs.json').read_text())

def ids(rows): return [r['id'] for r in rows]
def ranked(rows): return sorted(rows,key=lambda r:(-r['score'],r['id']))
q=inputs['retrieval']; docs=q['documents']; k=q['k']; scope=q['scope']
is_applicable=lambda r:r['scope']==scope
r=ranked(docs)
post=[d for d in r[:k] if is_applicable(d)]
pre=ranked([d for d in docs if is_applicable(d)])[:k]
refill=[]; inspected=0
for d in r:
 inspected+=1
 if is_applicable(d): refill.append(d)
 if len(refill)==k: break
cheap_query={'id':'r1','scope':'dry'}
cheap_direct=[d for d in docs if d['id']==cheap_query['id'] and d['scope']==cheap_query['scope']]
unknown=deepcopy(docs)
for d in unknown:
 if d['id']==q['unknown_variant']['id']: d['scope']=None
unknown_retained=[{'id':d['id'],'applicability':'UNKNOWN' if d['scope'] is None else 'APPLICABLE'} for d in ranked(unknown) if d['scope'] in (scope,None)][:k]
retrieval=dict(rank_then_filter_no_refill=ids(post),filter_then_rank=ids(pre),rank_filter_refill=ids(refill),refill_metadata_checks=inspected,prefilter_metadata_checks=len(docs),constructive_candidate_methods=[d['method'] for d in pre if d['outcome']=='PASS'],adverse_evidence=[d['id'] for d in pre if d['outcome']=='FAIL'],cheap_direct=ids(cheap_direct),unknown_retained=unknown_retained,relation='order-sensitive at k; refill restores the fixed-ranking answer')
