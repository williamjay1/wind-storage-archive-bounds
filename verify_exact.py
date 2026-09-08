from pathlib import Path
import runtime_compat
import numpy as np,json,time,platform,itertools
from storage_exact import exact_summary,extremal_profile
from storage_robust_dp import vertices,step
from storage_block import delivery_lp
from storage_summary_fast import extreme_block_totals,robust_summary_lower
rng=np.random.default_rng(918734);rows=[];start=time.perf_counter()
for case in range(600):
 n=[1,2,3,6,60,600][case%6];H=int(rng.integers(1,9))
 X=rng.uniform(0,1.5,(H,n));q=float(rng.uniform(.05,1.2));P=float(rng.uniform(.001,1.2));E=float(rng.uniform(.0001,2));eta=float(rng.uniform(.5,1))
 if case%17==0:eta=1.
 if case%19==0:E=0.
 if case%23==0:P=0.
 if case%29==0:X[:]=rng.uniform(0,1.5)
 initial=float(rng.uniform(0,E));m=X.mean(1);a=X.min(1);b=X.max(1);dt=1/n
 z=exact_summary(m,a,b,np.full(H,n),q,P,E,eta,initial_state=initial,witness=True)
 stream=exact_summary(m,a,b,np.full(H,n),q,P,E,eta,initial_state=initial)
 assert abs(stream['lower']-z['lower'])<1e-10
 history=np.concatenate([np.sort(extremal_profile(mi,ai,bi,n))[::(-1 if order=='CD' else 1)] for mi,ai,bi,order in zip(m,a,b,z['orders'])])
 assert np.allclose(history.reshape(H,n).mean(1),m,atol=1e-12)
 assert np.allclose(history.reshape(H,n).min(1),a,atol=1e-12)
 assert np.allclose(history.reshape(H,n).max(1),b,atol=1e-12)
 reward,state=step(history,initial,q,P,E,eta,dt=dt)
 err=abs(float(reward)-z['lower']);assert err<1e-8,(case,err)
 lp_err=None
 if n<=60 and case<300:
  lp=delivery_lp(history,q,P,E,eta,dt=dt,initial_state=initial,terminal_zero=False)
  lp_err=abs(lp-z['lower']);assert lp_err<1e-8,(case,lp_err)
 brute_err=None
 if n<=6:
  aa=bb=0.;brute_err=0.
  for x in X[::-1]:
   states=np.linspace(0,E,101)
   # vertices() assumes its supplied count, including degenerate rows.
   v=np.array(list(set(itertools.permutations(extremal_profile(x.mean(),x.min(),x.max(),n))))) if n!=6 else vertices(x);r,s=step(np.broadcast_to(v,(len(states),*v.shape)),states[:,None],q,P,E,eta,dt=dt)
   brute=np.min(r+np.minimum(aa+eta*s,bb),axis=1)
   base,C,D=extreme_block_totals(x.mean(),x.min(),x.max(),n,q,P,eta)
   aa,bb=base+min(aa+eta*C,bb),base+min(aa+eta*E,bb+eta*D)
   brute_err=max(brute_err,float(np.max(abs(brute-np.minimum(aa+eta*states,bb)))))
  assert brute_err<1e-8,(case,brute_err)
 rows.append(dict(case=case,count=n,horizon=H,eta=eta,energy=E,power=P,initial_state=initial,witness_error=err,lp_error=lp_err,vertex_error=brute_err))
 if case%100==99:print('verified',case+1,flush=True)
p=Path(__file__).parent/'results';(p/'exact_validation_cases.json').write_text(json.dumps(rows,indent=2))
summary=dict(status='PASS',cases=len(rows),lp_cases=sum(r['lp_error'] is not None for r in rows),vertex_cases=sum(r['vertex_error'] is not None for r in rows),max_witness_error=max(r['witness_error'] for r in rows),max_lp_error=max(r['lp_error'] or 0 for r in rows),max_vertex_error=max(r['vertex_error'] or 0 for r in rows),seconds=time.perf_counter()-start,python=platform.python_version(),numpy=np.__version__)
(p/'exact_validation_summary.json').write_text(json.dumps(summary,indent=2));print(summary)

