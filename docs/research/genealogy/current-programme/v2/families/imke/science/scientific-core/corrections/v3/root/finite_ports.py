#!/usr/bin/env python3
"""Bounded receiving of existing literal representations, without native reruns.

The source role and its independently supplied arguments remain separate. This
instrument does not select scientific relationship statuses. It executes four
different receiving questions on an explicitly admitted finite carrier.
"""
import argparse,hashlib,json
from pathlib import Path

def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def receive(t):
 H=t['carrier'];p=t['projection'];q=t['question']
 assert H and all(str(x) in p and str(x) in q for x in H)
 packets={};collisions=[]
 for x in H:
  z=enc(p[str(x)]);packets.setdefault(z,[]).append(x)
 for xs in packets.values():
  for i,x in enumerate(xs):
   for y in xs[i+1:]:
    if q[str(x)]!=q[str(y)]:collisions.append([x,y])
 literal_decoder=t['decoder_on_image']
 if literal_decoder is not None:
  decoder={enc(d['representation']):d['answer'] for d in literal_decoder}
  assert set(decoder)==set(packets)
  # The receiving interpreter has only the supplied representation and actual
  # decoder. It does not receive H, q, or a hidden source-row identifier.
  received={str(x):decoder[enc(p[str(x)])] for x in H}
  exact=all(received[str(x)]==q[str(x)] for x in H)
  assert exact and not collisions
  route={'status':'EXACT_ON_DECLARED_IMAGE','received_answers':received,
         'decoder_rows':len(literal_decoder),'decoder':literal_decoder,
         'source_reopening_needed_for_these_answers':False}
 else:
  assert collisions
  # Ambiguity is computed from actual distinct intended answers, not from the
  # absence of a hand-authored contract or decoder field alone.
  possible={z:list({enc(q[str(x)]):q[str(x)] for x in xs}.values()) for z,xs in packets.items()}
  route={'status':'REPRESENTATION_INSUFFICIENT_FOR_THIS_QUESTION',
         'actual_collision_witnesses':collisions,'answers_by_representation':possible,
         'exact_representation_only_decoder_exists':False}
 return {
  'native_table_locator':t['source_path']+'#'+t['pointer'],
  'native_table_file_sha256':t['source_sha256'],
  'decoder_origination':'The literal decoder_on_image is the v2 S materialization in corrections/qf01/operand-inventory.json. The native locator above binds H/pi/q; it does not assert that every native parent table already contained this decoder field.',
  'literal_input':{'H':H,'pi':p,'q':q},
  'DB04_query_receiving':{
   'semantics':'Finite extensional function q on the exact named H; pi is the supplied candidate access representation. Values are not silently converted to counts, posteriors, actions or physical facts.',
   'reference_answers':q,'candidate_reduced_query':route,
   'changed_consequence':'An exact reduced answer is admissible only where the supplied semantics yields the reference answer. A collision exposes a particular wrong or unresolved answer, not a generic missing-query assertion.'},
  'AR07_transformation_receiving':{
   'transformation':p,'independently_named_protected_property':q,
   'property_faithful_on_declared_domain':not collisions,'lost_property_pairs':collisions,
   'consequence':'The actual representation transformation is assessed for the supplied protected question. Failure does not establish loss for every objective; success does not establish byte identity or universal preservation.'},
  'AR06_interpretation_receiving':route,
  'CI02_bounded_packet_receiving':{
   **route,'receiver':'The finite interpreter defined in receive(), supplied only pi(x) and the literal decoder when one is provided.',
   'scope':'Executed finite model of interpretive recovery or exact collision rejection; no human-community usability, target software deployment, or empirical cost result.'},
  'resource_account':{'source_rows':len(H),'representation_classes':len(packets),
   'decoder_rows':len(literal_decoder) if literal_decoder is not None else 0,
   'direct_alternative':'Use the already supplied full H/q table or the original native evaluator. A stored decoder can cost as much as that table; no saving is inferred.',
   'unmeasured':['dictionary preparation','interpretation and access','maintenance after changing q/H/pi','checking and correction','receiver training or software integration']}}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 j=json.loads(a.inputs.read_text());out={}
 for r in j['producers']:
  out[r['source']]={'native_source_role':r['source_operation'],'native_source_product':r['actual_source_output'],
   'interpretation_map':r['native_map'],'other_arguments_remain_independent':r['independent_premises'],
   'received_tables':[receive(t) for t in r['finite_receivings']]}
 result={'schema':'IMKE-S-v3-finite-port-receiving-1','role':'Author bounded scientific construction, not independent acceptance',
   'inputs_sha256':hashlib.sha256(a.inputs.read_bytes()).hexdigest(),
   'instrument_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sources':out,
   'limits':['A source supplies its named partial role; the accompanying native table supplies the other explicit premises. A shared case is not a second observation.',
             'The interpreter demonstrates only these finite packets and declared question meanings. It does not establish an intended external interpretation, empirical reliability, general computability, net benefit or adoption.',
             'Scientific statuses are separately reasoned in ROOT-DIRECTIONAL-DISPOSITIONS.json; this program has no missing-positive fallback.']}
 a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
 print(json.dumps({'sources':len(out),'table_occurrences':sum(len(v['received_tables']) for v in out.values())}))
if __name__=='__main__':main()
