"""Attained finite-sample K bounds for an intermediate cap and on-grid edges."""
from logging_test import *
def half(X,q):
    n=X.shape[1]
    i=int(q*8)
    assert q==(i+.5)/8 and i in (2,4,6)
    assert X.min()>=0 and X.max()<=1.125
    K=np.column_stack([np.maximum(X-k/8.,0).mean(1) for k in range(9)]+[np.zeros(len(X))])
    S=-8*n*np.diff(K,axis=1)
    S=np.where(abs(S-S.round())<1.e-10,S.round(),S)
    assert np.all(np.diff(S,axis=1)<=1e-10)
    a=np.floor(S[:,i-1])
    b=np.ceil(S[:,i+1])
    v=S[:,i]
    assert np.all((b<=v+1.e-10)&(v<=a+1.e-10))
    low=K[:,i+1]+np.maximum(.5*b,v-.5*a)/(8*n)
    high=K[:,i+1]+(.5*np.floor(v)+np.maximum(0.,v-np.floor(v)-.5))/(8*n)
    # Construct and verify complete alternative block measurements for both endpoints.
    r=np.arange(1,n+1)
    Z=np.zeros_like(X)
    for k in range(9):Z+=np.clip(S[:,k,None]-r+1,0,1)/8
    Y=Z-np.clip(v[:,None]-r+1,0,1)/8+np.where(r<=b[:,None],1.,np.where(r>a[:,None],0.,((v-b)/np.maximum(1,a-b))[:,None]))/8
    for target,W in [(low,Y),(high,Z)]:
        for j in range(10):
            assert np.allclose(K[:,j],np.maximum(0.,W-j/8).mean(1),atol=1.e-11,rtol=0.)
        assert np.allclose(target,np.maximum(0.,W-q).mean(1),atol=1.e-11,rtol=0.)
    return low,high,K
def main():
    a=np.load(DATA/'FR30_farm.npz')
    X=a['X']
    h=len(X)
    R=np.zeros(h,bool)
    R[a['starts']]=True
    T=pd.read_csv(OUT/'offgrid.csv')
    rows=[]
    for q,g in T.groupby('q'):
        l,u,K=half(X,q)
        for t in g.itertuples():
            p,e=t.P,t.E
            assert 8*(q+p)==int(8*(q+p)) and 8*(q-p)==int(8*(q-p))
            left,right=[K[:,0]-v if v<0 else K[:,min(9,int(v*8))] for v in [q-p,q+p]]
            lo,hi=[meters(.95*np.maximum(0,v-right),np.maximum(0,p+v-left)/.95,R,e,.95)[j]*1000/h for j,v in enumerate([l,u])]
            assert t.K_low-1e-8<=lo<=t.exactC_low+1.e-8 and t.exactC_high-1.e-8<=hi<=t.K_high+1e-8
            rows.append(dict(q=q,P=p,E=e,L9=lo,U9=hi))
    T=T.merge(pd.DataFrame(rows),on=['q','P','E'])
    T.to_csv(OUT/'halfgrid.csv',index=False)
    print(len(T),(T.L9>=10).sum(),(T.U9<10).sum(),(T.U9-T.L9).mean(),((T.U9-T.L9)<(T.upper-T.lower)).sum())
    for z in [5,10,10.1,15,20]:
        print(z, [(int((T[l]>=z).sum()),int((T[u]<z).sum())) for l,u in [('lower','upper'),('K_low','K_high'),('L9','U9')]])
if __name__=='__main__':main()

