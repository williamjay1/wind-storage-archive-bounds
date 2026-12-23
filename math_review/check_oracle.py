"""Independent short-horizon endpoint checks, including explicit chronologies.

Run python exact_oracle.py before this file. No production code is imported.
Backwards scalar recursion for minimum, forwards enumeration over all count
paths for maximum. The latter is intended only for small tests.
"""
from pathlib import Path
import itertools, json
from exact_oracle import np


def cd(x,q,P,eta,dt):
    return min(P,max(0.,x-q))*eta*dt, min(P,max(0.,q-x))*dt/eta


def replay(x,q,P,E,eta,s0,dt):
    y = 0.
    for el in x:
        c,d = cd(el,q,P,eta,dt)
        s0 = min(E,s0+c)
        r = min(s0,d)
        s0 -= r
        y += r
    return y,s0


def minimum_side(x,q,P,eta,dt,sign):
    # sign +1 charge and -1 discharge, in state units.
    if len(x)<3:
        return x
    v = [sign*(z-q) for z in x]
    lo,hi = min(v),max(v)
    m,S = len(x)-2,sum(v)-lo-hi
    w = max(lo,0.)
    if S<=m*w:
        p = [lo,hi]+[S/m]*m
    else:
        p = [lo,hi]
        for j in range(m-1,-1,-1):
            t = min(hi,S-j*w)
            p.append(t)
            S -= t
    return [q+sign*z for z in p]


def same_summary(x,w):
    assert len(x)==len(w)
    for f in [sum,min,max]:
        assert abs(f(x)-f(w))<1.e-10


def minimum(X,q,P,E,eta,s0,dt):
    a=b=0.
    W=[]
    for x in X[::-1]:
        pc,pd = (minimum_side(x,q,P,eta,dt,sign) for sign in [1,-1])
        C = sum(cd(z,q,P,eta,dt)[0] for z in pc)
        D = sum(cd(z,q,P,eta,dt)[1] for z in pd)
        W.append((a,b,pc,pd))
        a,b = min(b,a+C),min(a+E,b+D)
    target = min(a+s0,b)
    y = 0.
    for x,(a,b,pc,pd) in zip(X,W[::-1]):
        def val(w):
            r,z = replay(w,q,P,E,eta,s0,dt)
            return r+min(a+z,b)
        w = min((sorted(p,reverse=rev) for p in (pc,pd) for rev in [False,True]),key=val)
        same_summary(x,w)
        r,s0 = replay(w,q,P,E,eta,s0,dt)
        y += r
    assert abs(target-y)<1.e-10
    return eta*y


def largest_profiles(x,q,P,eta,dt):
    l,u = min(x),max(x)
    m = len(x)-2
    if m<=0:
        yield x
        return
    S = sum(x)-l-u
    if u<=q or l>=q:
        yield [l,u]+[S/m]*m
        return
    for k in range(m+1):
        above = min(k*u, S-(m-k)*l)
        below = S-above
        if above+1.e-12<k*q or below>(m-k)*q+1.e-12:
            continue
        w = [l,u]+([above/k]*k if k else [])+([below/(m-k)]*(m-k) if m-k else [])
        same_summary(x,w)
        yield w


def permute_no_early_loss(w,q,P,E,eta,s0,dt):
    c = [z for z in w if z>=q]
    d = [z for z in w if z<q]
    out = []
    while c and d:
        rise = cd(c[-1],q,P,eta,dt)[0]
        if s0+rise<=E+1.e-12:
            s0 += rise
            out.append(c.pop())
        else:
            s0 -= cd(d[-1],q,P,eta,dt)[1]
            assert s0>=-1.e-11
            out.append(d.pop())
    return out+c+d


def maximum(X,q,P,E,eta,s0,dt,large):
    values = []
    for path in itertools.product(*(list(largest_profiles(x,q,P,eta,dt)) for x in X)):
        y=0.
        s=s0
        for x,w in zip(X,path):
            same_summary(x,w)
            C,D = map(sum,zip(*(cd(z,q,P,eta,dt) for z in w)))
            r = min(D,s+C)
            z = min(E,s+C-r)
            if large:
                hist = permute_no_early_loss(w,q,P,E,eta,s,dt)
                rh,zh = replay(hist,q,P,E,eta,s,dt)
                same_summary(x,hist)
                assert abs(r-rh)+abs(z-zh)<1.e-10
            y += r
            s = z
        values.append(y)
    return eta*max(values)


def permutations():
    # Test the constructive best-order proof at equality and above the threshold.
    NG=0
    worst=0.
    for n in [2,3,4,5,6]:
        for w in itertools.combinations_with_replacement([0.,.2,.4,.6,.8,1.],n):
            for q,P,eta in [(.5,.4,.75),(.2,.3,.95),(.6,.65,1.)]:
                dt=1/6
                c,d = zip(*(cd(z,q,P,eta,dt) for z in w))
                C,D = sum(c),sum(d)
                for E in [max(c)+max(d),1.25*(max(c)+max(d))]:
                    for s in [0.,.3*E,E]:
                        seq = permute_no_early_loss(w,q,P,E,eta,s,dt)
                        assert sorted(seq)==list(w)
                        r,z = replay(seq,q,P,E,eta,s,dt)
                        opt = min(D,s+C)
                        err = abs(opt-r)+abs(z-min(E,s+C-opt))
                        assert err<1.e-10
                        NG += 1
                        worst = max(worst,err)
    return NG,worst


def main():
    src = Path(__file__).with_name('cases.jsonl')
    rows = [json.loads(k) for k in src.read_text().splitlines()]
    stats = {'same_profile_pairs':len(rows),'large':sum(a['large'] for a in rows)}
    lower, upper, gap_small, replay_error, gaps = [], [], [], [], []
    for a in rows:
        args = {k:a[k] for k in ('X','q','P','E','eta','s0','dt')}
        val = minimum(**args)
        u = maximum(**args,large=a['large'])
        lower.append(abs(val-a['lower_milp']))
        gap = u-a['upper_milp']
        if a['large']:
            upper.append(abs(gap))
        else:
            gap_small.append(gap)
        replay_error += [a[k+'_replay_error'] for k in ['lower','upper']]
        gaps += [a[k+'_absolute_gap'] for k in ['lower','upper']]
    assert max(lower+upper+replay_error+gaps)<1.e-7 and min(gap_small)>-1.e-7
    n,err = permutations()
    stats.update(max_lower_error=max(lower),max_large_upper_error=max(upper),
                 max_achievability_error=max(replay_error),max_absolute_solver_gap=max(gaps),
                 small_upper_gaps_gt_1em7=sum(z>1.e-7 for z in gap_small),
                 max_small_upper_gap=max(gap_small),min_small_upper_gap=min(gap_small),
                 best_order_checks=n,max_best_order_error=err)
    print(json.dumps(stats,indent=2))
    Path(__file__).with_name('audit.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':
    main()

