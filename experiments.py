"""Run from package root. Values in output converted to kW per installed MW."""
from bounds import *
import pandas as pd
from pathlib import Path
import sys,time,itertools
DATA=Path("data_work/series")
OUT=Path("results")
OUT.mkdir(exist_ok=True)
Q=(.25,.5,.75)
P=(.125,.25,.375,.5)
E=(.25,.375,.5,.75,1.,1.5,2.,4.,8.)
@njit
def smooth(S,n,reset,anchors,passes=50):
    # Mean preserving smoothing adapted from Rymes and Myers.
    X=np.empty((len(S),n))
    for i in range(len(S)): X[i,:]=S[i,0]
    for h in range(passes):
        Y=X.copy()
        for i in range(len(S)):
            mu,l,u=S[i]
            a=i==0 or reset[i]
            b=i==len(S)-1 or reset[i+1]
            L=X[i,0] if a else X[i-1,-1]
            R=X[i,-1] if b else X[i+1,0]
            for j in range(n):
                y= L if j==0 else X[i,j-1]
                z= R if j==n-1 else X[i,j+1]
                Y[i,j]=(y+X[i,j]+z)/3.
            v=Y[i]
            if anchors and n>1:
                up=(mu if b else S[i+1,0])>=(mu if a else S[i-1,0])
                v[0],v[-1]=(l,u) if up else (u,l)
                v=v[1:-1]
            elif not anchors:l,u=0.,1.1
            if len(v)==0:continue
            for _ in range(n+2):
                diff=n*mu-Y[i].sum()
                if abs(diff)<1.e-13 and v.min()>=l-1.e-13 and v.max()<=u+1.e-13:break
                if _==0:k=len(v)
                else:k=sum([1 for x in v if (x<u if diff>0 else x>l)])
                if k==0:break
                for j in range(len(v)):
                    if _==0 or (v[j]<u if diff>0 else v[j]>l):
                        v[j]=min(u,max(l,v[j]+diff/k))
        X=Y
    return X

@njit
def auxiliary(S,n,reset,q,p,E,eta,dt,init):
    # Old total minimisation at box vertices, minus maximum direct delivery.
    # Means-only exact lower with 0..1.1 physical envelope. No upper claim.
    a=b=t=v=old=meansonly=gap=span=0.
    for i in range(len(S)-1,-1,-1):
        m,l,u=S[i]
        k=min(n-1,max(0,int(n*(m-l)/(u-l)))) if u>l else 0
        z=n*m-k*u-(n-k-1)*l
        c=d=w=0.
        for x,h in ((l,n-k-1),(u,k),(z,1)):
            c+=h*cost(x-q,p)*eta*dt
            d+=h*cost(q-x,p)*dt/eta
            w+=h*max(x-q,0.)
        j=n-2
        wmin=max(l-q,0.)+max(u-q,0.)+max(n*m-u-l-j*q,0.) if n>=2 else w
        gap+=(w-wmin)*dt
        span+=(w-n*max(m-q,0.))*dt
        a,b=min(a+c,b),min(a+E,b+d)
        c=least(n,n*(m-q),-q,1.1-q,p)*eta*dt
        d=least(n,n*(q-m),q-1.1,q,p)*dt/eta
        t,v=min(t+c,v),min(t+E,v+d)
        if reset[i]:
            old+=eta*min(a+init,b)
            meansonly+=eta*min(t+init,v)
            t=v=a=b=0.
    return max(0.,old-gap),span,meansonly

