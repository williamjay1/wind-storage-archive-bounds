# Main field validation protocol

Frozen 2026-09-08 before extending the unit 1 January development pilot. This is a dated analysis plan, not a preregistration. The mathematical method and all development outcomes already existed. No claims of outcome-blind method invention are made.

## Endpoint and population

Primary endpoint: deterministic containment of recorded-resolution optimal delivered energy by summary-only bounds, and the interval width relative to delivered energy. Co-primary practical endpoint: interval width for additional energy delivered by storage relative to the same trajectory without storage. Report both so that a small total-energy width cannot conceal poor identification of the storage contribution.

The population is the observed eligible operating periods, not lifetime output or unobserved available wind power. The storage and export constraints are hypothetical downstream engineering scenarios applied to recorded electrical production. No claim about historical curtailment recovery or controller effects.

## Kelmarsh expansion

Use every available cached turbine-year: turbines 1–6, 2016 and 2019, individually and all six synchronously aggregated. Six turbines are one site, not six independent sites. Keep unit 1 January 2019 marked as development overlap. Normalize individual power by 2050 kW and the complete six-turbine farm by 12300 kW. Do not cap measured power at nameplate.

Require finite, nonnegative power, unique UTC timestamps exactly on the 10-minute grid, and six observations in an aligned UTC hour. Exclude a whole hour if any condition fails. Count missing, duplicate, negative, irregular and excluded observations. No interpolation. Contiguous eligible hours form runs; initialize storage empty at each run and give unused terminal energy zero salvage. Report run lengths and hours so this reset convention is visible. Source timestamps remain the documented archive convention; regular hour grouping partitions six consecutive intervals.

## Scenario matrix

Primary full factorial: export cap 0.25, 0.50, 0.75 MW per MW nameplate; charge/discharge power 0.25, 0.50 MW/MW; usable energy 0.25, 0.50, 1.00 MWh/MW; one-way efficiency 0.95. These are scenarios, not fitted designs. State grid 257 points. Report every scenario. Refinement 65 versus 257 versus 1025 points on all individual units in 2019 at cap=power=0.5 and each energy size. Efficiency sensitivity 0.90 and 1.00 at these same central scenarios. No case selection by observed bound width.

## Comparators and checks

Compare the proposed dynamic lower bound to no-storage lower, reset-each-hour lower and the generic mean-path L1 perturbation bound. The shared upper is mean-path dispatch, with mathematical justification and independent LP verification. Exact recorded-resolution greedy dispatch is ground truth only for the stated engineering model; it is not observed battery operation. Check independent LP agreement on the first eligible 24-hour run from each turbine-year for all primary scenarios; if none exists use the longest run truncated to 24 hours. Include failure and zero-gain scenarios and use absolute widths where a relative denominator is zero.

Summaries retain mean, attained extrema and count. All methods use the same eligible periods and constraints. Timings separate summary formation, summary-only inference and full chronology. Do not claim full-information speedup without including direct greedy dispatch. Numerical containment tolerance is 1e-7 times max(1, absolute reference value). Report any violation without suppressing it.

## External validation

Attempt all publicly supplied high-frequency periods for Hill of Towie and SMARTEOLE; schema, units, license and timestamp QA must be verified before use. These are preselected by data availability and resolution, not favorable results. Preserve original downloads on E and process on D. If access remains unavailable, report the missing external validation; do not label within-site tests as independent-site generalization. Freeze source-specific inclusion details after schema inspection but before evaluating storage outcomes.

## Decisions

Containment alone is necessary but insufficient for paper viability. Formal proof, closest-method novelty comparison and practically informative storage-gain bounds remain separate gates. A weak gain interval or lack of independent validation must be reported and may require a narrower paper claim or rejection of this research direction. Do not change thresholds to make the method pass.
