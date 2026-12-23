"""Stress test for the production Pareto update.

The comparison enumerates every feasible count path, preserving its actual
state across blocks and replaying constructed permutations. Independently
maximizing charge and demand is a relaxation, included as a negative control.
Run after placing bounds.py in the parent folder.
"""
import json, sys
from pathlib import Path
from check_oracle import np, maximum, largest_profiles, cd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bounds import assess


def relaxed(X,q,P,E,eta,s0,dt):
    r = 0.
    for x in X:
        options = [list(map(sum,zip(*(cd(z,q,P,eta,dt) for z in w))))
                   for w in largest_profiles(x,q,P,eta,dt)]
        C,D = map(max,zip(*options))
        d = min(D,s0+C)
        r += d
        s0 = min(E,s0+C-d)
    return r*eta


def main():
    rng = np.random.default_rng(3581855)
    results = []
    for i in range(100):
        H,n = (4,8) if i%2 else (3,10)
        dt = 1/n
        q = float(rng.choice([.4,.5,.6]))
        P = float(rng.choice([.05,.10,.15]))
        eta = float(rng.choice([.8,.9,.95,1.]))
        # Narrow power caps create many simultaneous competing count paths.
        X = rng.uniform(q-.23,q+.23,(H,n))
        X[:,0],X[:,1] = q-.37,q+.37
        E = dt*P*(eta+1/eta)*rng.uniform(1.,8.)
        s0 = E*rng.uniform()
        args = X,q,P,E,eta,s0,dt
        lo,hi,front,exact = assess(*args)
        assert exact
        oracle = maximum(*args,large=True)
        relax = relaxed(*args)
        assert abs(hi-oracle)<1.e-10 and relax+1.e-10>=oracle
        results.append(dict(id=i,front=int(front),error=float(abs(hi-oracle)),relaxation_gap=float(relax-hi)))
    summary = dict(tests=len(results),largest_front=max(t['front'] for t in results),
                   multiple=sum(t['front']>1 for t in results),
                   max_error=max(t['error'] for t in results),
                   relaxation_gap_max=max(t['relaxation_gap'] for t in results),
                   relaxation_gap_gt_1em7=sum(t['relaxation_gap']>1.e-7 for t in results))
    print(json.dumps(summary,indent=2))
    Path(__file__).with_name('frontier.json').write_text(json.dumps(dict(summary=summary,results=results),indent=2)+'\n')


if __name__=='__main__':
    main()


