from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_summary_fast import robust_summary_lower
from storage_robust_dp import robust_lower
rng=np.random.default_rng(184069);errors=[]
for case in range(200):
    X=rng.uniform(0,1.2,(rng.integers(1,8),6));cap=rng.uniform(.1,1);power=rng.uniform(.01,1);energy=rng.uniform(.01,2);eta=rng.uniform(.7,1)
    slow,_=robust_lower(X,cap,power,energy,eta,65)
    fast=robust_summary_lower(X.mean(1),X.min(1),X.max(1),6,cap,power,energy,eta,65)
    errors.append(abs(slow-fast))
assert max(errors)<1e-8
out={'status':'PASS','cases':len(errors),'max_error':max(errors),'reference':'Original exhaustive six-record vertex DP using identical state grids'}
Path(__file__).with_name('results').joinpath('storage_fast_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
