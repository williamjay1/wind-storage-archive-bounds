"""Feasible inner widths under illustrative ramp restrictions.

Preserve all original block endpoints and reset at gaps. Besides the original
series, use the internal reversal and either internal sort when feasible.
To allow the magnitudes to vary, preserve also one occurrence of each
extremum. Intersect the cones of slope R about these anchors and endpoints.
Clip lines with slopes -R, 0, R to these envelopes, translating each to the
observed block sum. All constructed traces are replayed in chronological order.
Report observed spans, not optimum widths. No external records are needed.
"""
from pathlib import Path
import numpy as np
import csv
root = Path(__file__).resolve().parent
eta = .95
q = P = .5


def replay(X,starts,E):
    y = 0.
    reset = set(starts)
    for h,w in enumerate(X.reshape(-1,60)):
        if h in reset:
            s = 0.
        for x in w:
            if x>q:
                s=min(E,s+eta*min(x-q,P)/60.)
            else:
                r=min(s,min(q-x,P)/(eta*60.))
                y+=r
                s-=r
    return y*eta*1000./len(X.reshape(-1,60))


def construct(X,R):
    h,n = X.shape
    xlo,xhi = X.min(1),X.max(1)
    ids=np.arange(n)
    ramps = R[:,None]
    low = np.broadcast_to(xlo[:,None],X.shape).copy()
    high = np.broadcast_to(xhi[:,None],X.shape).copy()
    for pos in [np.zeros(h,int),np.full(h,n-1),X.argmin(1),X.argmax(1)]:
        rng = ramps*np.abs(ids[None,:]-pos[:,None])
        v = X[np.arange(h),pos][:,None]
        low=np.maximum(low,v-rng)
        high=np.minimum(high,v+rng)
    assert (low<=X+1.e-12).all() and (high>=X-1.e-12).all()
    result = {'original':X}
    for key,interior in [('reverse',X[:,1:-1][:,::-1]),('up',np.sort(X[:,1:-1],1)),('down',np.sort(X[:,1:-1],1)[:,::-1])]:
        z = X.copy()
        z[:,1:-1]=interior
        bad=np.max(np.abs(np.diff(z,axis=1)),1)>R+1.e-13
        z[bad]=X[bad]
        assert np.array_equal(np.sort(z,1),np.sort(X,1))
        result[key]=z
    totals = X.sum(1)
    for sign,key in [(0,'flat'),(1,'increasing'),(-1,'decreasing')]:
        drift = sign*ramps*ids[None,:]
        l,r = (low-drift).min(1),(high-drift).max(1)
        for _ in range(60):
            mid = (l+r)/2
            y = np.clip(drift+mid[:,None],low,high)
            under=y.sum(1)<totals
            l,r=np.where(under,mid,l),np.where(under,r,mid)
        result[key]=y
    # The summaries and anchored endpoints are independently checked for
    # every generated block, including those outside the cap straddling set.
    for y in result.values():
        for f in [np.sum,np.min,np.max]:
            assert np.allclose(f(X,1),f(y,1),rtol=0.,atol=1.e-10)
        assert np.allclose(y[:,[0,-1]],X[:,[0,-1]],rtol=0.,atol=1.e-12)
        assert np.all(np.abs(np.diff(y,axis=1))<=ramps+1.e-12)
    return result


def main():
    a=np.load(root.parent/'data_work'/'series'/'FR30_farm.npz')
    series,starts=a['X'],a['starts']
    assert np.array_equal(starts,np.r_[0,np.flatnonzero(np.diff(a['hours']).astype(int)!=1)+1])
    jump = np.abs(np.diff(series.ravel()))
    jump[60*starts[1:]-1]=0.
    global_limit=jump.max()
    rows=[]
    for n in [5,10,15,30,60]:
        X=series.reshape(-1,n)
        block_limits=np.abs(np.diff(X,axis=1)).max(1)
        for label,R in [('global',np.full(len(X),global_limit)),('block',block_limits)]:
            W=construct(X,R)
            for E in [.25,.5,1.]:
                result={name:replay(w,starts,E) for name,w in W.items()}
                order=[result[k] for k in ['original','reverse','up','down']]
                rows.append(dict(minutes=n,limit=label,E=E,global_limit=global_limit,**result,
                    order_span=max(order)-min(order),minimum=min(result.values()),maximum=max(result.values()),
                    span=max(result.values())-min(result.values()),
                    min_key=min(result,key=result.get),max_key=max(result,key=result.get)))
    with (root/'ramp.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print('Global ramp',global_limit)
    for t in rows:
        print(t['minutes'],t['limit'],t['E'],*(round(t[k],5) for k in ['original','order_span','minimum','maximum','span']))


if __name__=='__main__':
    main()

