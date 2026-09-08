from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from run_ambiguity_witnesses import balanced_profile,totals,family_gains,best_order_gain,best_order_profile
from storage_block import delivery_lp
ROOT=Path(__file__).resolve().parent
rng=np.random.default_rng(894022);errors=[];best_errors=[]
for case in range(30):
 n=int(rng.choice([6,10,60]));X=rng.uniform(0,1.2,(4,n));E=float(rng.uniform(.02,1.5))
 profiles=np.array([balanced_profile(x.mean(),x.min(),x.max(),n) for x in X])
 assert np.allclose(profiles.mean(1),X.mean(1))
 assert np.allclose(profiles.min(1),X.min(1)) and np.allclose(profiles.max(1),X.max(1))
 T=np.array([totals(x) for x in profiles]);g=family_gains(T,E)
 for j in range(2):
  x=np.sort(profiles,axis=1)
  if j==0:x=x[:,::-1]
  lp=delivery_lp(x.ravel(),.5,.5,E,.95,dt=1/60)
  err=abs(lp-(T[:,0].sum()+g[j]));assert err<1e-8;errors.append(err)
 state=0.;constructed=[]
 for x in profiles:
  ordered,state=best_order_profile(x,state,E);assert np.allclose(np.sort(x),np.sort(ordered));constructed.append(ordered)
 lp=delivery_lp(np.concatenate(constructed),.5,.5,E,.95,dt=1/60)
 err=abs(lp-(T[:,0].sum()+best_order_gain(T,E)));assert err<1e-8;best_errors.append(err)
d=pd.read_csv(ROOT/'results/ambiguity_witnesses.csv')
assert len(d)==72 and not d.duplicated(['unit','archive_minutes','energy']).any()
assert ((d.constructive_width>=-1e-9)&(d.constructive_width<=d.outer_width+1e-7)).all()
lp=pd.read_csv(ROOT/'results/ambiguity_witness_lp_checks.csv');assert len(lp)==72
report={'status':'PASS','field_cases':72,'field_single_block_lp_max_error':float(lp.lp_error.max()),'independent_multiblock_lp_cases':len(errors),'multiblock_lp_max_error':max(errors),'best_order_constructive_lp_cases':len(best_errors),'best_order_lp_max_error':max(best_errors),'hourly_cases_inner_width_exceeds_reference_gain':int(((d.archive_minutes==60)&(d.constructive_relative_width>1)).sum()),'interpretation':'Compatible spread is a lower bound on ambiguity, not a sharp range. Half its absolute width lower-bounds worst-case error of any deterministic estimate based only on these summaries.'}
(ROOT/'results/ambiguity_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
