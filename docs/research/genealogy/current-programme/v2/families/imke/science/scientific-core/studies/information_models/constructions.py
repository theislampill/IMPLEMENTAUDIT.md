"""S author constructions on explicit finite data, not inherited experiment replay.

Run: python constructions.py
No network, external system, model inference, or production operation is used.
Outputs are calculated from operands; no expected-result file is consulted.
"""
from __future__ import annotations
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def powerset(xs):
    return [set(c) for k in range(len(xs)+1) for c in combinations(xs,k)]


def implications(rows, premise, conclusion):
    """Complete rows only. None is handled by explicit completion elsewhere."""
    return all(not all(r[a] for a in premise) or all(r[a] for a in conclusion) for r in rows)


def fiber_losses(states, project, query):
    return [[x,y] for x,y in combinations(states,2) if project(x)==project(y) and query(x)!=query(y)]


def main():
    inp=json.loads((ROOT/'construction-inputs.json').read_text())
    cases={}
    records=inp['C01']['records']
    current=[r for r in records if r['version']==2]
    known=[r for r in current if r['reversible'] is not None]
    top2=records[:2]
    late_filter=[r for r in top2 if r['version']==2]
    refill=current[:2]
    witnesses=[r for r in known if r['snapshot'] and not r['reversible']]
    cases['S12-C01']={
        'question':'Every current represented snapshot is reversible?',
        'ranked_ids':[r['id'] for r in records],
        'truncate_then_qualify':[r['id'] for r in late_filter],
        'qualify_with_refill':[r['id'] for r in refill],
        'refill_sample_implication':implications(refill,['snapshot'],['reversible']),
        'complete_known_current_implication':implications(known,['snapshot'],['reversible']),
        'explicit_counterexample_query':[r['id'] for r in witnesses],
        'row_visits_direct_scan':len(current),
        'claim':'A context-qualified top-k set can still miss a decisive counterexample. The named implication supplies the target predicate for one direct counterexample scan. A discovered counterexample refutes the universal at this declared modeled scope; a no-hit open-corpus search would not confirm it.'}

    incomplete=[r for r in current if r['id']!='r3']
    completion_results=[]
    for value in (False,True):
        completed=[dict(r,reversible=value) if r['reversible'] is None else dict(r) for r in incomplete]
        completion_results.append({'unknown_reversible':value,'implication':implications(completed,['snapshot'],['reversible'])})
    cases['S12-C02']={
        'question':'Same implication after the explicit refutation record is unavailable; r5 remains unknown',
        'explicit_negative_witnesses':[r['id'] for r in incomplete if r['snapshot'] and r['reversible'] is False],
        'completion_results':completion_results,
        'necessary':all(x['implication'] for x in completion_results),
        'possible':any(x['implication'] for x in completion_results),
        'claim':'No known-negative witness does not establish the implication. Missing incidence and missing source have different origins and both remain explicit. Completion enumeration is a cheap sufficient comparison here.'}

    # Root b is one conjunction-valued assertion, represented by two copied records.
    # Enumerate propositional valuations to derive conflicts rather than stipulate them.
    roots={'a','b','c'}
    valuations=[{'P':p,'Q':q} for p,q in product((False,True),repeat=2)]
    truth={r:[] for r in roots}
    for v in valuations:
        truth['a'].append(v['P'])
        truth['b'].append(not v['P'] and not v['Q'])
        truth['c'].append(v['Q'])
    consistent=lambda chosen:any(all(truth[r][i] for r in chosen) for i in range(len(valuations)))
    inconsistent=[s for s in powerset(sorted(roots)) if not consistent(s)]
    conflicts=[s for s in inconsistent if not any(t<s for t in inconsistent)]
    hitting=[h for h in powerset(sorted(roots)) if all(h&c for c in conflicts)]
    minimal=[h for h in hitting if not any(g<h for g in hitting)]
    partial_hitting=[h for h in powerset(sorted(roots)) if h&conflicts[0]]
    surviving_not_repairs=[h for h in partial_hitting if not all(h&c for c in conflicts)]
    records_root=inp['C03']['record_roots']
    interpretations=[]
    for removal in sorted(minimal,key=lambda x:(len(x),sorted(x))):
        usable=[r for r,root in records_root.items() if root not in removal]
        interpretations.append({'disabled_assertion_roots':sorted(removal),'usable_record_ids':usable,'archival_record_ids_retained':list(records_root)})
    cases['S12-C03']={
        'root_formulas':{'a':'P','b':'not P and not Q','c':'Q'},
        'valuations_examined':valuations,
        'root_conflicts':[sorted(c) for c in conflicts],
        'subset_minimal_root_repairs':[sorted(h) for h in sorted(minimal,key=lambda x:(len(x),sorted(x)))],
        'one_conflict_necessary_only_counterexamples':[sorted(h) for h in surviving_not_repairs],
        'repair_views':interpretations,
        'partial_conflict_frequency':{r:sum(r in c for c in conflicts[:1]) for r in sorted(roots)},
        'full_conflict_frequency':{r:sum(r in c for c in conflicts) for r in sorted(roots)},
        'claim':'A source-root map makes copied assertions one revisable evidential assumption. The conflict supplies a necessary hitting constraint; one conflict alone does not certify full repair. Disabling an assumption in a modeled current interpretation need not destroy the historical records. Formal repair does not identify the true external cause.'}

    occurrences=inp['C04']['occurrences']
    ids=list(occurrences)
    content=lambda x:occurrences[x]['content']
    role=lambda x:occurrences[x]['role']=='approved'
    tagged=lambda x:(occurrences[x]['content'],occurrences[x]['role'])
    def get(s):return (s[0],s[1])
    def put(v,s):return (v[0],v[1],s[2])
    states=list(product(['same text'],['draft','approved'],['note0','note1']))
    views=list(product(['same text'],['draft','approved']))
    law_checks={
        'get_put':all(put(get(s),s)==s for s in states),
        'put_get':all(get(put(v,s))==v for s in states for v in views),
        'put_put':all(put(v2,put(v1,s))==put(v2,s) for s in states for v1 in views for v2 in views)}
    cases['S12-C04']={
        'content_only_losses':fiber_losses(ids,content,role),
        'content_role_losses':fiber_losses(ids,tagged,role),
        'lens_laws':law_checks,
        'lawful_but_historically_unwarranted_edit':{'before':['same text','draft','note0'],'formal_after':put(('same text','approved'),('same text','draft','note0')),'new_approval_event_observed':False},
        'claim':'An exact content projection loses record-role distinctions needed by the declared question. A role-preserving representation restores them on this domain. Lens laws govern information/update behavior but do not create the historical event described by a role value.'}

    relation=[tuple(x) for x in inp['C05']['relation']]
    mc={(m,c) for m,c,o in relation}
    mo={(m,o) for m,c,o in relation}
    join={(m,c,o) for m,c in mc for n,o in mo if m==n}
    q=lambda r:any(c=='humid' and o=='PASS' for m,c,o in r)
    cases['S12-C05']={
        'original':sorted(relation),'decomposed_mc':sorted(mc),'decomposed_mo':sorted(mo),
        'rejoin':sorted(join),'spurious':sorted(join-set(relation)),
        'humid_pass_original':q(relation),'humid_pass_rejoin':q(join),
        'dry_outcome_closure_original':sorted(set.intersection(*[{o} for m,c,o in relation if c=='dry'])),
        'dry_outcome_closure_rejoin':sorted(set.intersection(*[{o} for m,c,o in join if c=='dry'])),
        'humid_diagnosis_observations_original':sorted({o for m,c,o in relation if c=='humid'}),
        'humid_diagnosis_observations_rejoin':sorted({o for m,c,o in join if c=='humid'}),
        'claim':'Dropping the condition–outcome association creates a spurious model witness. FCA incidence, ontology facts and diagnosis observations derived from that witness inherit the error. Retaining the original two-row relation is a sufficient cheap repair; a dependency theorem needs a warranted dependency, not one favored sample.'}

    plans=inp['C06']['plans']
    cases['S12-C06']={
        'plans':[dict(p,root_latency=max(10,p['local_latency'])+1) for p in plans],
        'feasible_ids':[p['id'] for p in plans if p['preserves_required_role_answer']],
        'all_local_improvements_strict_at_root':all(max(10,p['local_latency'])+1<max(10,q['local_latency'])+1 for p in plans for q in plans if p['local_latency']<q['local_latency']),
        'claim':'A cheaper local representation can be either a valid equal-root substitute or an invalid answer-changing substitute. Semantic substitutability is a separate feasibility condition. The max-path plateau remains; no optimizer speed or quality benefit is measured.'}

    p=Fraction(1,2); l1=Fraction(4,5); l0=Fraction(1,5)
    one=p*l1/(p*l1+(1-p)*l0)
    independent=p*l1*l1/(p*l1*l1+(1-p)*l0*l0)
    cases['S12-C07']={
        'prior':str(p),'likelihood_h1':str(l1),'likelihood_h0':str(l0),
        'one_root_posterior':str(one),'two_display_routes_same_root_posterior':str(one),
        'two_independent_equal_valued_observations_posterior':str(independent),
        'claim':'A provenance root changes a diagnostic likelihood combination: two copies of one observation are one event. The distinct independent-event result requires a separately warranted conditional-independence model. None of these stipulated numbers estimates real reliability.'}

    codes={'draft-event':0,'approval-event':1}
    original_decoder={0:'draft',1:'approved'}
    altered_decoder={0:'approved',1:'draft'}
    cases['S12-C08']={
        'codes':codes,
        'original_decoder':original_decoder,'altered_decoder':altered_decoder,
        'original_decoded_approval_answers':{x:original_decoder[codes[x]]=='approved' for x in ids},
        'altered_decoded_approval_answers':{x:altered_decoder[codes[x]]=='approved' for x in ids},
        'representation_fiber_losses':fiber_losses(ids,lambda x:codes[x],role),
        'missing_decoder_status':'UNKNOWN; retained codes do not select their historical interpretation',
        'claim':'The finite representation still determines the required question mathematically, but a different decoder reverses every approval answer. Determinacy, available interpretation and successful use are separate obligations; no loss theorem follows merely from omitting a field name.'}

    write_json(ROOT/'construction-results.json',{'status':'EXECUTED_AUTHOR_FINITE_CONSTRUCTIONS','input_sha256':hashlib.sha256((ROOT/'construction-inputs.json').read_bytes()).hexdigest(),'instrument_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'evidence_class':'constructed finite calculations, not empirical observations or independent review','cases':cases})
    print(json.dumps({k: {'claim':v['claim']} for k,v in cases.items()},indent=2))


if __name__=='__main__':main()
