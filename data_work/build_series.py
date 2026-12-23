"""Build matched, gap-aware UTC series from the 13 v1.1.0 data tables.
The normalised values retain nonnegative overshoots above nameplate.
Use --datasets to select the parent folder of kelmarsh/ and SMARTEOLE parquet.
"""
from pathlib import Path
import argparse, csv, hashlib, os, platform
if os.name == 'nt':
    def wmi_unavailable(*args, **kwargs):
        raise OSError("WMI disabled for this process")
    platform._wmi_query=wmi_unavailable
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
def complete_hours(t, kw, n, eligible):
    ts=pd.to_datetime(t,errors='coerce',utc=True)
    pu=pd.to_numeric(kw,errors='coerce')/2050.
    valid=(eligible & np.isfinite(pu) & (pu>=0) & ts.notna()
           & ~ts.duplicated(keep=False) & (ts==ts.dt.floor(f'{60//n}min')))
    f=pd.DataFrame({'time':ts, 'x':pu, 'valid':valid, 'hour':ts.dt.floor('h')})
    g=f.groupby('hour').valid.agg(['size','sum'])
    good=g.index[(g['size']==n)&(g['sum']==n)]
    out=f.loc[f.hour.isin(good)].sort_values('time')
    assert len(out)==len(good)*n
    return out.set_index('time').x

def build(source, target):
    target.mkdir(exist_ok=True,parents=True)
    rows=[]
    def save(name, units, n):
        farm=pd.concat(list(units.values()),axis=1,join='inner').mean(axis=1)
        for label,s in {**units,'farm':farm}.items():
            utc=s.index.tz_convert(None).to_numpy(dtype='datetime64[m]')
            hours=utc[::n].astype('datetime64[h]')
            X=s.to_numpy(dtype=np.float64).reshape(-1,n)
            check=hours[:,None]+(np.arange(n)*(60//n)).astype('timedelta64[m]')[None,:]
            np.testing.assert_array_equal(check.ravel(),utc)
            d=np.diff(hours).astype(int)
            assert np.all(d>=1)
            starts=np.r_[0,np.flatnonzero(d>1)+1] if len(hours) else np.array([],dtype=int)
            lens=np.diff(np.r_[starts,len(hours)])
            key=f'{name}_{label}'
            np.savez_compressed(target/f'{key}.npz',X=X,hours=hours,starts=starts)
            rows.append(dict(series=key,hours=len(hours),runs=len(starts),longest=lens.max(initial=0),
                median_run=np.median(lens) if len(lens) else 0,
                hours_in_runs_ge24=lens[lens>=24].sum(),hours_in_runs_ge72=lens[lens>=72].sum(),
                first_start_utc=str(hours[0]) if len(hours) else '',
                last_start_utc=str(hours[-1]) if len(hours) else '',interior_gap_hours=int((d-1).sum()),
                mean_pu=X.mean() if len(hours) else '',max_pu=X.max(initial=0),above_nameplate=int((X>1).sum()),
                X_sha256=hashlib.sha256(X.tobytes()).hexdigest()))
    for yr in [2016,2019]:
        units={}
        for i in range(1,7):
            f=pd.read_parquet(source/f'kelmarsh/kelmarsh_{i}_{yr}.parquet')
            units[str(i)]=complete_hours(f['Date and time'],f['Power (kW)'],6,True)
        save(f'UK{yr}',units,6)
    f=pd.read_parquet(source/'smarteole_power_1min.parquet')
    for threshold in [30,54]:
        units={}
        for i in range(1,8):
            units[str(i)]=complete_hours(f.time,f[f'active_power_{i}_avg'],60,
                                         f[f'active_power_{i}_count']>=threshold)
        save(f'FR{threshold}',units,60)
    with (target/'series_qc.csv').open('w',newline='',encoding='utf-8') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(*(r for r in rows if r['series'].endswith('farm')),sep='\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--datasets',type=Path,default=HERE/'legacy'/'datasets')
    p.add_argument('--output',type=Path,default=HERE/'series')
    a=p.parse_args()
    build(a.datasets,a.output)
