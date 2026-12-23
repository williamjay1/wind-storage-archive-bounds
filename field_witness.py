"""Construct feasible histories for France, q=P=E=0.5. Both endpoints of the
ordinary records. Rebuild without using the observed order within a block.
The upper routine here applies to this example where the frontier is single."""
from pathlib import Path
import numpy as np,pandas as pd,sys
sys.path.insert(0,str(Path(__file__).parent/'math_review'))
from check_oracle import minimum_side,largest_profiles,cd,permute_no_early_loss,replay,same_summary
from bounds import summaries
def construct(blocks):
    q=p=e=.5
    eta=.95
    dt=1/60
    def totals(w):
        return list(map(sum,zip(*(cd(z,q,p,eta,dt) for z in w))))
    def play(w,s):
        return replay(w,q,p,e,eta,s,dt)
    suffix=[]
    a=b=0.
    for block in blocks[::-1]:
        pc,pd0=[minimum_side(block,q,p,eta,dt,sign) for sign in [1,-1]]
        suffix.append((a,b,pc,pd0))
        a,b=min(b,a+totals(pc)[0]),min(a+e,b+totals(pd0)[1])
    yl=yu=sl=su=0.
    lower=[];upper=[]
    for block,(a,b,pc,pd0) in zip(blocks,suffix[::-1]):
        def value(w):
            r,z=play(w,sl)
            return r+min(a+z,b)
        w=min((sorted(x,reverse=rev) for x in (pc,pd0) for rev in (False,True)),key=value)
        same_summary(block,w)
        r,sl=play(w,sl)
        yl+=r
        lower.append(w)
        options=list(largest_profiles(block,q,p,eta,dt))
        pairs=np.array(list(map(totals,options)))
        idx=pairs.sum(axis=1).argmax()
        assert np.all(pairs[idx]>=pairs.max(axis=0)-1e-10)
        z=permute_no_early_loss(options[idx],q,p,e,eta,su,dt)
        same_summary(block,z)
        r,su=play(z,su)
        yu+=r
        upper.append(z)
    return lower,upper,yl*eta,yu*eta
def main():
    data=np.load("data_work/series/FR30_farm.npz")
    ref=pd.read_csv("results/FR30_farm.csv").query('kind=="main" and q==.5 and P==.5 and E==.5')
    rows=[]
    for m in [10,60]:
        X=data['X']
        low=[];high=[]
        lo=hi=0.
        for run in np.split(X,data['starts'][1:]):
            a,b,l,u=construct(run.reshape(-1,m))
            low.extend(a);high.extend(b)
            lo+=l;hi+=u
        T=summaries(X.reshape(-1,m))
        err=max(abs(T-summaries(np.asarray(y))).max() for y in [low,high])
        assert err<1.e-10
        lo*=1000/len(X)
        hi*=1000/len(X)
        r=ref[ref.minutes==m].iloc[0]
        print(m,lo,hi,err,abs(lo-r.lower),abs(hi-r.upper))
        assert abs(lo-r.lower)<1.e-8 and abs(hi-r.upper)<1.e-8
        np.savez_compressed('results/witness_'+str(m)+'.npz',low=np.array(low).reshape(X.shape),high=np.array(high).reshape(X.shape),hours=data['hours'],starts=data['starts'])
        rows.append(dict(minutes=m,lower=lo,upper=hi,summary_error=err,lower_error=abs(lo-r.lower),upper_error=abs(hi-r.upper)))
    pd.DataFrame(rows).to_csv('results/witness.csv',index=False)
if __name__=='__main__':main()
