"""Development robust bound retaining storage states across summary blocks.

Candidate mathematical argument: full-horizon optimum is concave in production
and initial state. For a constant export value and free curtailment, greedy
charging/discharging is optimal for every fixed trajectory. The worst value over
the independent block summary sets is concave in initial state (an infimum of
concave functions). Backward minimization can use bounded-simplex vertices.
Linear interpolation of lower values on a state grid remains a lower bound.
This argument requires manuscript-level proof and novelty review before use.
"""
import itertools
import numpy as np
PERMS=np.array(list(itertools.permutations(range(6))))

def vertices(x):
    x=np.asarray(x,float);n=len(x)
    if n!=6:raise ValueError('Development implementation requires six samples')
    a,b,m=x.min(),x.max(),x.mean()
    if b==a:return np.full((1,n),a)
    mass=n*(m-a)/(b-a);k=min(int(np.floor(max(mass,0))),n-1)
    v=np.full(n,a);v[:k]=b;v[k]=a+np.clip(mass-k,0,1)*(b-a)
    return np.unique(v[PERMS],axis=0)

def step(x,initial,cap,power,energy,eta=.95,dt=1/6):
    x=np.asarray(x,float);s=np.broadcast_to(np.asarray(initial,float),x.shape[:-1]).copy()
    r=np.zeros_like(s)
    for t in range(x.shape[-1]):
        p=x[...,t]
        c=np.minimum(np.minimum(np.maximum(p-cap,0),power),np.maximum(energy-s,0)/(eta*dt))
        d=np.minimum(np.minimum(np.maximum(cap-p,0),power),np.maximum(s,0)*eta/dt)
        r+=(np.minimum(p,cap)+d)*dt;s+=eta*c*dt-d*dt/eta
    return r,np.clip(s,0,energy)

def robust_lower(X,cap,power,energy,eta=.95,grid_size=257):
    X=np.asarray(X,float);grid=np.linspace(0,energy,grid_size);value=np.zeros(grid_size)
    worst_concavity=0.;worst_slope=0.
    for x in X[::-1]:
        v=vertices(x)
        r,s=step(np.broadcast_to(v,(grid_size,*v.shape)),grid[:,None],cap,power,energy,eta)
        candidate=r+np.interp(s,grid,value)
        value=candidate.min(axis=1)
        slopes=np.diff(value)/np.diff(grid)
        worst_concavity=max(worst_concavity,float(np.diff(slopes).max(initial=0)))
        worst_slope=max(worst_slope,float(slopes.max(initial=0)))
        assert slopes.min()>-1e-7 and slopes.max()<eta+1e-7
        assert np.diff(slopes).max(initial=0)<1e-6
    return float(value[0]),{'max_positive_slope_change':worst_concavity,'max_slope':worst_slope}
