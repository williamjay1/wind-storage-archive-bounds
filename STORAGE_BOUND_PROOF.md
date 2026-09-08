# Mathematical working proof: summary-compatible storage delivery

Status: internal derivation requiring independent critical review and prior-art comparison. Numerical checks accompany it; none establishes novelty by itself.

## Scope and dispatch

Production x_t is nonnegative and may be curtailed. Export is bounded by q; charging and discharging power are bounded by P; usable stored energy lies in [0,E]. One-way efficiency eta lies in (0,1]. Time step dt is constant within a block. All delivered energy has the same positive value; no grid charging, ramp constraint or degradation cost. Unused terminal state has zero salvage value.

For one observation define base export b_t=dt min(x_t,q), potential state increment c_t=eta dt min((x_t-q)_+,P), and potential state withdrawal d_t=dt min((q-x_t)_+,P)/eta. At most one of c_t,d_t is positive. Greedy operation charges any surplus to capacity and uses stored energy for any current deficit up to its power limit. A forward exchange argument justifies this policy: delaying a discharge cannot increase total equal-valued delivery, and accepting otherwise curtailed surplus cannot decrease future achievable delivery. Moving a feasible discharge earlier frees capacity; moving an otherwise unused charge earlier does not displace a more valuable energy unit. Efficiency losses discourage charging below the export limit. The result also follows from the elementary Bellman update when continuation values are nondecreasing with slopes between zero and eta: discharge now is worth eta per unit state, at least its continuation value; free surplus charging weakly helps.

This is not an arbitrage result. For arbitrary initial state use a free terminal state with zero salvage. For initial state zero, the same optimal delivered value is available with terminal state zero by omitting charges that only supply unused terminal energy.

## Lemma: two orders suffice for a fixed multiset

Let B=sum b_t, C=sum c_t and D=sum d_t. For any order, the state follows reflection of increments c_t-d_t at zero and E. Write O for cumulative rejected charge in state-energy units and U for cumulative unserved potential withdrawal. Then final state is z=s+C-D-O+U and delivery is B+eta(D-U).

For any nondecreasing continuation V that is eta-Lipschitz, the total value

F(U,O)=B+eta(D-U)+V(s+C-D-O+U)

is nonincreasing separately in U and O wherever state is feasible: increasing U reduces immediate delivery by eta times its increase and adds at most that much continuation value; increasing O cannot increase V.

For every ordering, at least one of the following two grouped orderings has both U and O at least as large:

* C then D: all positive increments precede all negative increments. Its overflow is O_CD=(s+C-E)_+; its unserved withdrawal is U_CD=(D-min(E,s+C))_+.
* D then C: all negative increments precede all positive increments. Its unserved withdrawal is U_DC=(D-s)_+; its overflow is O_DC=(max(0,s-D)+C-E)_+.

Proof of domination: if the first strictly positive boundary loss is overflow, the state at that instant is E, with no prior unserved withdrawal. All subsequent unserved withdrawal is at most (D_remaining-E)_+, which is at most (D-E)_+. Overflow implies s+C>E, so the last bound equals U_CD. Total overflow cannot exceed (s+C-E)_+, because removing all withdrawals can only increase rejected charge. Thus CD dominates both losses. If the first positive boundary loss is unserved withdrawal, the state is zero and there was no prior overflow. All later overflow is at most (C_remaining-E)_+, at most (C-E)_+. Unserved withdrawal implies D>s, making that bound O_DC. Total unserved withdrawal is at most (D-s)_+. Thus DC dominates. If no loss occurs, either grouped order dominates the zero pair.

Consequently min over all orders of delivery plus V(final state) equals the minimum of CD and DC. Within each sign group the increments commute. This is stronger than a numerical two-sort hypothesis and avoids factorial enumeration. State-energy power clipping has already been incorporated in c_t,d_t, so variable magnitudes within sign groups do not alter the argument.

## Moment vertices

