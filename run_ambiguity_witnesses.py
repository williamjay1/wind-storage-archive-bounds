from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from storage_summary_fast import extreme_block_totals
from storage_adverse_witness import lower_and_witness
from storage_block import delivery_lp
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'

def balanced_profile(m,a,b,n):
    if n==2:return np.array([a,b])
    return np.r_[a,b,np.full(n-2,(n*m-a-b)/(n-2))]

def totals(x,q=.5,P=.5,eta=.95,dt=1/60):
    return np.array([np.minimum(x,q).sum()*dt,np.minimum(np.maximum(x-q,0),P).sum()*eta*dt,np.minimum(np.maximum(q-x,0),P).sum()*dt/eta])

def family_gains(T,E,eta=.95):
    # The same multiset is used in both branches; within-sign increments commute.
    state=np.zeros(2);gain=np.zeros(2)
    for B,C,D in T:
        charged=min(E,state[0]+C);served=min(charged,D)
        state[0]=charged-served;gain[0]+=eta*served
        served=min(state[1],D);state[1]=min(E,state[1]-served+C);gain[1]+=eta*served
    return gain

def best_order_gain(T,E,eta=.95,dt=1/60,P=.5):
    # Exact achievable best order when max charge increment + max demand <= E.
    assert E+1e-12>=P*dt*(eta+1/eta)
    state=0.;gain=0.
    for B,C,D in T:
        served=min(D,state+C)
        state=min(E,max(0.,state+C-D));gain+=eta*served
    return gain

def best_order_profile(x,state,E,q=.5,P=.5,eta=.95,dt=1/60):
    assert E+1e-12>=P*dt*(eta+1/eta)
    x=np.asarray(x);charge=list(np.flatnonzero(x>q));demand=list(np.flatnonzero(x<q));neutral=list(np.flatnonzero(x==q));order=[]
    ci=di=0
    while ci<len(charge) and di<len(demand):
        i=charge[ci];c=eta*dt*min(x[i]-q,P)
        if state+c<=E+1e-12:ci+=1
        else:i=demand[di];di+=1
        order.append(i)
        state=min(E,state+eta*dt*min(max(x[i]-q,0),P))
        state-=min(state,dt/eta*min(max(q-x[i],0),P))
    for i in charge[ci:]+demand[di:]+neutral:
        order.append(i);state=min(E,state+eta*dt*min(max(x[i]-q,0),P))
        state-=min(state,dt/eta*min(max(q-x[i],0),P))
    assert len(order)==len(x) and len(set(order))==len(x)
    return x[order],state

def main():
    d=pd.read_parquet(ROOT/'datasets/smarteole_power_1min.parquet');series={}
    for unit in range(1,8):
        p=d[f'active_power_{unit}_avg']/2050;n=d[f'active_power_{unit}_count']
        valid=np.isfinite(p)&(p>=0)&(n>=30)&~d.time.duplicated(keep=False)&(d.time.dt.second==0)
        f=pd.DataFrame({'t':d.time,'p':p,'valid':valid});f['h']=f.t.dt.floor('h')
        g=f.groupby('h').agg(n=('p','size'),v=('valid','sum'),u=('t','nunique'))
        good=g.index[(g.n==60)&(g.v==60)&(g.u==60)]
        series[str(unit)]=f[f.h.isin(good)].set_index('t').p.sort_index()
    series['farm']=pd.concat(series.values(),axis=1,join='inner').mean(axis=1)
    ref=pd.read_csv(OUT/'smarteole_resolution_validation.csv');rows=[];checks=[]
    for unit,s in series.items():
      for minutes in [10,30,60]:
        X=s.to_numpy().reshape(-1,minutes);t=s.index[::minutes];duration=minutes/60
        runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(t.as_unit('ns').asi8)!=minutes*60*10**9)+1)
        m,a,b=X.mean(1),X.min(1),X.max(1);n=np.full(len(m),minutes)
        balanced=np.array([balanced_profile(mi,ai,bi,minutes) for mi,ai,bi in zip(m,a,b)])
        assert np.allclose(balanced.mean(1),m,rtol=0,atol=1e-12)
        assert np.allclose(balanced.min(1),a,rtol=0,atol=1e-12)
        assert np.allclose(balanced.max(1),b,rtol=0,atol=1e-12)
        Tb=np.array([totals(x) for x in balanced])
        Te=np.array([extreme_block_totals(mi,ai,bi,minutes,.5,.5,.95,duration) for mi,ai,bi in zip(m,a,b)])
        for E in [.25,.5,1.]:
            start=time.perf_counter();gains=np.zeros(7)
            for rr in runs:
                gains[:2]+=family_gains(Te[rr],E);gains[2:4]+=family_gains(Tb[rr],E)
                z=lower_and_witness(m[rr],a[rr],b[rr],n[rr],.5,.5,E,duration=duration)
                gains[4]+=z['compatible_witness']-Te[rr,0].sum()
                gains[5]+=best_order_gain(Te[rr],E);gains[6]+=best_order_gain(Tb[rr],E)
            zref=ref[(ref.unit.astype(str)==unit)&(ref.archive_minutes==minutes)&(ref.energy==E)].iloc[0]
            tol=1e-7
            assert gains.min()>=zref.gain_lower-tol and gains.max()<=zref.gain_upper+tol
            # Independently check the balanced witness via a fine-resolution LP on a field block.
            xx=np.sort(balanced[0])[::-1]
            lp=delivery_lp(xx,.5,.5,E,.95,dt=1/60)
            greedy=Tb[0,0]+family_gains(Tb[:1],E)[0]
            assert abs(lp-greedy)<1e-8
            checks.append({'unit':unit,'minutes':minutes,'energy':E,'lp_error':abs(lp-greedy)})
            ordering_width=max(np.ptp(gains[[0,1,4,5]]),np.ptp(gains[[2,3,6]]))
            row={'unit':unit,'archive_minutes':minutes,'energy':E,'hours':len(s)/60,'reference_gain':zref.storage_gain,'endpoint_CD':gains[0],'endpoint_DC':gains[1],'balanced_CD':gains[2],'balanced_DC':gains[3],'adverse_endpoint':gains[4],'endpoint_best':gains[5],'balanced_best':gains[6],'ordering_only_width':ordering_width,'ordering_only_relative_width':ordering_width/zref.storage_gain,'compatible_min_gain':gains.min(),'compatible_max_gain':gains.max(),'constructive_width':np.ptp(gains),'constructive_relative_width':np.ptp(gains)/zref.storage_gain,'outer_width':zref.gain_upper-zref.gain_lower,'outer_relative_width':zref.gain_relative_width,'inner_outer_ratio':np.ptp(gains)/(zref.gain_upper-zref.gain_lower),'with_recorded_relative_width':np.ptp(np.r_[gains,zref.storage_gain])/zref.storage_gain,'seconds':time.perf_counter()-start}
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'ambiguity_witnesses.csv',index=False)
            print(json.dumps({k:row[k] for k in ['unit','archive_minutes','energy','constructive_relative_width','outer_relative_width']}),flush=True)
    pd.DataFrame(checks).to_csv(OUT/'ambiguity_witness_lp_checks.csv',index=False)
    d=pd.DataFrame(rows);summary=d.groupby('archive_minutes')[['constructive_relative_width','outer_relative_width','inner_outer_ratio','with_recorded_relative_width']].agg(['min','median','max'])
    summary.to_csv(OUT/'ambiguity_summary.csv');print(summary.to_string(),flush=True)
if __name__=='__main__':main()
