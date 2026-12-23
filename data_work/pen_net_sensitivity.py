"""Selection check for UK farms, where low wind can lead to consumption.

Require complete and finite simultaneous turbine readings. Use the site
sum when nonnegative, leaving negative unit readings in that sum. As in
the primary case, retain only complete hours and restart after data gaps.
"""
import argparse
from pen_build import read_unit, FILES, check, HERE
from build_series import np,pd,complete_hours
from pathlib import Path
import zipfile

def main(raw,uk,out):
    out.mkdir(exist_ok=True,parents=True)
    farms={}
    for year in (2016,2019):
        ts=[]
        for i in range(1,7):
            f=pd.read_parquet(uk/'kelmarsh'/f'kelmarsh_{i}_{year}.parquet')
            ts.append(pd.Series(f['Power (kW)'].to_numpy(),index=pd.to_datetime(f['Date and time'],utc=True)))
        farms['UK'+str(year)]=ts
    units=[]
    for f in FILES:
        if not f.endswith('.zip'):continue
        check(raw/f)
        with zipfile.ZipFile(raw/f) as z:
            for fn in z.namelist():
                if not fn.startswith('Turbine_Data_'):continue
                t,kw=read_unit(z,fn)
                units.append(pd.Series(kw.to_numpy(),index=t))
    assert len(units)==14
    farms['PEN2019']=units
    rows=[]
    for name,tables in farms.items():
        assert all(t.index.is_unique and not t.index.isna().any() for t in tables)
        d=pd.concat(tables,axis=1,join='inner').sort_index()
        p=d.mean(axis=1,skipna=False).reset_index(drop=True)
        s=complete_hours(pd.Series(d.index),p,6,True)
        X=s.to_numpy().reshape(-1,6)
        h=s.index[::6].tz_convert(None).to_numpy(dtype='datetime64[h]')
        starts=np.r_[0,np.flatnonzero(np.diff(h).astype(int)>1)+1]
        z=np.load(HERE/'series'/(name+'_farm.npz'))
        ix=np.searchsorted(h,z['hours'])
        np.testing.assert_array_equal(h[ix],z['hours'])
        np.testing.assert_allclose(X[ix],z['X'],atol=1.e-12,rtol=0.)
        np.savez_compressed(out/(name+'_farm.npz'),X=X,hours=h,starts=starts)
        rows.append(dict(site=name,hours=len(h),runs=len(starts),original=len(ix),
            mean_pu=X.mean(),original_mean_pu=z['X'].mean(),additional=len(h)-len(ix)))
    d=pd.DataFrame(rows)
    d.to_csv(out/'net_qc.csv',index=False)
    print(d.to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--datasets',type=Path,default=HERE/'legacy'/'datasets')
    p.add_argument('--output',type=Path,default=HERE/'pen_alternate')
    a=p.parse_args()
    main(a.raw,a.datasets,a.output)
