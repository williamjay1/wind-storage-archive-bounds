"""Additional per-block meters and computational benchmarking."""
from experiments import *
@njit
def meters(C,D,reset,E,eta):
    a=b=u=v=L=U=0.
    for i in range(len(C)-1,-1,-1):
        a,b=min(a+C[i],b),min(a+E,b+D[i])
        x,y=u+C[i],v+D[i]
        u,v=min(x,y),min(y,x+E)
        if reset[i]:
            L+=a
            U+=u
            a=b=u=v=0.
    return L*eta,U*eta
def study(name):
    a=np.load(DATA/(name+'.npz'))
    X=a['X']
    h=len(X)
    dt=1./X.shape[1]
    obs=pd.read_csv(OUT/(name+'.csv')).query("kind=='main'").copy()
    rows=[]
    for minutes,M in obs.groupby('minutes'):
        n=minutes*X.shape[1]//60
        F=X.reshape(-1,n)
        reset=np.zeros(len(F),dtype=bool)
        reset[a['starts']*(60//minutes)]=True
        for (q,p),g in M.groupby(['q','P']):
            C=np.clip(F-q,0,p).sum(axis=1)*dt*.95
            D=np.clip(q-F,0,p).sum(axis=1)*dt/.95
            for r in g.itertuples():
                lo,hi=np.array(meters(C,D,reset,r.E,.95))*1000/h
                assert r.lower-1.e-7<=lo<=r.ref+1.e-7 and r.ref-1.e-7<=hi<=r.upper+1.e-7 and r.sharp
                rows.append(dict(site=name,minutes=minutes,q=q,P=p,E=r.E,cl=lo,cu=hi))
    pd.DataFrame(rows).to_csv(OUT/(name+'_meters.csv'),index=False)
def timing():
    from time import perf_counter as clk
    a=np.load(DATA/'FR30_farm.npz')
    out=[]
    for m in [10,60]:
        X=a['X'].reshape(-1,m)
        A=summaries(X)
        R=np.zeros(len(X),dtype=bool)
        R[a['starts']*(60//m)]=True
        for mode in ['avg','fine','smoothed','anchored','bounds','meters']:
            def run():
                if mode=='smoothed' or mode=='anchored':
                    B=smooth(A,m,R,mode=='anchored')
                elif mode=='avg':B=A[:,:1].copy()
                else:B=X
                for q,p in itertools.product(Q,P):
                    if mode=='meters':
                        C=np.clip(X-q,0,p).sum(axis=1)*.95/60
                        D=np.clip(q-X,0,p).sum(axis=1)/.95/60
                    for e in E:
                        if mode=='meters':meters(C,D,R,e,.95)
                        elif mode=='bounds':solve(A,m,R,q,p,e,.95,1/60,0.)
                        else:replay(B,R,q,p,e,.95,m/60 if mode=='avg' else 1/60,0.)
            run()
            for k in range(3):
                start=clk()
                run()
                out.append(dict(minutes=m,mode=mode,trial=k,seconds=clk()-start))
            print(m,mode,out[-1]['seconds'],flush=True)
    pd.DataFrame(out).to_csv(OUT/'time.csv',index=False)
if __name__=='__main__':
    for a in DATA.glob('*farm.npz'):
        if (OUT/(a.stem+'.csv')).exists():study(a.stem)
    if '--timing' in sys.argv:timing()

