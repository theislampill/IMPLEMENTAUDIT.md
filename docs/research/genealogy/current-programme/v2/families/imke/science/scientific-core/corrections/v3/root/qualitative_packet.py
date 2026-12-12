#!/usr/bin/env python3
"""Bounded qualitative-root packet receiving from literal admitted OP14 values."""
import argparse,hashlib,json
from pathlib import Path
def key(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def receive(I):
 g=I['actual_OP14']['analytical_dependency_graph'];expected=I['actual_OP14']['leaf_dependencies']
 def ancestors(n,seen=None):
  seen=set() if seen is None else set(seen)
  if n in seen:raise ValueError('Cycle outside supplied DAG scope')
  seen.add(n);ps=g[n]['parents']
  return {n} if not ps else set().union(*(ancestors(p,seen) for p in ps))
 H=list(g);roots={n:sorted(ancestors(n)) for n in H};assert roots==expected
 dictionary={n:{'root_id':n,'kind':g[n]['kind']} for n in H if not g[n]['parents']}
 q={n:[dictionary[r] for r in roots[n]] for n in H}
 counts={n:len(roots[n]) for n in H};losses=[[a,b] for i,a in enumerate(H) for b in H[i+1:] if counts[a]==counts[b] and q[a]!=q[b]]
 assert ['K1_incidence','u_abc_received_row'] in losses
 def consumer(packet,available_dictionary):
  if available_dictionary is None:return {'status':'UNKNOWN_INTERPRETATION_KIND','received_root_ids':list(packet),'reason':'No kind is inferred from a suggestive root-ID spelling.'}
  if any(r not in available_dictionary for r in packet):return {'status':'UNKNOWN_INTERPRETATION_KIND','received_root_ids':list(packet)}
  return {'status':'EXACT_FOR_DECLARED_ROOT_ID_AND_KIND_QUESTION','answer':[available_dictionary[r] for r in packet]}
 consumed={n:consumer(roots[n],dictionary) for n in H};missing={n:consumer(roots[n],None) for n in H}
 assert all(consumed[n]['answer']==q[n] for n in H)
 identity_losses=[[a,b] for i,a in enumerate(H) for b in H[i+1:] if roots[a]==roots[b]]
 return {'schema':'IMKE-S-v3-qualitative-packet-receiving','source':'A2:CMP-05 actual OP14 premise DAG/root identities/kinds',
  'source_outputs':{'native_node_ids':H,'actual_leaf_dependencies':roots,'actual_root_kind_dictionary':dictionary},
  'independently_declared_receiving_task':I['task'],'required_answers':q,
  'count_only_candidate':{'projection':counts,'collision_witnesses':losses,'verdict':'INSUFFICIENT_FOR_ROOT_IDENTITY_AND_KIND','adequate_for_the_distinct_count_only_question':True},
  'root_id_packet':{'projection':roots,'available_dictionary':dictionary,'consumed':consumed,'all_declared_answers_preserved':True},
  'deliberately_unavailable_dictionary_control':missing,
  'richer_source_observations_not_preserved':{'node_identity_collisions':identity_losses,'full_derivation_path':'NOT_PRESERVED_BY_ROOT_SET_ALONE'},
  'empirical_interpretation':{'independent_empirical_roots':I['actual_OP14']['independent_empirical_observation_leaves'],
   'distinct_named_roots_are_independent_measurements':False,'source_root_kinds_preserved':True},
  'checks':{'native_root_values_match':True,'actual_count_collision':True,'executed_consumer_matches_reference':True,'missing_dictionary_retains_unknown':all(x['status']=='UNKNOWN_INTERPRETATION_KIND' for x in missing.values()),'no_full_graph_recovery_claim':bool(identity_losses)},
  'scope':'Authored finite packet/interpretation/fidelity/usability comparison on seven existing derivation-node requests. Missing-dictionary control is an authored withholding control, not an observed historical loss. No OP02 numerical closures, statistical calibration, human comprehension or native deployment is inferred.'}
def main():
 a=argparse.ArgumentParser();a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);p=a.parse_args();I=json.loads(p.input.read_text());R=receive(I);R['inputs_sha256']=hashlib.sha256(p.input.read_bytes()).hexdigest();R['instrument_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();p.output.write_text(json.dumps(R,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'checks':len(R['checks']),'all_checks_pass':all(R['checks'].values())}))
if __name__=='__main__':main()