For n equal-duration observations with given mean m and attained extrema a,b, the admissible set is a union of bounded simplices obtained by fixing one coordinate to a and another to b. The optimal full-horizon delivered value is concave in the generation vector and initial state: feasible dispatches combine linearly, their generation constraints have affine right sides, and the objective is linear. A minimum over each simplex occurs at a vertex, with all but at most one coordinate at a or b. All vertices have the same multiset, up to permutation.

For b>a set w=n(m-a)/(b-a), k=min(floor(w),n-1), rho=w-k. The multiset has k copies of b, one a+rho(b-a), and n-k-1 copies of a. Consistency with attained extrema requires 1<=w<=n-1, with the obvious constant-vector case treated separately. When rho=0, the intermediate coordinate is a. Floating-point tolerance must not silently repair inconsistent input beyond documented roundoff.

The two-order lemma therefore reduces the worst block profile to two transitions computed from B,C,D for that multiset. Only three distinct power values and their counts are needed. Complexity does not grow factorially with n.

## Backward recursion and certified interpolation

For independently constrained block summaries, the exact worst achievable full-horizon value is the infimum over all compatible profiles of their optimal delivered value. It is concave and nondecreasing in initial state, with Lipschitz constant eta. Greedy dispatch is optimal for each fixed full trajectory, so the backward recursion can minimize the two block transitions without swapping a nontrivial controller max with the adversary min.

Starting with V_terminal=0, evaluate those transitions at a state grid. If the continuation values at grid nodes are lower bounds, straight-line interpolation is also a lower bound because the exact continuation is concave. The interpolated function is concave, nondecreasing and eta-Lipschitz when the node values arise from this recursion (subject to roundoff checks). The two-order lemma applies. Induction therefore yields a lower bound at initial state zero for every compatible full trajectory. This lower bound includes state discretization conservatism; no sharpness claim is made for a finite grid.

An upper bound follows by jointly optimizing production and dispatch subject to block sums and coordinate bounds. Omitting the requirement that extrema be attained is a relaxation, so its maximum bounds every admissible trajectory's optimal delivery. It need not be sharp for the original set. Observed full-data optimal delivery must lie between the lower and upper bounds.

For the present model this relaxed upper value equals dispatch on block means. Averaging any fine feasible dispatch over a block preserves power limits, generation feasibility, energy balance and the endpoint states. It therefore produces a coarse feasible solution. Conversely, choose the constant mean as every fine production value, and repeat each coarse charge/discharge/export decision uniformly inside the block. Intermediate states linearly interpolate between feasible endpoints, preserving state bounds. Thus the two relaxed optimal values coincide. This relies on linear energy balance, uniform limits and efficiencies and no additional ramp/chronology constraints. It does not assert that the constant production vector attains the recorded extrema. Thirty synthetic LP comparisons at 6, 60 and 600 points per block check the equivalence numerically.

## Constructive numerical precision certificate

Store the backward grid functions. Starting from the actual state zero, at each block choose the CD or DC branch minimizing its immediate reward plus the interpolated next grid function. This selects an actual ordering of the admissible vertex multiset. Forward evaluation of the selected orders yields a compatible trajectory value W. If L is the interpolated lower bound and J_min the exact worst trajectory value, then L <= J_min <= W. Thus W-L is a computable upper bound on discretization conservatism. W is not the upper bound on all possible delivered energy; it is an upper bound on the minimum. Keep these quantities distinct. Sixty tests reconstruct the fine ordered values and confirm W with an independent LP.

## Claims still requiring audit

Check the exchange/Bellman dispatch proof, boundary-loss domination including degenerate/tied inputs, fixed-sum concavity, extrema anchoring, and interpolation. Compare with classical dam/inventory reflection and robust storage literature. Do not claim a new general theorem without that comparison. All results are identification bounds for the specified recorded-resolution model, not forecasts or independent measurements of unobserved available power.
