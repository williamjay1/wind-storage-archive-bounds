from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from storage_adverse_witness import lower_and_witness
from telemetry_bounds import spill_bounds
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
d=pd.read_parquet(ROOT/'datasets/smarteole_power_1min.parquet')
series={}
for unit in range(1,8):
    p=d[f'active_power_{unit}_avg']/2050;n=d[f'active_power_{unit}_count']
    valid=np.isfinite(p)&(p>=0)&(n>=30)&~d.time.duplicated(keep=False)&(d.time.dt.second==0)
    f=pd.DataFrame({'t':d.time,'p':p,'valid':valid});f['h']=f.t.dt.floor('h')
    g=f.groupby('h').agg(n=('p','size'),v=('valid','sum'),u=('t','nunique'))
    good=g.index[(g.n==60)&(g.v==60)&(g.u==60)]
    series[str(unit)]=f[f.h.isin(good)].set_index('t').p.sort_index()
series['farm']=pd.concat(series.values(),axis=1,join='inner').mean(axis=1)

def dispatch(x,energy,dt):
    s=0.;served=0.;q=.5;P=.5;eta=.95
    c=np.minimum(np.maximum(x-q,0),P)*eta*dt
    dm=np.minimum(np.maximum(q-x,0),P)*dt/eta
    for ch,de in zip(c,dm):
        s=min(energy,s+ch);z=min(s,de);s-=z;served+=z
    return float(np.minimum(x,q).sum()*dt+eta*served)

rows=[]
for unit,s in series.items():
    for minutes in [10,30,60]:
        X=s.to_numpy().reshape(-1,minutes);t=s.index[::minutes];duration=minutes/60
        runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(t.as_unit('ns').asi8)!=minutes*60*10**9)+1)
        m,a,b=X.mean(1),X.min(1),X.max(1);n=np.full(len(m),minutes)
        for E in [.25,.5,1.]:
            start=time.perf_counter();lo=witness=upper=fine=0.
            for r in runs:
                z=lower_and_witness(m[r],a[r],b[r],n[r],.5,.5,E,duration=duration)
                lo+=z['lower'];witness+=z['compatible_witness']
                upper+=dispatch(m[r],E,duration);fine+=dispatch(X[r].ravel(),E,1/60)
            splo,sphi=spill_bounds(m,a,b,.5,minutes)
            no_lo=float((m-sphi).sum()*duration);no_hi=float((m-splo).sum()*duration)
            no_fine=float(np.minimum(X,.5).sum()/60);gain=fine-no_fine
            gain_lo=max(0.,lo-no_hi);gain_hi=upper-no_lo
            tol=1e-7*max(1,abs(fine));assert lo<=fine+tol and fine<=upper+tol and lo<=witness+tol
            row={'unit':unit,'archive_minutes':minutes,'energy':E,'cap':.5,'power':.5,'grid':257,'hours':len(s)/60,'runs':len(runs),'fine_delivery':fine,'lower':lo,'worst_compatible_witness':witness,'computational_gap':witness-lo,'upper':upper,'delivery_relative_width':(upper-lo)/fine,'storage_gain':gain,'gain_lower':gain_lo,'gain_upper':gain_hi,'gain_relative_width':(gain_hi-gain_lo)/gain if gain>tol else None,'seconds':time.perf_counter()-start}
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'smarteole_resolution_validation.csv',index=False)
            print(json.dumps({k:row[k] for k in ['unit','archive_minutes','energy','delivery_relative_width','gain_relative_width','computational_gap']}),flush=True)
print('COMPLETED',len(rows),'resolution cases',flush=True)
