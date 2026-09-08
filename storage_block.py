"""Constant-value export recovery; no price, grid charging, or ramp constraint."""
import numpy as np

def block_delivery(x, cap, power, energy, eta=.95, dt=1/6):
    x=np.asarray(x,float)
    if x.ndim==1:x=x[None,:]
    if np.any(x<0) or not np.all(np.isfinite(x)):
        raise ValueError('Nonnegative finite generation required')
    s=np.zeros(x.shape[:-1]);delivered=np.zeros_like(s)
    for t in range(x.shape[-1]):
        p=x[...,t];base=np.minimum(p,cap)
        charge=np.minimum(np.minimum(np.maximum(p-cap,0),power),(energy-s)/(eta*dt))
        discharge=np.minimum(np.minimum(np.maximum(cap-p,0),power),s*eta/dt)
        s+=charge*eta*dt-discharge*dt/eta
        delivered+=(base+discharge)*dt
    # Leftover energy has no value. Charges that only supply the terminal
    # leftover can be removed backwards without altering delivered energy.
    return delivered

def delivery_lp(x,cap,power,energy,eta=.95,dt=1/6,initial_state=0.,terminal_zero=True):
    from scipy.optimize import linprog
    from scipy.sparse import lil_matrix
    x=np.asarray(x,float);n=len(x)
    # export, charge, discharge, state after each step
    A=lil_matrix((n,4*n));B=lil_matrix((n+int(terminal_zero),4*n))
    for t in range(n):
        A[t,t]=1;A[t,n+t]=1;A[t,2*n+t]=-1
        B[t,n+t]=-eta*dt;B[t,2*n+t]=dt/eta;B[t,3*n+t]=1
        if t:B[t,3*n+t-1]=-1
    if terminal_zero:B[n,4*n-1]=1
    rhs=np.zeros(n+int(terminal_zero));rhs[0]=initial_state
    res=linprog(np.r_[-np.full(n,dt),np.zeros(3*n)],A_ub=A.tocsr(),b_ub=x,
       A_eq=B.tocsr(),b_eq=rhs,
       bounds=[(0,cap)]*n+[(0,power)]*(2*n)+[(0,energy)]*n,method='highs')
    assert res.success,res.message
    return float(-res.fun)

def optimistic_delivery_lp(X,cap,power,energy,eta=.95,dt=1/6):
    from scipy.optimize import linprog
    from scipy.sparse import lil_matrix
    X=np.asarray(X,float);h,k=X.shape;n=h*k
    A=lil_matrix((n,5*n));B=lil_matrix((n+1+h,5*n))
    for t in range(n):
        A[t,t]=1;A[t,n+t]=1;A[t,2*n+t]=-1;A[t,4*n+t]=-1
        B[t,n+t]=-eta*dt;B[t,2*n+t]=dt/eta;B[t,3*n+t]=1
        if t:B[t,3*n+t-1]=-1
        B[n+1+t//k,4*n+t]=1
    B[n,4*n-1]=1
    bounds=[(0,cap)]*n+[(0,power)]*(2*n)+[(0,energy)]*n
    bounds+=list(zip(np.repeat(X.min(1),k),np.repeat(X.max(1),k)))
    res=linprog(np.r_[-np.full(n,dt),np.zeros(4*n)],A_ub=A.tocsr(),b_ub=np.zeros(n),
       A_eq=B.tocsr(),b_eq=np.r_[np.zeros(n+1),X.sum(1)],bounds=bounds,method='highs')
    assert res.success,res.message
    return float(-res.fun)
