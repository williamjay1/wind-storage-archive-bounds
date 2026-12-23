"""One set of nine values per hour for all 108 candidates. No extrema needed."""
from logging_test import *
def verify(name):
    x=np.load(DATA/(name+'.npz'))
    X=x['X']
    n=X.shape[1]
    assert X.min()>=0 and X.max()<=1.125
    K=np.column_stack([np.maximum(X-k/8,0.).mean(1) for k in range(9)])
    def call(k):
        assert k==int(k*8)/8
        if k<0:return K[:,0]-k
        if k>=1.125:return np.zeros(len(K))
        return K[:,int(k*8)]
    reset=np.zeros(len(K),bool)
    reset[x['starts']]=True
    a=pd.read_csv(OUT/(name+'_meters.csv')).query('minutes==60')
    rows=[]
    for r in a.itertuples():
        q,p=r.q,r.P
        C=.95*(call(q)-call(q+p))
        D=(p+call(q)-call(q-p))/.95
        lo,hi=np.array(meters(np.maximum(C,0),np.maximum(D,0),reset,r.E,.95))*1000/len(K)
        assert r.E>=p/n*(.95+1/.95)
        assert max(abs(lo-r.cl),abs(hi-r.cu))<1e-8
        rows.append(dict(site=name,q=q,P=p,E=r.E,lo=lo,hi=hi,diff=max(abs(lo-r.cl),abs(hi-r.cu))))
    return rows
if __name__=='__main__':
    out=[]
    for s in OUT.glob('*_farm_meters.csv'):
        out+=verify(s.stem[:-7])
    T=pd.DataFrame(out)
    print(T.groupby('site')['diff'].agg(['size','max']))
    T.to_csv(OUT/'shared.csv',index=False)

