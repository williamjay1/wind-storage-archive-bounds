from pathlib import Path
import sys,time,json,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from storage_exact import robust_summary_lower
from storage_block import block_delivery,delivery_lp
from telemetry_bounds import spill_bounds
ROOT=Path(__file__).resolve().parent
DATA=Path(__file__).resolve().parent/'datasets/kelmarsh'
OUT=ROOT/'results';OUT.mkdir(exist_ok=True)

def load(unit,year):
    d=pd.read_parquet(DATA/f'kelmarsh_{unit}_{year}.parquet',columns=['Date and time','Power (kW)'])
    ts=pd.to_datetime(d['Date and time'],utc=True,errors='coerce');p=pd.to_numeric(d['Power (kW)'],errors='coerce')/2050
    dup=ts.duplicated(keep=False);aligned=(ts.dt.minute%10==0)&(ts.dt.second==0)&(ts.dt.microsecond==0)
    valid=ts.notna()&np.isfinite(p)&(p>=0)&~dup&aligned
    f=pd.DataFrame({'t':ts,'p':p,'valid':valid});f['h']=f.t.dt.floor('h')
    groups=f.groupby('h').agg(n=('p','size'),valid=('valid','sum'),u=('t','nunique'))
    good=groups.index[(groups.n==6)&(groups.valid==6)&(groups.u==6)]
    f=f[f.h.isin(good)].sort_values('t')
    qc={'unit':unit,'year':year,'rows':len(d),'nonfinite_power':int((~np.isfinite(p)).sum()),'negative_power':int((p<0).sum()),'duplicate_rows':int(dup.sum()),'irregular_rows':int((~aligned).sum()),'eligible_hours':len(good),'excluded_rows':len(d)-len(f)}
    return f.set_index('t').p,qc

def matrix(series):
    h=series.index[::6];X=series.to_numpy().reshape(-1,6)
    runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(h.as_unit('ns').asi8)!=3600*10**9)+1)
    return X,[r for r in runs if len(r)]

rows=[];qcs=[];checks=[]
for year in [2016,2019]:
    units={}
    for unit in range(1,7):
        units[str(unit)],qc=load(unit,year);qcs.append(qc)
    farm=pd.concat(units.values(),axis=1,join='inner').mean(axis=1)
    units['farm']=farm
    for unit,series in units.items():
        X,runs=matrix(series);m,a,b=X.mean(1),X.min(1),X.max(1);n=np.full(len(m),6)
        candidates=[r[:24] for r in runs if len(r)>=24]
        audit=candidates[0] if candidates else max(runs,key=len)[:24]
        for cap,power,energy in itertools.product([.25,.5,.75],[.25,.5],[.25,.5,1.]):
            t=time.perf_counter()
            lo_spill,hi_spill=spill_bounds(m,a,b,cap,6)
            no_lo=float((m-hi_spill).sum());no_hi=float((m-lo_spill).sum())
            _,dev=spill_bounds(m,a,b,m,6)
            lower=upper=fine=reset=0.
            for r in runs:
                lower+=robust_summary_lower(m[r],a[r],b[r],n[r],cap,power,energy)
                upper+=float(block_delivery(m[r],cap,power,energy,dt=1.)[0])
                fine+=float(block_delivery(X[r].ravel(),cap,power,energy)[0])
            # Independent per-hour reset bound uses the same summary DP with a zero continuation.
            for i in range(len(m)):
                reset+=robust_summary_lower(m[i:i+1],a[i:i+1],b[i:i+1],n[i:i+1],cap,power,energy)
            no_fine=float(np.minimum(X,cap).sum()/6)
            gain=fine-no_fine;gain_lo=max(0.,lower-no_hi);gain_hi=upper-no_lo
            generic=max(no_lo,upper-float(dev.sum()))
            tol=1e-7*max(1,abs(fine))
            contains=lower<=fine+tol and fine<=upper+tol and gain_lo<=gain+tol and gain<=gain_hi+tol
            lp=delivery_lp(X[audit].ravel(),cap,power,energy)
            direct=float(block_delivery(X[audit].ravel(),cap,power,energy)[0]);error=abs(lp-direct)
            checks.append({'unit':unit,'year':year,'cap':cap,'power':power,'energy':energy,'steps':len(audit)*6,'lp_error':error})
            row={'unit':unit,'year':year,'cap':cap,'power':power,'energy':energy,'eta':.95,'algorithm':'exact','hours':len(X),'runs':len(runs),'longest_run_hours':max(map(len,runs)),'fine_delivery':fine,'lower':lower,'upper':upper,'width':upper-lower,'delivery_relative_width':(upper-lower)/fine if fine else None,'no_storage_delivery':no_fine,'storage_gain':gain,'gain_lower':gain_lo,'gain_upper':gain_hi,'gain_relative_width':(gain_hi-gain_lo)/gain if gain>tol else None,'reset_lower':reset,'generic_lower':generic,'contains':contains,'seconds':time.perf_counter()-t}
            rows.append(row)
            pd.DataFrame(rows).to_csv(OUT/'kelmarsh_main_validation.csv',index=False)
            pd.DataFrame(checks).to_csv(OUT/'kelmarsh_lp_checks.csv',index=False)
            (OUT/'kelmarsh_main_qc.json').write_text(json.dumps(qcs,indent=2))
            print(json.dumps({k:row[k] for k in ['unit','year','cap','power','energy','hours','delivery_relative_width','gain_relative_width','contains','seconds']}),flush=True)
            if not contains or error>1e-7*max(1,abs(lp)):raise RuntimeError('Containment or independent LP check failed; retained results')
print('COMPLETED',len(rows),'scenarios',flush=True)
