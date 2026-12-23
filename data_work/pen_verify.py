"""Independent check of every source point and the synchronous farm matrix.

The check assumes the 2019 source rows are in strict calendar order and
fails if an irregular timestamp or any missing row is detected. In contrast,
the primary parser validates timestamps before grouping them by hour.
"""
from pathlib import Path
import numpy as np
import csv, io, zipfile, argparse, json
from pen_acquire import FILES, check
HERE=Path(__file__).resolve().parent
def verify(raw,series,report):
    expected=np.arange(np.datetime64('2019-01-01T00:00'),np.datetime64('2020-01-01T00:00'),np.timedelta64(10,'m'))
    tstrings=[str(t).replace('T',' ')+':00' for t in expected]
    units=[]
    for f in FILES:
        if not f.endswith('.zip'):continue
        with zipfile.ZipFile(raw/f) as z:
            for fn in z.namelist():
                if not fn.startswith('Turbine_Data_'):continue
                with z.open(fn) as rawcsv:
                    stream=io.TextIOWrapper(rawcsv,encoding='utf-8-sig',errors='replace',newline=None)
                    header=next(line for line in stream if line.startswith('# Date and time,'))
                    col=next(csv.reader([header.removeprefix('# ')])).index('Power (kW)')
                    x=[]
                    for line in stream:
                        if not line.strip():continue
                        if '"' in line:
                            fields=next(csv.reader([line]))
                        else:
                            fields=line.split(',',col+1)
                        assert fields[0]==tstrings[len(x)]
                        x.append(float(fields[col]) if fields[col] else np.nan)
                    assert len(x)==len(expected)
                    units.append(x)
    assert len(units)==14
    X=np.asarray(units,dtype=float).reshape(14,-1,6)
    mask=np.all(np.isfinite(X)&(X>=0),axis=(0,2))
    agg=X[:,mask,:].sum(axis=0)/28700.
    hours=expected[::6].astype('datetime64[h]')[mask]
    z=np.load(series/'PEN2019_farm.npz')
    np.testing.assert_array_equal(hours,z['hours'])
    np.testing.assert_allclose(agg,z['X'],atol=1.e-12,rtol=0.)
    starts=np.flatnonzero(mask & ~np.r_[False,mask[:-1]])
    np.testing.assert_array_equal(np.searchsorted(np.flatnonzero(mask),starts),z['starts'])
    check=dict(turbines=len(units),observations_per_turbine=len(expected),hours=len(hours),runs=len(starts),max_abs_error=float(abs(agg-z['X']).max()))
    (report/'pen_recheck.json').write_text(json.dumps(check,indent=2))
    print(check)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--series',type=Path,default=HERE/'series')
    p.add_argument('--report',type=Path,default=HERE/'pen_results')
    args=p.parse_args()
    verify(args.raw,args.series,args.report)
