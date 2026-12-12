#!/usr/bin/env python3
"""Further identical-native-carrier receiving, with no arbitrary re-encoding."""
import argparse,hashlib,json
from pathlib import Path

def evaluate(j):
 occ=j['C04']['occurrences'];rows={o:{'Approved':x['role']=='approved'} for o,x in occ.items()}
 # These are complete fixed rows. Their admissible completion family is a
 # singleton; no unobserved object, attribute, or oracle answer is fabricated.
 implication=all(r['Approved'] for r in rows.values())
 occurrence={'context':rows,'candidate':{'premise':[],'conclusion':['Approved']},
  'admissible_completion_count':1,'necessary_true':implication,'possible_true':implication,
  'known_refutation_rows':[o for o,r in rows.items() if not r['Approved']],
  'scope':'Exactly the supplied two-object context and fixed role meaning; a known false row prevents this implication in any compatible completion retaining that row.'}
 c=j['C05_results'];original=c['original'];rejoin=c['rejoin']
 valid=lambda rel:all(out=='PASS' for _,condition,out in rel if condition=='dry')
 joined={'candidate':'Dry implies PASS','original_complete_context':original,'proposed_rejoined_context':rejoin,
  'original_single_completion':{'necessary_true':valid(original),'possible_true':valid(original)},
  'rejoin_single_completion':{'necessary_true':valid(rejoin),'possible_true':valid(rejoin)},
  'inadmissible_as_original_observed_rows':c['spurious'],
  'operation':'Keep known observation identity and condition/outcome association. Do not admit the spurious rejoin rows as observed counterexamples in the original context. If assessing the explicitly changed reconstructed context, disclose its different answers.',
  'scope':'The two finite declared contexts; no corpus-wide or physical completeness inference.'}
 plans=j['C06_results']['plans'];witnesses=[]
 for p in plans:
  equation=p['root_latency']==max(10,p['local_latency'])+1
  if equation and p['preserves_required_role_answer']:witnesses.append(p)
 joint={'candidate_assignments':plans,'constraint_equation':'root_latency = max(10, local_latency) + 1',
  'source_criterion':'preserves_required_role_answer = true','joint_witnesses':witnesses,
  'rejected_ids':[p['id'] for p in plans if p not in witnesses],
  'same_root_latency':[p['root_latency'] for p in witnesses],
  'scope':'One partial semantic criterion combined with the already supplied root-composition equation on the same three plan assignments; no invented latency threshold or universal multi-requirement solution.'}
 code=j['C08_results'];q={o:r['Approved'] for o,r in rows.items()}
 competency={'question':'Approved(occurrence)','fixed_expected_answers':q,
  'original_codebook_answers':code['original_decoded_approval_answers'],
  'altered_codebook_answers':code['altered_decoded_approval_answers'],
  'original_matches':code['original_decoded_approval_answers']==q,
  'altered_mismatches':[o for o in q if code['altered_decoded_approval_answers'][o]!=q[o]],
  'missing_codebook':code['missing_decoder_status'],
  'scope':'Actual C04 role/occurrence competency question with C08 interpretation resources; no new predicate, learned ontology or external approval event.'}
 database={'source':'CMP-01 actual S12-C04 collision/fidelity result','query':'Approved(occurrence)',
  'content_only_query_witness':j['C04_results']['content_only_losses'],
  'content_role_query_witness':j['C04_results']['content_role_losses'],
  'consequence':'A scalar answer obtained only from the shared content cannot equal both declared approval answers; the role-preserving candidate answers the exact question on the two identities.',
  'scope':'Query-denotation/rewrite restriction for this exact finite scalar question, not all-query database equivalence.'}
 assert not implication and occurrence['known_refutation_rows']==['draft-event']
 assert valid(original) and not valid(rejoin)
 assert [p['id'] for p in witnesses]==['original-tagged','faster-tagged']
 assert competency['original_matches'] and len(competency['altered_mismatches'])==2
 return {'occurrence_to_FCA03':occurrence,'context_join_to_FCA03':joined,'semantic_constraint_to_CMP04':joint,
         'codebook_to_ONT03':competency,'CMP01_to_DB04':database}
def main():
 a=argparse.ArgumentParser();a.add_argument('--inputs',type=Path,required=True);a.add_argument('--out',type=Path,required=True);p=a.parse_args()
 out={'schema':'IMKE-S-v3-additional-native-receiving-1','operations':evaluate(json.loads(p.inputs.read_text())),
      'input_sha256':hashlib.sha256(p.inputs.read_bytes()).hexdigest(),'instrument_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'role':'Bounded author scientific receiving; not independent acceptance'}
 p.out.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print('Five bounded additional native receiving operations verified')
if __name__=='__main__':main()
