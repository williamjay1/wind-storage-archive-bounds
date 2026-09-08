"""Compatible adverse order and numerical bracket for the worst trajectory value."""
import numpy as np
from storage_summary_fast import extreme_block_totals

def lower_and_witness(means,minima,maxima,counts,cap,power,energy,eta=.95,grid_size=257,duration=1.):
    arrays=np.broadcast_arrays(means,minima,maxima,counts)
    totals=np.array([extreme_block_totals(m,a,b,n,cap,power,eta,duration) for m,a,b,n in zip(*arrays)])
    grid=np.linspace(0,energy,grid_size);H=len(totals)
    table=np.zeros((H+1,grid_size))
    def transition(s,C,D):
        ch=np.minimum(energy,s+C);cd=np.minimum(ch,D)
        dc=np.minimum(s,D)
        return cd,ch-cd,dc,np.minimum(energy,s-dc+C)
    for i in range(H-1,-1,-1):
        B,C,D=totals[i];cd,scd,dc,sdc=transition(grid,C,D)
        table[i]=np.minimum(B+eta*cd+np.interp(scd,grid,table[i+1]),B+eta*dc+np.interp(sdc,grid,table[i+1]))
    state=0.;witness=0.;orders=[]
    for i,(B,C,D) in enumerate(totals):
        cd,scd,dc,sdc=transition(state,C,D)
        choose_cd=eta*cd+np.interp(scd,grid,table[i+1])<=eta*dc+np.interp(sdc,grid,table[i+1])
        if choose_cd:state=scd;witness+=B+eta*cd;orders.append('CD')
        else:state=sdc;witness+=B+eta*dc;orders.append('DC')
    lower=float(table[0,0]);witness=float(witness)
    assert witness>=lower-1e-7*max(1,abs(witness))
    return {'lower':lower,'compatible_witness':witness,'worst_value_gap':witness-lower,'orders':orders}
