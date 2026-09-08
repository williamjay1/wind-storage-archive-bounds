# Exact closure theorem (new version)

Under the model and the extremal/two-order reductions in STORAGE_BOUND_PROOF.md, let b_h,C_h,D_h be the direct-delivery, potential-charge and potential-withdrawal totals of block h's attained-extrema vertex multiset. These totals already include duration and efficiency. E is usable stored energy and eta is the one-way efficiency.

**Theorem.** Set alpha_(H+1)=beta_(H+1)=0. Backwards in h, define

alpha_h = b_h + min(alpha_(h+1)+eta*C_h, beta_(h+1)),
beta_h = b_h + min(alpha_(h+1)+eta*E, beta_(h+1)+eta*D_h).

Then the exact minimum optimal delivery among all compatible fine histories, for every initial state 0<=s<=E, is V_h(s)=min(alpha_h+eta*s,beta_h). In particular the initially empty value is alpha_h. The invariant 0<=beta_h-alpha_h<=eta*E holds.

**Closure proof.** Write a,b for the next alpha,beta and suppress block indices. Assume a<=b<=a+eta*E. For CD put y=min(E,s+C), r=min(y,D). Immediate delivery plus continuation, excluding direct delivery, equals min(a+eta*y,b+eta*r). Since b>=a, this simplifies to min(a+eta*(s+C),a+eta*E,b+eta*D). For DC put r=min(s,D) and z=min(E,s-r+C). Its value is min(a+eta*(r+z),b+eta*r). The term a+eta*E+eta*r is dominated by b+eta*r, so the expression is min((a+eta*C)+eta*s,b+eta*s,b+eta*D). Taking the smaller order yields min(min(a+eta*C,b)+eta*s,a+eta*E,b+eta*D), which is the claimed update after adding direct delivery. Let a'=min(a+eta*C,b) and b'=min(a+eta*E,b+eta*D). We have a'<=b because C>=0, a'<=a+eta*E because b<=a+eta*E, and a'>=a. Thus 0<=b'-a'<=eta*E. Terminal values satisfy the invariant; backwards induction proves the result.

The preceding reduction is essential: a closure calculation alone would prove only a two-action problem. Concavity of optimal fixed-history delivery places a minimizing history at a vertex of each bounded simplex with attained extrema, all such vertices being permutations of one multiset. The two-order reflection lemma applies with the nondecreasing eta-Lipschitz continuation and reduces these permutations to CD/DC. This justifies the recursion over the full stated information set. There is no arbitrary exchange of min over histories and max over controls; greedy dispatch is optimal for every fixed history in this model.

**Attainment.** Save the two continuation parameters for each block. Starting from the given state, select the CD/DC branch attaining the smaller value and output the extremal multiset in the corresponding sign order. Both branches are actual permutations. Induction shows this history attains V_1(s). Evaluation requires O(H) arithmetic and O(1) auxiliary scalar memory when the summary inputs can be traversed backwards. Saving parameters/orders needs O(H) memory. Materializing all fine samples necessarily costs O(sum n_h) output work; it is not needed to compute the exact value or compressed order certificate. Summary construction from originally available observations is a separate O(sum n_h) preprocessing step.

**Initial state.** V_1(s)-V_1(0)=min(eta*s,beta_1-alpha_1). This is exact under the same zero-salvage terminal convention. Terminal state is free and bounded, not required to be zero in nonempty-initial-state LP checks.

**Limitations.** The theorem does not establish a sharp gain interval: no-storage delivery changes with the compatible generation multiset. It does not establish the sharp maximum with attained extrema either. Varying prices, grid charging, ramp constraints, degradation, required terminal state and history-dependent cross-block restrictions require a different proof/algorithm. A nonempty initial battery adds delivered energy that may have been charged before the observed period; that increment is not newly recovered wind energy.
