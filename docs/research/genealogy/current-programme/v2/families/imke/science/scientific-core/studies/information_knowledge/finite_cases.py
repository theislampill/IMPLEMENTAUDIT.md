"""S author constructions on declared finite carriers; no participant or native study."""
from fractions import Fraction as F
import itertools,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def rate(rows,method):return F(sum(r[method] for r in rows),len(rows))

def evaluation_selection():
    # Nine ordinary episodes favor A; three boundary episodes defeat A.
    # Each method's outcomes are supplied for exactly the same episode.
    rows=[dict(episode=f'e{i:02}',condition='ordinary',A=1,B=int(i<=7)) for i in range(1,10)]
    rows += [dict(episode=f'e{i:02}',condition='boundary',A=0,B=1) for i in range(10,13)]
    full={m:rate(rows,m) for m in 'AB'}
    selected=[r for r in rows if r['A']]
    success_only={m:rate(selected,m) for m in 'AB'}
    # Each ordinary episode has two descriptions of the same event, with the same outcomes.
    occurrences=[dict(r,description='d1') for r in rows]+[dict(r,description='d2') for r in selected]
    occurrence_rates={m:rate(occurrences,m) for m in 'AB'}
    dedup={r['episode']:{k:v for k,v in r.items() if k!='description'} for r in occurrences}
    dedup_rates={m:rate(list(dedup.values()),m) for m in 'AB'}
    # Identity keys are not globally necessary: known inverse description multiplicity
    # can recover the same episode measure without grouping by the episode field.
    weights=[F(1,2) if r['condition']=='ordinary' else F(1) for r in occurrences]
    weighted_rates={m:sum(w*r[m] for w,r in zip(weights,occurrences))/sum(weights) for m in 'AB'}
    # Missing outcomes can take every binary pair; knowing the omitted count alone cannot identify order.
    completions=[]
    for values in itertools.product([0,1],repeat=6):
        missing=[dict(episode=f'u{i}',A=values[2*i],B=values[2*i+1]) for i in range(3)]
        a,b=rate(selected+missing,'A'),rate(selected+missing,'B')
        completions.append({'A':str(a),'B':str(b),'order':'A>B' if a>b else 'B>A' if b>a else 'tie'})
    intervals={m:[F(sum(r[m] for r in selected),12),F(sum(r[m] for r in selected)+3,12)] for m in 'AB'}
    # Identity repair requires known equality of episode identity, not deduplication by outcome value.
    value_dedup={(r['A'],r['B']):r for r in rows}
    value_rates={m:rate(list(value_dedup.values()),m) for m in 'AB'}
    assert full['B']>full['A'] and success_only['A']>success_only['B']
    assert occurrence_rates['A']>occurrence_rates['B'] and dedup_rates==full
    assert weighted_rates==full
    assert {c['order'] for c in completions}=={'A>B','B>A','tie'}
    assert value_rates!=full
    return {'id':'S-IK-X01','carrier':'12 stipulated common episodes; no participant sample','full_rows':rows,
      'complete_episode_rates':full,'success_selected_rates':success_only,'description_occurrence_rates':occurrence_rates,
      'episode_identity_reconstruction_rates':dedup_rates,'known_missing_count_intervals':intervals,
      'known_multiplicity_weighting_rates':weighted_rates,
      'identity_necessity_limit':'Explicit episode keys are not globally necessary. Known correct inverse description multiplicities yield the same measure; obtaining those weights is an independent premise.',
      'possible_orders_without_missing_outcomes':sorted({c['order'] for c in completions}),
      'completion_count':len(completions),'outcome_value_dedup_rates':value_rates,
      'full_scan_visits':len(rows),'selective_reopening_new_episode_visits':3,
      'scope':'Rates are exact descriptive proportions for authored rows, not calibrated deployment success probabilities, causal effects, or 12 independent empirical observations.',
      'cost_limit':'3 new episode reads versus a 12-row full scan omits preparation, completeness ascertainment, deduplication, retrieval and checking costs; no all-in saving claimed.'}

def changed_question_refinement():
    # Original domain: two binary outcome distinctions and an irrelevant catalog color.
    histories=[dict(id=f'h{a}{b}{c}',historical=a,exception=b,catalog=c) for a,b,c in itertools.product([0,1],repeat=3)]
    project=lambda h:(h['historical'],)
    old_question=lambda h:h['historical']
    new_question=lambda h:(h['historical']==1 and h['exception']==0)
    def determined(proj,query):
        return all(proj(x)!=proj(y) or query(x)==query(y) for x in histories for y in histories)
    old=determined(project,old_question);new=determined(project,new_question)
    selective=determined(lambda h:(h['historical'],h['exception']),new_question)
    irrelevant=determined(lambda h:(h['historical'],h['catalog']),new_question)
    # A conditionally narrow current task needs no exception field when historical=0.
    fibers={v:[h for h in histories if project(h)==(v,)] for v in [0,1]}
    needed={str(v):len({new_question(h) for h in rows})>1 for v,rows in fibers.items()}
    # Reopening restores a stored answer, it does not discover whether the original report was true.
    collision=next((x,y) for x in histories for y in histories if project(x)==project(y) and new_question(x)!=new_question(y))
    assert old and not new and selective and not irrelevant
    assert needed=={'0':False,'1':True}
    return {'id':'S-IK-X02','carrier':histories,'old_projection_determines_old_question':old,
     'old_projection_determines_new_question':new,'selected_exception_refinement_determines_new_question':selective,
     'arbitrary_catalog_refinement_determines_new_question':irrelevant,'fiber_reopening_required':needed,
     'collision':collision,'exact_state_recovery_after_refinement':False,
     'scope':'Declared finite report histories; new question asks what the record supports, not whether its claims hold in the world. Decoder and field meaning supplied. No receiver performance or automatic discovery of the relevant question is measured.',
     'countercase':'If the source exception field was never captured, a plausible generated replacement does not recover it. If a receiver cannot interpret the exception, information sufficiency does not establish usable recovery.',
     'alternative':'Read all three fields directly, or retain the exception originally when the future question is already known. A short conditional note suffices.'}

def as_json(o):
    if isinstance(o,F):return str(o)
    raise TypeError(type(o).__name__)

if __name__=='__main__':
    results={'schema':'S-IK-finite-author-evidence-v1','python':sys.version.split()[0],
      'program_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'evidence_kind':'EXECUTED_STIPULATED_FINITE_CONSTRUCTIONS','independent_scientific_review':False,
      'cases':[evaluation_selection(),changed_question_refinement()]}
    target=ROOT/'finite-results.json';target.write_text(json.dumps(results,indent=2,default=as_json)+'\n')
    print(json.dumps({'cases':len(results['cases']),'result':'ASSERTIONS_PASS','output':str(target),'no_empirical_or_native_execution':True}))
