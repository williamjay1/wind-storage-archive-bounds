from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from run_ambiguity_witnesses import balanced_profile,totals,family_gains,best_order_gain
from storage_summary_fast import extreme_block_totals
from storage_adverse_witness import lower_and_witness
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'

def measured_gain(x,E):
 c=np.minimum(np.maximum(x-.5,0),.5)*.95/60
 d=np.minimum(np.maximum(.5-x,0),.5)/(.95*60)
 s=0.;gain=0.
 for ch,dm in zip(c,d):
  s=min(E,s+ch);v=min(s,dm);s-=v;gain+=.95*v
 return gain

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
 rows=[]
 for unit,s in series.items():
  X=s.to_numpy().reshape(-1,60);t=s.index[::60]
  runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(t.as_unit('ns').asi8)!=3600*10**9)+1)
  m,a,b=X.mean(1),X.min(1),X.max(1);n=np.full(len(m),60)
  Te=np.array([extreme_block_totals(mi,ai,bi,60,.5,.5,.95,1) for mi,ai,bi in zip(m,a,b)])
  Tb=np.array([totals(balanced_profile(mi,ai,bi,60)) for mi,ai,bi in zip(m,a,b)])
  for E in [.25,.5,1.]:
   cache=[]
   for rr in runs:
    z=lower_and_witness(m[rr],a[rr],b[rr],n[rr],.5,.5,E)
    gains=np.r_[family_gains(Te[rr],E),family_gains(Tb[rr],E),z['compatible_witness']-Te[rr,0].sum(),best_order_gain(Te[rr],E),best_order_gain(Tb[rr],E)]
    cache.append((len(rr),gains,measured_gain(X[rr].ravel(),E)))
   for minimum in [1,24,72]:
    keep=[z for z in cache if z[0]>=minimum]
    assert keep,'Predeclared continuity stratum empty'
    gains=sum(z[1] for z in keep);ref=sum(z[2] for z in keep)
    row={'unit':unit,'energy':E,'minimum_run_hours':minimum,'eligible_hours':sum(z[0] for z in keep),'runs':len(keep),'reference_gain':ref,'constructive_width':np.ptp(gains),'constructive_relative_width':np.ptp(gains)/ref}
    rows.append(row)
  pd.DataFrame(rows).to_csv(OUT/'continuity_sensitivity.csv',index=False)
  print('Completed continuity sensitivity',unit,flush=True)
 d=pd.DataFrame(rows);original=pd.read_csv(OUT/'ambiguity_witnesses.csv');original=original[original.archive_minutes==60]
 merged=d[d.minimum_run_hours==1].merge(original,on=['unit','energy'],suffixes=('_check','_original'),validate='one_to_one')
 assert np.allclose(merged.constructive_width_check,merged.constructive_width_original,atol=1e-8,rtol=1e-11)
 assert np.allclose(merged.reference_gain_check,merged.reference_gain_original,atol=1e-8,rtol=1e-11)
 report={'cases':len(d),'status':'PASS','all_run_reproduction':'24 primary hourly cases agree','median_relative_spread':d.groupby('minimum_run_hours').constructive_relative_width.median().to_dict(),'retained_hours_ranges':{str(k):[int(v.eligible_hours.min()),int(v.eligible_hours.max())] for k,v in d.groupby('minimum_run_hours')}}
 (OUT/'continuity_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
