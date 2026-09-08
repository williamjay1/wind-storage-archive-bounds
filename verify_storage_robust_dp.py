from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_robust_dp import robust_lower,vertices,step
rng=np.random.default_rng(836901);gaps=[]
for case in range(30):
    X=rng.uniform(0,1.2,(2,6));cap=rng.uniform(.2,.8);power=rng.uniform(.1,.8);energy=rng.uniform(.1,1);eta=.95
    a,b=vertices(X[0]),vertices(X[1])
    allx=np.concatenate([np.repeat(a,len(b),axis=0),np.tile(b,(len(a),1))],axis=1)
    r,_=step(allx,0,cap,power,energy,eta)
    exact=float(r.min());lower,_=robust_lower(X,cap,power,energy,eta,129)
    assert lower<=exact+1e-9,(case,lower,exact)
    gaps.append(exact-lower)
out={'status':'PASS','two_block_cases':len(gaps),'max_lower_bound_gap':max(gaps),
     'reference':'Exhaustive Cartesian product of both blocks vertex trajectories; greedy independently checked against LP elsewhere',
     'scope':'Development numerical verification, not a novelty or final theoretical audit'}
Path(__file__).with_name('results').joinpath('storage_dp_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
