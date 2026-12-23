"""Independent continuous MILP checks of intermediate threshold identities.

The only constraints on the continuous x values are their common range
and the nine observed hinge means. Binary selectors represent individual
hinges exactly. Sort x to remove symmetry. No nearby count bounds are imposed
in the optimization. Validate the explicit endpoint witnesses separately.
"""
import json
from pathlib import Path
from exact_oracle import Model,np
STEP=1/8
U=9*STEP


def record(x):
    return np.maximum(np.asarray(x)[None,:]-STEP*np.arange(9)[:,None],0.).mean(1)


def solve(K,n,q,sign):
    m=Model()
    xs=[m.add(0,U) for _ in range(n)]
    for x,y in zip(xs,xs[1:]):
        m.le(0.,(y,1),(x,-1))
    m.eq(n*K[0],*((x,1) for x in xs))
    for j in range(1,10):
        threshold=STEP*j if j<9 else q
        terms=[]
        for x in xs:
            h=m.add(0,U-threshold,cost=0 if j<9 else sign)
            y=m.add(binary=True)
            m.le(0.,(h,1),(y,threshold-U))
            m.le(0.,(h,1),(x,-1),(y,threshold))
            m.le(threshold,(x,1),(h,-1))
            terms.append((h,1))
        if j<9:m.eq(n*K[j],*terms)
    opt=m.solve()
    z=opt.x[xs]
    y=opt.fun*sign/n
    gap=abs(opt.fun-opt.mip_dual_bound)/n
    summary_error=np.max(np.abs(record(z)-K))
    objective_error=abs(np.maximum(z-q,0).mean()-y)
    assert max(gap,summary_error,objective_error)<1.e-7 and z.min()>=-1.e-8 and z.max()<=U+1.e-8
    return y,z,gap,summary_error,objective_error


def exact(K,n,i):
    K=np.r_[K,0.]
    S=-np.diff(K)*n/STEP
    S=np.where(np.abs(S-np.rint(S))<1.e-10,np.rint(S),S)
    a=int(np.floor(S[i-1])) if i else n
    b=int(np.ceil(S[i+1])) if i<8 else 0
    assert 0<=b<=S[i]<=a<=n
    t=S[i]
    lower=K[i+1]+STEP*max(b/2.,t-a/2.)/n
    k=int(t)
    upper=K[i+1]+STEP*(k/2.+max(0.,t-k-.5))/n
    # Allocate each segment in descending rank order.
    Y=np.clip(S[:,None]-np.arange(n)[None,:],0.,1.)
    high=Y.sum(0)*STEP
    if a>b:
        Y[i,b:a]=(t-b)/(a-b)
    low=Y.sum(0)*STEP
    q=STEP*(i+.5)
    err=0.
    for z,ans in [(low,lower),(high,upper)]:
        err=max(err,np.abs(record(z)-K[:-1]).max(),abs(np.maximum(z-q,0.).mean()-ans))
    assert err<1.e-10
    return lower,upper,low,high,float(err)


def cases():
    rng=np.random.default_rng(814172)
    for k in range(144):
        n=(k//9)%8+1
        i=k%9
        if k<72:
            x=rng.uniform(0.,U,n)
        else:
            x=rng.uniform(STEP*i,STEP*(i+1),n)
            if k%4==0:x[:]=np.round(x*16.)/16.
            if k%7==0:x[0]=0.
            if k%11==0:x[-1]=U
        yield k,i,x


def main():
    rows=[]
    for k,i,x in cases():
        n=len(x)
        q=(i+.5)*STEP
        K=record(x)
        lo,hi,zl,zu,err=exact(K,n,i)
        row=dict(id=k,n=n,x=x.tolist(),q=q,K=K.tolist(),lower=lo,upper=hi,
                 lower_profile=zl.tolist(),upper_profile=zu.tolist(),witness_error=err)
        for key,sign,y in [('lower',1.,lo),('upper',-1.,hi)]:
            obj,z,gap,summary,consistency=solve(K,n,q,sign)
            assert abs(obj-y)<1.e-7,(k,key,obj,y)
            row[key+'_milp']=obj
            row[key+'_error']=abs(obj-y)
            row[key+'_milp_history']=z.tolist()
            row[key+'_agreement']=max(summary,consistency)
            row[key+'_gap']=gap
        rows.append(row)
    result={k:max(r[k] for r in rows) for k in ['lower_error','upper_error','witness_error','lower_agreement','upper_agreement','lower_gap','upper_gap']}
    result.update(cases=len(rows),open=sum(bool(r['upper']-r['lower']>1.e-7) for r in rows))
    print(json.dumps(result,indent=2))
    Path(__file__).with_name('half_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    Path(__file__).with_name('half_cases.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))


if __name__=='__main__':
    main()

