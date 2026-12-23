"""Independent continuous mixed integer tests for same-profile energy bounds.

Each x_t is continuous. Both extrema must be attained, positions unknown.
Lower oracle minimizes over fine histories and cuts in a serial battery flow
network. Upper oracle optimizes over fine histories and feasible dispatches.
No sample grid, extremal multiset, within-block ordering lemma, or block
recursion is used in either oracle. Energies are export MWh per installed MW.
Run: python exact_oracle.py [--N 160] [--out cases.jsonl].
"""
import argparse, json, os, platform, warnings
from pathlib import Path
if os.name == 'nt' and hasattr(platform, '_wmi_query'):
    def _no_wmi(*a, **k):
        raise OSError('Bypass WMI in this process only')
    platform._wmi_query = _no_wmi
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint


class Model:
    def __init__(self):
        self.var, self.rows = [], []

    def add(self, lo=0., hi=1., binary=False, cost=0.):
        self.var.append((lo, hi, int(binary), cost))
        return len(self.var)-1

    def le(self, rhs, *terms):
        self.rows.append((-np.inf, rhs, terms))

    def eq(self, rhs, *terms):
        self.rows.append((rhs, rhs, terms))

    def solve(self):
        lo, hi, integer, cost = np.asarray(self.var).T
        A = np.zeros((len(self.rows),len(self.var)))
        for i, (_,_,terms) in enumerate(self.rows):
            for j,a in terms:
                A[i,j] += a
        cons = LinearConstraint(A, [r[0] for r in self.rows], [r[1] for r in self.rows])
        # These HiGHS settings are forwarded by scipy.
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Unrecognized options detected')
            r = milp(cost, integrality=integer, bounds=Bounds(lo,hi), constraints=cons,
                     options={'mip_rel_gap':0.,'mip_abs_gap':1.e-10,
                              'mip_feasibility_tolerance':1.e-9, 'time_limit':90.})
        if not r.success:
            raise RuntimeError(r.message)
        return r


def solve(X,q,P,E,eta,s0,dt,maximize):
    m = Model()
    xs = []
    cut_prev = state_prev = None
    for block in X:
        a,b = min(block),max(block)
        xl, low, high = [], [], []
        for _ in block:
            x = m.add(a,b)
            xs.append(x)
            xl.append((x,1))
            if a < b:
                il,iu = m.add(binary=True),m.add(binary=True)
                m.le(b, (x,1), (il,b-a))
                m.le(-a, (x,-1), (iu,b-a))
                low.append((il,1))
                high.append((iu,1))
            if maximize:
                # The charge regime selects x>=q and permits charging only
                # from the surplus. The other regime fills export headroom.
                z = m.add(binary=True)
                c,d = m.add(0,P),m.add(0,P,cost=-dt)
                m.le(0, (c,1), (z,-P))
                m.le(P, (d,1), (z,P))
                m.le(max(0.,q-a)-q, (c,1), (x,-1), (z,max(0.,q-a)))
                m.le(q, (d,1), (x,1), (z,-max(0.,b-q)))
                state = m.add(0,E)
                terms = [(c,-eta*dt), (d,dt/eta), (state,1)]
                if state_prev is None:
                    m.eq(s0, *terms)
                else:
                    m.eq(0, *terms, (state_prev,-1))
                state_prev = state
            else:
                # Source side y=1 cuts potential withdrawal. Sink side y=0
                # cuts potential charge. v counts in delivered energy units
                # divided by dt. z=1 chooses to pay the power saturation cap.
                y,z = m.add(binary=True),m.add(binary=True)
                v = m.add(0,P,cost=dt)
                r = eta**2
                A,B = r*max(0.,b-q), max(0.,q-a)
                m.le(r*q, (x,r), (v,-1), (y,-A), (z,-A))
                m.le(-q+B, (x,-1), (v,-1), (y,B), (z,-B))
                m.le(0., (v,-1), (z,r*P), (y,-r*P))
                m.le(P, (v,-1), (z,P), (y,P))
                if cut_prev is None:
                    init = m.add(cost=eta*s0)
                    m.eq(1, (init,1), (y,1))
                else:
                    crossed = m.add(cost=eta*E)
                    m.le(0., (cut_prev,1), (y,-1), (crossed,-1))
                cut_prev = y
        m.eq(sum(block), *xl)
        if a<b:
            m.eq(1, *low)
            m.eq(1, *high)
    result = m.solve()
    W = result.x[xs].reshape(np.shape(X))
    optimum = float(result.fun)*(-1 if maximize else 1)
    # Check that the solver found an admissible sequence attaining its own
    # objective via direct forward simulation, including clipping at E and 0.
    X = np.asarray(X)
    for f in [np.min,np.max,np.sum]:
        assert np.allclose(f(X,1),f(W,1),rtol=0.,atol=1.e-7)
    state,delivered = s0,0.
    for x in W.ravel():
        if x>q:
            state = min(E, state+eta*dt*min(P,x-q))
        else:
            exp = min(state*eta,dt*min(P,q-x))
            delivered += exp
            state -= exp/eta
    assert abs(delivered-optimum)<1.e-7, (delivered,optimum)
    gap = abs(result.fun-result.mip_dual_bound)
    assert gap<1.e-7
    return optimum, W.tolist(), abs(delivered-optimum), gap


def examples(N=160):
    rng = np.random.default_rng(1283217)
    for i in range(N):
        # Continuous values in per unit, with ties and degenerate cases.
        H,n = [(1,4),(2,4),(3,3),(2,5),(1,6),(2,3),(2,2),(3,1),
               (1,5),(2,4),(1,6),(3,3),(2,5),(1,6),(2,4),(2,3)][i%16]
        X = rng.uniform(0.,1.15,(H,n))
        q = float(rng.choice([.2,.35,.5,.75,.9]))
        P = float(rng.choice([.1,.2,.3,.5,.75]))
        dt = float(rng.choice([1/6,1/4,1/12]))
        eta = float(rng.choice([.53,.81,.93,.95,1.]))
        if i%7==0:
            X = np.round(X,1)
        if i%17==0:
            X[0] = rng.uniform(0,1.15)
        if i%29==0:
            P = 0.
        if i%31==0:
            q = 0.
        E = dt*P*(eta+1/eta)*[1.2,1.,2.,.19,.47][i%5]
        if i%37==0:
            E = 0.
        s0 = E*[0.,0.,1.,float(rng.uniform())][i%4]
        yield dict(id=i,X=X.tolist(),q=q,P=P,E=E,eta=eta,s0=s0,dt=dt,
                   large=bool(E+1.e-12>=dt*P*(eta+1./eta)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--N',type=int,default=160)
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('cases.jsonl'))
    args = parser.parse_args()
    with args.out.open('w') as f:
        for a in examples(args.N):
            inp = {k:a[k] for k in ('X','q','P','E','eta','s0','dt')}
            for key, sign in [('lower',False),('upper',True)]:
                opt, W, err, gap = solve(**inp,maximize=sign)
                a[key+'_milp'] = opt
                a[key+'_history'] = W
                a[key+'_replay_error'] = err
                a[key+'_absolute_gap'] = float(gap)
            print(json.dumps(a),file=f,flush=True)
            if (a['id']+1)%10==0:
                print(a['id']+1,'pairs',flush=True)


if __name__=='__main__':
    main()

