"""Fixed precision archive: affine error propagation, including K_0."""
from logging_test import *
def main():
    a=np.load(DATA/'FR30_farm.npz')
    X=a['X']
    h=len(X)
    R=np.zeros(h,bool)
    R[a['starts']]=True
    rows=[]
    for bits in (10,12,16,24):
        step=1.125/(2**bits-1)
        K=np.column_stack([np.maximum(X-k/8.,0).mean(1) for k in range(9)])
        V=np.rint(K/step)*step
        def call(k):
            if k<0:return V[:,0]-k
            if k>=1.125:return np.zeros(h)
            return V[:,int(k*8)]
        for q,p,e in itertools.product(Q,P,E):
            c=call(q)-call(q+p)
            d=p+call(q)-call(q-p)
            lo=meters(np.clip(c-step,0,p)*.95,np.clip(d-step,0,p)/.95,R,e,.95)[0]*1000/h
            hi=meters(np.clip(c+step,0,p)*.95,np.clip(d+step,0,p)/.95,R,e,.95)[1]*1000/h
            rows.append(dict(q=q,P=p,E=e,bits=bits,step=step,ql=lo,qu=hi))
    T=pd.DataFrame(rows).merge(pd.read_csv(OUT/'shared.csv').query('site=="FR30_farm"'),on=['q','P','E'])
    assert np.all(T.ql<=T.lo+1e-8) and np.all(T.qu>=T.hi-1e-8)
    print(T.groupby('bits').apply(lambda d:((d.ql>=10).sum(),(d.qu<10).sum(),(d.qu-d.ql).mean())))
    T.to_csv(OUT/'precision.csv',index=False)
if __name__=='__main__':main()

