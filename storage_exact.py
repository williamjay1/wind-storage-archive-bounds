"""Exact worst delivery from attained block summaries, without a state grid.

Constant cap, symmetric power limit, fixed one-way efficiency, free
curtailment, no grid charging, and zero terminal salvage are required.
"""
import numpy as np
from storage_summary_fast import extreme_block_totals


def exact_from_totals(totals, energy, eta=.95, initial_state=0., witness=False):
    T = np.asarray(totals, dtype=float).reshape(-1, 3)
    if not (np.isfinite(energy) and energy >= 0 and 0 < eta <= 1
            and 0 <= initial_state <= energy):
        raise ValueError('Invalid energy, efficiency or initial state')
    if not np.all(np.isfinite(T)) or np.any(T < 0):
        raise ValueError('Invalid nonnegative energy totals')
    a = b = 0.
    table = np.zeros((len(T)+1, 2)) if witness else None
    for h in range(len(T)-1, -1, -1):
        base, charge, demand = T[h]
        a, b = (base + min(a + eta*charge, b),
                base + min(a + eta*energy, b + eta*demand))
        if witness:
            table[h] = a, b
    value = min(a + eta*initial_state, b)
    result = {'lower': float(value), 'intercept': float(a), 'ceiling': float(b)}
    if witness:
        state = float(initial_state)
        delivered = 0.
        orders = []
        for h, (base, charge, demand) in enumerate(T):
            charged = min(energy, state+charge)
            cd = min(charged, demand)
            scd = charged-cd
            dc = min(state, demand)
            sdc = min(energy, state-dc+charge)
            an, bn = table[h+1]
            choose_cd = eta*cd+min(an+eta*scd,bn) <= eta*dc+min(an+eta*sdc,bn)
            state = scd if choose_cd else sdc
            delivered += base + eta*(cd if choose_cd else dc)
            orders.append('CD' if choose_cd else 'DC')
        result.update(compatible_witness=float(delivered),
                      worst_value_gap=float(delivered-value), orders=orders,
                      final_state=float(state))
    return result


def exact_summary(means, minima, maxima, counts, cap, power, energy,
                  eta=.95, duration=1., initial_state=0., witness=False):
    if cap < 0 or power < 0 or duration <= 0 or not np.isfinite([cap,power,duration]).all():
        raise ValueError('Invalid cap, power or duration')
    arrays = np.broadcast_arrays(means, minima, maxima, counts)
    if not witness:
        if not (np.isfinite(energy) and energy >= 0 and 0 < eta <= 1
                and 0 <= initial_state <= energy):
            raise ValueError('Invalid energy, efficiency or initial state')
        a = b = 0.
        for m,lo,hi,n in zip(*(v.ravel()[::-1] for v in arrays)):
            base,charge,demand = extreme_block_totals(m,lo,hi,n,cap,power,eta,duration)
            a,b = base+min(a+eta*charge,b),base+min(a+eta*energy,b+eta*demand)
        return {'lower':float(min(a+eta*initial_state,b)),
                'intercept':float(a),'ceiling':float(b)}
    T = [extreme_block_totals(m,a,b,n,cap,power,eta,duration)
         for m,a,b,n in zip(*(v.ravel() for v in arrays))]
    return exact_from_totals(T,energy,eta,initial_state,witness)


def extremal_profile(mean, minimum, maximum, count):
    """Materialize one summary vertex; evaluation itself never needs this."""
    n = int(count)
    if n != count or n < 1:
        raise ValueError('Positive integer count required')
    # Reuse the summary feasibility checks, including attained extrema.
    extreme_block_totals(mean,minimum,maximum,n,1.,1.)
    if maximum == minimum:
        return np.full(n, mean)
    w = np.clip(n*(mean-minimum)/(maximum-minimum),1,n-1)
    k = int(np.floor(w))
    return np.r_[np.full(k,maximum),minimum+(w-k)*(maximum-minimum),
                 np.full(n-k-1,minimum)]


def lower_and_witness(means,minima,maxima,counts,cap,power,energy,
                      eta=.95,grid_size=None,duration=1.):
    """Compatibility wrapper. grid_size is ignored: no grid is used."""
    return exact_summary(means,minima,maxima,counts,cap,power,energy,
                         eta,duration,witness=True)


def robust_summary_lower(means,minima,maxima,counts,cap,power,energy,eta=.95,grid_size=None,duration=1.):
    return exact_summary(means,minima,maxima,counts,cap,power,energy,eta,duration)['lower']
