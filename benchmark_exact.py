from pathlib import Path
import runtime_compat
import numpy as np,pandas as pd,time,json,platform
from storage_exact import exact_summary
from storage_summary_fast import robust_summary_lower
rng=np.random.default_rng(5520909);rows=[]
for n in [6,60,600]:
 for H in [24,168,8760]:
  # Summary construction outside measured scope for both methods.
  X=rng.uniform(0,1.3,(H,n));m=X.mean(1);a=X.min(1);b=X.max(1);counts=np.full(H,n)
  for G in [0,257,1025]:
   times=[]
   for rep in range(4):
    t=time.perf_counter()
    value=exact_summary(m,a,b,counts,.5,.5,.5)['lower'] if G==0 else robust_summary_lower(m,a,b,counts,.5,.5,.5,grid_size=G)
    elapsed=time.perf_counter()-t
    if rep:times.append(elapsed)
   rows.append(dict(count=n,blocks=H,grid=G,value=value,seconds_median=float(np.median(times)),seconds_min=min(times),seconds_max=max(times)))
  print(n,H,flush=True)
p=Path(__file__).parent/'results';d=pd.DataFrame(rows);d.to_csv(p/'exact_benchmark.csv',index=False)
base=d[d.grid==0].rename(columns={'value':'exact','seconds_median':'exact_seconds'})[['count','blocks','exact','exact_seconds']]
c=d[d.grid!=0].merge(base,on=['count','blocks']);c['gap']=c.exact-c.value;c['speedup']=c.seconds_median/c.exact_seconds
assert (c.gap>=-1e-8).all();c.to_csv(p/'exact_benchmark_comparison.csv',index=False)
(p/'exact_benchmark_environment.json').write_text(json.dumps(dict(python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),repeats=3,warmup=1,scope='summary to value; summary extraction and file IO excluded'),indent=2))
print(c.to_string(index=False))
