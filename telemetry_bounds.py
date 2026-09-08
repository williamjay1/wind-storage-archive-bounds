"""Exact clipping bounds for n samples with observed mean and exact extrema.

Classical convex extremal arguments are used; this module makes no novelty claim.
The order is unobserved, so these are not battery path bounds.
"""
import numpy as np

def spill_bounds(mean, minimum, maximum, cap, n):
    mean,minimum,maximum=np.broadcast_arrays(np.asarray(mean,float),np.asarray(minimum,float),np.asarray(maximum,float))
    if n<2:raise ValueError('At least two samples required')
    if np.any(minimum>maximum) or np.any(mean<minimum-1e-10) or np.any(mean>maximum+1e-10):raise ValueError('Inconsistent summaries')
    h=lambda x:np.maximum(x-cap,0)
    if n==2:
        if not np.allclose(2*mean,minimum+maximum):raise ValueError('Inconsistent two-sample extrema')
        v=(h(minimum)+h(maximum))/2
        return v,v
    interior=(n*mean-minimum-maximum)/(n-2)
    if np.any(interior<minimum-1e-9) or np.any(interior>maximum+1e-9):raise ValueError('Exact extrema cannot coexist with mean')
    lower=(h(minimum)+h(maximum)+(n-2)*h(interior))/n
    span=maximum-minimum
    mass=np.divide(n*(mean-minimum),span,out=np.zeros_like(mean),where=span>0)
    count=np.minimum(np.floor(np.maximum(mass,0)).astype(int),n-1)
    remainder=np.clip(mass-count,0,1)
    upper=(count*h(maximum)+(n-count-1)*h(minimum)+h(minimum+remainder*span))/n
    return lower,upper
