from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_adverse_witness import lower_and_witness
from storage_summary_fast import robust_summary_lower
from storage_block import delivery_lp
rng=np.random.default_rng(7291);errors=[]
for j in range(60):
    n=int(rng.choice([6,10,60]));X=rng.uniform(0,1,(3,n));q,p,E=rng.uniform(.1,.9,3)
    m,a,b=X.mean(1),X.min(1),X.max(1);counts=np.full(3,n)
    z=lower_and_witness(m,a,b,counts,q,p,E,grid_size=65)
    assert abs(z['lower']-robust_summary_lower(m,a,b,counts,q,p,E,grid_size=65))<1e-9
    profiles=[]
    for mi,ai,bi,order in zip(m,a,b,z['orders']):
        w=n*(mi-ai)/(bi-ai);k=min(int(np.floor(w)),n-1);rho=w-k
        x=np.r_[np.full(k,bi),ai+rho*(bi-ai),np.full(n-k-1,ai)]
        x=np.sort(x)
        if order=='CD':x=x[::-1]
        assert abs(x.mean()-mi)<1e-10 and abs(x.min()-ai)<1e-10 and abs(x.max()-bi)<1e-10
        profiles.extend(x)
    value=delivery_lp(np.array(profiles),q,p,E,dt=1/n)
    error=abs(value-z['compatible_witness']);assert error<1e-7
    errors.append(error)
out={'cases':len(errors),'max_witness_lp_error':max(errors),'status':'PASS','description':'Explicit compatible fine trajectory, independent LP, and original DP comparison'}
(Path(__file__).parent/'results/storage_witness_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
