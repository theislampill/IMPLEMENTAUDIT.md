"""Constructed output/context discriminators, not source-algorithm replication."""
import json
from pathlib import Path
def run():
    posterior={('a',):0.6,('b',):0.4}
    marginals={c:sum(p for h,p in posterior.items() if c in h) for c in ['a','b']}
    proposed=tuple(sorted(marginals))
    first={'id':'DIA-SCASE-01','kind':'executed_author_constructed','joint_posterior':[{ 'faults':list(k),'probability':v} for k,v in posterior.items()], 'component_marginals':marginals,'top_two_components':list(proposed),'probability_of_top_two_joint':posterior.get(proposed,0),'claim':'Positive component marginals do not imply their joint set is supported.','ceiling':'Stipulated finite distribution, not the IEEE estimator or its calibration.'}
    models={'v1':{'a':1,'b':0},'v2':{'a':0,'b':1}}
    observed=1
    answers={v:sorted(h for h,y in m.items() if y==observed) for v,m in models.items()}
    second={'id':'DIA-SCASE-02','kind':'executed_author_constructed','observation':observed,'models':models,'diagnoses_by_model':answers,'observation_only_key_equal':True,'results_equal':answers['v1']==answers['v2'],'versioned_keys_equal':('v1',observed)==('v2',observed),'claim':'The observation alone is an insufficient cache key across this model change; model version distinguishes the cases.','ceiling':'Finite necessary-context witness, not validation of the published cache or a general sufficient cache schema.'}
    assert marginals=={'a':0.6,'b':0.4} and first['probability_of_top_two_joint']==0
    assert not second['results_equal'] and not second['versioned_keys_equal']
    return [first,second]
if __name__=='__main__':
    out=Path(__file__).with_name('probe-results.json');out.write_text(json.dumps(run(),indent=2)+'\n');print('Two constructed discriminators passed.')