def evaluate(name,X,hours,minutes,configs,kind='main',extras=True):
    n=X.shape[1]*minutes//60
    assert n*60==X.shape[1]*minutes and len(hours)==len(X)
    dt=1./X.shape[1]
    F=X.reshape(-1,n)
    reset=np.zeros(len(F),dtype=bool)
    reset[np.r_[0,np.flatnonzero(np.diff(hours).astype(int)!=1)+1]*(60//minutes)]=True
    S=summaries(F)
    assert S[:,2].max()<=1.1
    B=S[:,:1].copy()
    if extras:
        R=smooth(S,n,reset,True)
        M=smooth(S,n,reset,False)
        assert np.allclose(summaries(R),S,atol=1.e-10,rtol=0.)
        assert np.allclose(M.mean(1),S[:,0],atol=1.e-10,rtol=0.)
    h=len(X)
    for q,p,e,eta,frac in configs:
        s0=e*frac
        lo,hi,pairs,exact=solve(S,n,reset,q,p,e,eta,dt,s0)
        ref=replay(F,reset,q,p,e,eta,dt,s0)
        avg=replay(B,reset,q,p,e,eta,minutes/60,s0)
        row=dict(site=name,kind=kind,hours=h,runs=sum(reset.tolist()),minutes=minutes,q=q,P=p,E=e,duration=e/p,eta=eta,frac=frac,
                 frontier=pairs,sharp=exact,above=np.mean(F>q),straddle=np.mean((S[:,1]<q)&(S[:,2]>q)))
        vals=dict(lower=lo,upper=hi,ref=ref,mean=avg)
        assert lo<=ref+1e-8 and ref<=hi+1e-8
        if extras:
            sm=replay(R,reset,q,p,e,eta,dt,s0)
            plain=replay(M,reset,q,p,e,eta,dt,s0)
            old,gap,monly=auxiliary(S,n,reset,q,p,e,eta,dt,s0)
            assert max(old,monly)<=lo+1e-8 and lo<=sm+1e-8 and sm<=hi+1e-8 and hi<=avg+gap+1e-8, (old,monly,lo,ref,sm,hi,avg+gap)
            vals.update(reconstruction=sm,smooth=plain,old=old,old_upper=avg+gap,mean_lower=monly,midpoint=(lo+hi)/2.)
        row.update({k:v*1000/h for k,v in vals.items()})
        yield row

def main(name):
    t=time.perf_counter()
    a=np.load(DATA/(name+'.npz'))
    X,h=a['X'],a['hours']
    if not len(X):return
    rows=[]
    farm='farm' in name
    fr=name.startswith('FR')
    def job(d,cs,kind='main',x=X,hh=h,extra=True):
        if len(x): rows.extend(evaluate(name,x,hh,d,cs,kind,extra))
    for d in ([5,10,15,30,60] if fr else [30,60]):
        if not farm:
            if d in ([10,30,60] if fr else [60]):
                job(d,itertools.product([.5],[.5],[.25,.5,1.],[.95],[0.]),'unit',extra=False)
            continue
        job(d,itertools.product(Q,P,E,[.95],[0.]))
        job(d,[(q,p,p*r,.95,0.) for q,p,r in itertools.product([.8,.9,.95],[.05,.1,.2],[.5,1.,2.])],'moderate',extra=False)
        job(d,itertools.product(Q,P,[float(len(h)+1)],[.95],[0.]),'unlimited',extra=False)
        if d in [10,60]:
            job(d,itertools.product(Q,[.125,.25,.5],[.25,.5,1.,2.],[.9,.98],[0.]),'efficiency',extra=False)
            job(d,itertools.product(Q,[.125,.25,.5],[.25,.5,1.,2.],[.95],[.5]),'initial',extra=False)
            job(d,itertools.product(Q,[.125,.25,.5],[.25,.5,1.,2.],[.95],[0.]),'rounded',np.round(X,3),extra=False)
            # freeze battery over gaps, no use of unobserved output
            job(d,itertools.product(Q,[.125,.25,.5],[.25,.5,1.,2.],[.95],[0.]),'bridge',X,np.arange(len(h)),False)
            starts=a['starts']
            for lim in [24,72]:
                ix=np.repeat(np.diff(np.r_[starts,len(h)])>=lim,np.diff(np.r_[starts,len(h)]))
                job(d,itertools.product(Q,[.125,.25,.5],[.25,.5,1.,2.],[.95],[0.]),'long'+str(lim),X[ix],h[ix],False)
            for k,season in enumerate(['winter','spring','summer','autumn']):
                ix=((h.astype('datetime64[M]').astype(int)+1)%12//3)==k
                job(d,itertools.product(Q,[.25,.5],[.25,.5,1.],[.95],[0.]),season,X[ix],h[ix],False)
        print(name,d,len(rows),round(time.perf_counter()-t,1),flush=True)
    pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False)
if __name__=='__main__':
    args=sys.argv[1:] or [a.stem for a in DATA.glob('*.npz')]
    for f in args:main(f)


