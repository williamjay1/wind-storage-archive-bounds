"""Interpolation sensitivity with design thresholds between retained knots.
Use chord and the larger of two exterior supporting secants. No claim
of attainability with these additional relaxations.
"""
from logging_test import *
def offgrid():
    a=np.load(DATA/'FR30_farm.npz')
    X=a['X']
    h=len(X)
    R=np.zeros(h,bool)
    R[a['starts']]=True
    assert X.max()<1.125
    K={i:np.maximum(X-i/8.,0.).mean(1) for i in range(-1,11)}
    def get(x):
        if x<=0:return (K[0]-x,)*2
        if x>=1.125:return (K[9],)*2
        i=int(8*x)
        r=8*x-i
        hi=K[i]+r*(K[i+1]-K[i])
        lo=np.maximum(K[i]+r*(K[i]-K[i-1]),K[i+1]+(r-1)*(K[i+2]-K[i+1]))
        assert np.all(lo<=hi+1e-12)
        return lo,hi
    configs=list(itertools.product([.3125,.5625,.8125],[.1875,.3125,.4375],E,[.95],[0.]))
    match=pd.DataFrame(evaluate('FR30_farm',X,a['hours'],20,configs,'off',False))
    out=[]
    for q,p,e,eta,_ in configs:
        l,u=get(q)
        lb,ub=get(q-p)
        la,ua=get(q+p)
        C1,C2=eta*np.maximum(0,l-ua),eta*np.clip(u-la,0,p)
        D1,D2=np.maximum(0,p+l-ub)/eta,np.clip(p+u-lb,0,p)/eta
        C=eta*np.clip(X-q,0,p).mean(1)
        D=np.clip(q-X,0,p).mean(1)/eta
        assert np.all(C1<=C+1.e-10) and np.all(C2>=C-1.e-10)
        assert np.all(D1<=D+1.e-10) and np.all(D2>=D-1.e-10)
        lo=meters(C1,D1,R,e,eta)[0]*1000/h
        hi=meters(C2,D2,R,e,eta)[1]*1000/h
        cl,cu=np.array(meters(C,D,R,e,eta))*1000/h
        out.append(dict(K_low=lo,K_high=hi,exactC_low=cl,exactC_high=cu))
    A=pd.concat([match,pd.DataFrame(out)],axis=1)
    A.to_csv(OUT/'offgrid.csv',index=False)
    for l,u in [('lower','upper'),('K_low','K_high'),('exactC_low','exactC_high')]:
        assert np.all((A[l]<=A.ref+1.e-8)&(A[u]>=A.ref-1.e-8))
        print(l,(A[l]>=10).sum(),(A[u]<10).sum(),(A[u]-A[l]).mean())
    # Common native resolution check. French nonoverlapping 10 min averages.
    rows=list(evaluate('FR30_farm',X.reshape(-1,6,10).mean(2),a['hours'],60,itertools.product(Q,P,E,[.95],[0.]),'common',False))
    d=pd.DataFrame(rows)
    print('coarsened', (d.lower>=10).sum(),(d.upper<10).sum(),(d.ref>=10).sum(),(d.upper-d.lower).mean())
    d.to_csv(OUT/'common.csv',index=False)
if __name__=='__main__':offgrid()


