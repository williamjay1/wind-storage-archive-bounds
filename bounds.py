"""Battery delivery per MW of wind. Inputs in per unit, times in hours.
The routines for gmin and gmax operate on retained summaries only.
Gains are relative to direct export on the SAME wind history.
"""
import numpy as np
from numba import njit

@njit
def cost(x,p):
    return min(p,max(0.,x))

@njit
def least(m,t,l,u,p):
    # m free observations, sum t, bounds l,u, already centered at q
    if m==0: return 0.
    z=min(u,max(0.,l))
    if t<=m*z or u==z: return m*cost(l,p)
    k=min(m,int((t-m*z)/(u-z)))
    if k==m:return k*cost(u,p)
    return k*cost(u,p)+(m-1-k)*cost(z,p)+cost(t-k*u-(m-1-k)*z,p)

@njit
def block(n,mu,l,u,q,p,eta,dt,anchored):
    # extrema if anchored, otherwise l and u are only limits
    l-=q
    u-=q
    m=n
    t=n*(mu-q)
    c=d=0.
    if anchored and n>=2:
        c=cost(l,p)+cost(u,p)
        d=cost(-l,p)+cost(-u,p)
        m-=2
        t-=l+u
    t=min(m*u,max(m*l,t))
    lc=(c+least(m,t,l,u,p))*eta*dt
    ld=(d+least(m,-t,-u,-l,p))*dt/eta
    opts=np.empty((m+1,2))
    if m==0 or l>=0. or u<=0.:
        opts[0,0]=(c+min(m*p,max(t,0.)))*eta*dt
        opts[0,1]=(d+min(m*p,max(-t,0.)))*dt/eta
        return lc,ld,opts[:1]
    count=0
    for k in range(m+1):
        v=min(k*u,t-(m-k)*l)
        if v<max(t,0.)-1.e-12:continue
        ac=(c+min(max(v,0.),k*p))*dt*eta
        ad=(d+min(max(v-t,0.),(m-k)*p))*dt/eta
        skip=False
        for j in range(count):
            if opts[j,0]>=ac and opts[j,1]>=ad:
                skip=True
                break
        if skip: continue
        j=0
        while j<count:
            if ac>=opts[j,0] and ad>=opts[j,1]:
                count-=1
                opts[j,:]=opts[count,:]
            else: j+=1
        opts[count,0]=ac
        opts[count,1]=ad
        count+=1
    assert count>0
    return lc,ld,opts[:count]

@njit
def upperstep(F,O,E):
    if len(F)==1 and len(O)==1:
        x=F[0,0]+O[0,0]
        y=F[0,1]+O[0,1]
        F[0,0]=min(x,y)
        F[0,1]=min(y,x+E)
        return F
    R=np.empty((len(F)*len(O),2))
    count=0
    for i in range(len(F)):
        for t in range(len(O)):
            x=F[i,0]+O[t,0]
            y=F[i,1]+O[t,1]
            a=min(x,y)
            b=min(y,x+E)
            skip=False
            for j in range(count):
                if R[j,0]>=a and R[j,1]>=b:
                    skip=True
                    break
            if skip:continue
            j=0
            while j<count:
                if a>=R[j,0] and b>=R[j,1]:
                    count-=1
                    R[j,:]=R[count,:]
                else:j+=1
            R[count,0]=a
            R[count,1]=b
            count+=1
    return R[:count]

@njit
def solve(S,n,reset,q,p,E,eta,dt,initial=0.,anchored=True):
    assert q>=0 and p>=0 and E>=0 and 0<eta<=1 and dt>0 and 0<=initial<=E
    assert n>=1 and len(S)>0 and reset[0] and len(S)==len(reset)
    a=b=gmin=gmax=0.
    maxpairs=1
    F=np.zeros((1,2))
    exact=True
    for i in range(len(S)-1,-1,-1):
        mu,l,u=S[i]
        assert 0<=l<=u and np.isfinite(u) and l-1e-11<=mu<=u+1e-11
        if anchored:
            assert n*(mu-l)>=u-l-1e-10 and n*(u-mu)>=u-l-1e-10
        if E+1e-14 < (eta*cost(u-q,p)+cost(q-l,p)/eta)*dt:exact=False
        c,d,O=block(n,mu,l,u,q,p,eta,dt,anchored)
        a,b=min(a+c,b),min(a+E,b+d)
        F=upperstep(F,O,E)
        maxpairs=max(len(F),maxpairs)
        if reset[i]:
            gmin+=min(a+initial,b)
            gmax+=max(np.minimum(F[:,0]+initial,F[:,1]))
            a=b=0.
            F=np.zeros((1,2))
    return eta*gmin,eta*gmax,maxpairs,exact

@njit
def replay(X,reset,q,p,E,eta,dt,initial=0.):
    s=y=0.
    for i in range(len(X)):
        if reset[i]:s=initial
        for x in X[i]:
            if x>q:s=min(E,s+eta*dt*min(p,x-q))
            else:
                r=min(s,dt*min(p,q-x)/eta)
                y+=r
                s-=r
    return y*eta

def summaries(X):
    return np.column_stack((X.mean(1),X.min(1),X.max(1)))

def assess(X,q,P,E,eta,s0,dt):
    X=np.ascontiguousarray(X,float)
    reset=np.arange(len(X))==0
    return solve(summaries(X),X.shape[1],reset,q,P,E,eta,dt,s0)

