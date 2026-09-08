from pathlib import Path
import sys,json,time,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import pandas as pd,numpy as np
from storage_exact import robust_summary_lower
from storage_block import delivery_lp
from telemetry_bounds import spill_bounds
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
d=pd.read_parquet(ROOT/'datasets/smarteole_power_1min.parquet')

def dispatch(x,q,power,energy,dt,eta=.95):
    b=np.minimum(x,q)*dt
    c=eta*np.minimum(np.maximum(x-q,0),power)*dt
    demand=np.minimum(np.maximum(q-x,0),power)*dt/eta
    state=0.;served=0.
    for ch,dm in zip(c,demand):
        state=min(energy,state+ch);withdraw=min(state,dm)
        state-=withdraw;served+=withdraw
    return float(b.sum()+eta*served)

rows=[];checks=[];qcs=[]
for threshold in [30,54]:
    series={}
    for unit in range(1,8):
        p=d[f'active_power_{unit}_avg']/2050;n=d[f'active_power_{unit}_count']
        valid=np.isfinite(p)&(p>=0)&(n>=threshold)&~d.time.duplicated(keep=False)&(d.time.dt.second==0)
        f=pd.DataFrame({'t':d.time,'p':p,'valid':valid});f['h']=f.t.dt.floor('h')
        g=f.groupby('h').agg(n=('p','size'),v=('valid','sum'),u=('t','nunique'))
        good=g.index[(g.n==60)&(g.v==60)&(g.u==60)]
        series[str(unit)]=f[f.h.isin(good)].set_index('t').p.sort_index()
    series['farm']=pd.concat(series.values(),axis=1,join='inner').mean(axis=1)
    for unit,s in series.items():
        X=s.to_numpy().reshape(-1,60);hours=s.index[::60]
        runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(hours.as_unit('ns').asi8)!=3600*10**9)+1)
        runs=[r for r in runs if len(r)]
        qcs.append({'unit':unit,'count_threshold':threshold,'hours':len(X),'runs':len(runs),'longest_run_hours':max(map(len,runs),default=0)})
        (OUT/'smarteole_main_qc.json').write_text(json.dumps(qcs,indent=2))
        if not len(X):continue
        m,a,b=X.mean(1),X.min(1),X.max(1);counts=np.full(len(m),60)
        audit=next((r[:24] for r in runs if len(r)>=24),max(runs,key=len)[:24])
        for q,power,energy in itertools.product([.25,.5,.75],[.25,.5],[.25,.5,1.]):
            t=time.perf_counter();lower=upper=fine=0.
            for r in runs:
                lower+=robust_summary_lower(m[r],a[r],b[r],counts[r],q,power,energy)
                upper+=dispatch(m[r],q,power,energy,1.)
                fine+=dispatch(X[r].ravel(),q,power,energy,1/60)
            splo,sphi=spill_bounds(m,a,b,q,60);no_lo=float((m-sphi).sum());no_hi=float((m-splo).sum())
            _,dev=spill_bounds(m,a,b,m,60)
            no_fine=float(np.minimum(X,q).sum()/60);gain=fine-no_fine
            gain_lo=max(0.,lower-no_hi);gain_hi=upper-no_lo;tol=1e-7*max(1,abs(fine))
            lp=delivery_lp(X[audit].ravel(),q,power,energy,dt=1/60)
            direct=dispatch(X[audit].ravel(),q,power,energy,1/60);lp_error=abs(lp-direct)
            contains=lower<=fine+tol and fine<=upper+tol and gain_lo<=gain+tol and gain<=gain_hi+tol
            row={'unit':unit,'count_threshold':threshold,'cap':q,'power':power,'energy':energy,'eta':.95,'algorithm':'exact','hours':len(X),'runs':len(runs),'fine_delivery':fine,'lower':lower,'upper':upper,'width':upper-lower,'delivery_relative_width':(upper-lower)/fine if fine else None,'no_storage_delivery':no_fine,'storage_gain':gain,'gain_lower':gain_lo,'gain_upper':gain_hi,'gain_relative_width':(gain_hi-gain_lo)/gain if gain>tol else None,'reset_lower':no_lo,'generic_lower':max(no_lo,upper-float(dev.sum())),'contains':contains,'lp_error':lp_error,'seconds':time.perf_counter()-t}
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'smarteole_main_validation.csv',index=False)
            print(json.dumps({k:row[k] for k in ['unit','count_threshold','cap','power','energy','hours','delivery_relative_width','gain_relative_width','contains','lp_error']}),flush=True)
            if not contains or lp_error>1e-7*max(1,abs(lp)):raise RuntimeError('Validation failure, retained outputs')
print('COMPLETED',len(rows),'scenarios',flush=True)
