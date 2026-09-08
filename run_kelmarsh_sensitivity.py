from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
from storage_adverse_witness import lower_and_witness
from storage_block import block_delivery
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
DATA=Path(__file__).resolve().parent/'datasets/kelmarsh'
rows=[]
for unit in range(1,7):
    d=pd.read_parquet(DATA/f'kelmarsh_{unit}_2019.parquet',columns=['Date and time','Power (kW)'])
    ts=pd.to_datetime(d['Date and time'],utc=True);p=pd.to_numeric(d['Power (kW)'],errors='coerce')/2050
    valid=ts.notna()&np.isfinite(p)&(p>=0)&~ts.duplicated(keep=False)&(ts.dt.minute%10==0)&(ts.dt.second==0)&(ts.dt.microsecond==0)
    f=pd.DataFrame({'t':ts,'p':p,'valid':valid});f['h']=f.t.dt.floor('h')
    g=f.groupby('h').agg(n=('p','size'),v=('valid','sum'),u=('t','nunique'))
    f=f[f.h.isin(g.index[(g.n==6)&(g.v==6)&(g.u==6)])].sort_values('t')
    X=f.p.to_numpy().reshape(-1,6);t=pd.DatetimeIndex(f.t.iloc[::6]);m,a,b=X.mean(1),X.min(1),X.max(1);n=np.full(len(m),6)
    runs=np.split(np.arange(len(X)),np.flatnonzero(np.diff(t.as_unit('ns').asi8)!=3600*10**9)+1)
    for energy in [.25,.5,1.]:
        for eta,grid in [(.95,65),(.95,257),(.95,1025),(.90,257),(1.,257)]:
            start=time.perf_counter();lower=upper=fine=witness=0.
            for r in runs:
                z=lower_and_witness(m[r],a[r],b[r],n[r],.5,.5,energy,eta=eta,grid_size=grid)
                lower+=z['lower'];witness+=z['compatible_witness']
                upper+=float(block_delivery(m[r],.5,.5,energy,eta=eta,dt=1.)[0])
                fine+=float(block_delivery(X[r].ravel(),.5,.5,energy,eta=eta)[0])
            tol=1e-7*max(1,abs(fine));assert lower<=fine+tol and fine<=upper+tol
            row={'unit':unit,'year':2019,'energy':energy,'eta':eta,'grid':grid,'hours':len(X),'lower':lower,'worst_compatible_witness':witness,'computational_gap':witness-lower,'fine_delivery':fine,'upper':upper,'seconds':time.perf_counter()-start}
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'kelmarsh_sensitivity.csv',index=False)
            print(f'unit={unit} energy={energy} eta={eta} grid={grid} gap={witness-lower:.8f}',flush=True)
print('COMPLETED',len(rows),'sensitivity cases',flush=True)
