"""Summary-only worst delivery DP using the two-order reflection lemma."""
import numpy as np

def extreme_block_totals(mean,minimum,maximum,count,cap,power,eta=.95,duration=1.):
    m,a,b=float(mean),float(minimum),float(maximum);n=int(count)
    if n!=count or n<1 or not np.isfinite([m,a,b,duration]).all() or duration<=0:
        raise ValueError('Invalid count, finite summary or duration')
    if a<0 or a>m+1e-12 or m>b+1e-12:raise ValueError('Invalid nonnegative moments')
    if b-a<1e-14:
        values=np.array([m]);weights=np.array([n])
    else:
        w=n*(m-a)/(b-a)
        if n<2 or w<1-1e-9 or w>n-1+1e-9:raise ValueError('Extrema cannot both be attained')
        w=np.clip(w,1,n-1);k=min(int(np.floor(w)),n-1);rho=w-k
        values=np.array([b,a+rho*(b-a),a]);weights=np.array([k,1,n-k-1])
    dt=duration/n
    B=float(np.dot(weights,np.minimum(values,cap))*dt)
    C=float(np.dot(weights,np.minimum(np.maximum(values-cap,0),power))*eta*dt)
    D=float(np.dot(weights,np.minimum(np.maximum(cap-values,0),power))*dt/eta)
    return B,C,D

def robust_summary_lower(means,minima,maxima,counts,cap,power,energy,eta=.95,grid_size=257,duration=1.):
    if cap<0 or power<0 or energy<=0 or not 0<eta<=1 or grid_size<2:
        raise ValueError('Invalid storage parameters')
    arrays=np.broadcast_arrays(np.asarray(means,float),np.asarray(minima,float),np.asarray(maxima,float),np.asarray(counts))
    grid=np.linspace(0,energy,grid_size);V=np.zeros(grid_size)
    for m,a,b,n in zip(*(v[::-1] for v in arrays)):
        B,C,D=extreme_block_totals(m,a,b,n,cap,power,eta,duration)
        charged=np.minimum(energy,grid+C);served_cd=np.minimum(charged,D);state_cd=charged-served_cd
        served_dc=np.minimum(grid,D);state_dc=np.minimum(energy,grid-served_dc+C)
        cd=B+eta*served_cd+np.interp(state_cd,grid,V)
        dc=B+eta*served_dc+np.interp(state_dc,grid,V)
        V=np.minimum(cd,dc)
        slopes=np.diff(V)/np.diff(grid)
        assert slopes.min()>-1e-7 and slopes.max()<eta+1e-7
        assert np.diff(slopes).max(initial=0)<1e-6
    return float(V[0])
