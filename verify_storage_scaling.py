"""Synthetic scope checks; these are not empirical wind-farm observations."""
from pathlib import Path
import sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_summary_fast import robust_summary_lower
from storage_block import delivery_lp,optimistic_delivery_lp
rng=np.random.default_rng(735008);rows=[]
for count in [6,60,600]:
    for case in range(10):
        X=rng.uniform(0,1.2,(3,count));cap=rng.uniform(.2,.8);power=rng.uniform(.1,.8);energy=rng.uniform(.1,1);eta=.95
        t=time.perf_counter();lo=robust_summary_lower(X.mean(1),X.min(1),X.max(1),count,cap,power,energy,eta);elapsed=time.perf_counter()-t
        fine=delivery_lp(X.reshape(-1),cap,power,energy,eta,dt=1/count)
        hi=optimistic_delivery_lp(X,cap,power,energy,eta,dt=1/count)
        coarse=delivery_lp(X.mean(1),cap,power,energy,eta,dt=1)
        assert lo<=fine+1e-8 and fine<=hi+1e-8
        assert abs(hi-coarse)<1e-8
        rows.append({'count':count,'case':case,'lower':lo,'fine':fine,'upper':hi,
                     'coarse_upper_error':abs(hi-coarse),'summary_seconds':elapsed})
out={'status':'PASS','cases':len(rows),'scope':'Synthetic 3-hour series, n=6/60/600; not field validation',
     'max_coarse_upper_error':max(r['coarse_upper_error'] for r in rows),'results':rows}
Path(__file__).with_name('results').joinpath('storage_scaling_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='results'}))
