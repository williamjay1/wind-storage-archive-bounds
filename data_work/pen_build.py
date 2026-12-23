"""Build a matched, synchronous Penmanshiel aggregate at ten minute resolution.
Usage: python -B pen_build.py --raw /folder/containing/two/zips/and/static/csv
Default outputs go next to this file under series and pen_results.
"""
import argparse,csv,io,zipfile,hashlib
from pathlib import Path
import json
from build_series import complete_hours, np, pd
from pen_acquire import FILES, check
HERE=Path(__file__).resolve().parent
def read_unit(z,member):
    with z.open(member) as f:
        lines=[]
        for line in io.TextIOWrapper(f,encoding='utf-8-sig',errors='replace'):
            lines.append(line)
            if line.startswith('# Date and time,'):
                cols=next(csv.reader([line.removeprefix('# ')]))
                break
        else: raise ValueError(f'Cannot parse header of {member}')
        assert '# Time zone: UTC' in ''.join(lines)
        assert '# Turbine type: Senvion MM82' in ''.join(lines)
    with z.open(member) as f:
        d=pd.read_csv(f,names=cols,comment='#',usecols=['Date and time','Power (kW)'],encoding_errors='replace')
    ts=pd.to_datetime(d['Date and time'],utc=True,errors='coerce')
    kw=pd.to_numeric(d['Power (kW)'],errors='coerce')
    assert ts.dropna().dt.year.eq(2019).all()
    return ts,kw

def build(raw,series,report):
    series.mkdir(parents=True,exist_ok=True)
    report.mkdir(parents=True,exist_ok=True)
    for name in FILES:check(raw/name)
    table=pd.read_csv(raw/'Penmanshiel_WT_static.csv').dropna(subset=['Title'])
    assert len(table)==14 and table['Rated power (kW)'].eq(2050).all() and table.Model.eq('MM82').all()
    ids=set(table.Title.str.split().str[-1])
    assert ids=={f'{i:02d}' for i in range(1,16) if i!=3}
    units={}
    rows=[]
    for name in FILES:
        if not name.endswith('.zip'):continue
        with zipfile.ZipFile(raw/name) as z:
            for member in sorted(z.namelist()):
                if not Path(member).name.startswith('Turbine_Data_Penmanshiel_'):continue
                unit=member.split('_Penmanshiel_')[1].split('_')[0]
                assert unit in ids and unit not in units
                ts,kw=read_unit(z,member)
                s=complete_hours(ts,kw,6,True)
                units[unit]=s
                rows.append(dict(unit=unit,source=member,rows=len(ts),duplicate_rows=int(ts.duplicated(keep=False).sum()),
                            invalid_timestamp=int(ts.isna().sum()),misaligned=int((ts!=ts.dt.floor('10min')).sum()),
                            nonfinite=int((~np.isfinite(kw)).sum()),negative=int((kw<0).sum()),
                            eligible_hours=len(s)//6,first_raw=str(ts.min()),last_raw=str(ts.max())))
                print('Loaded',unit,len(s)//6,flush=True)
    assert set(units)==ids
    df=pd.concat(units,axis=1,join='inner').sort_index()
    assert df.shape[1]==14 and df.index.is_unique and np.isfinite(df.to_numpy()).all()
    utc=df.index.tz_convert(None).to_numpy(dtype='datetime64[m]')
    hours=utc[::6].astype('datetime64[h]')
    expected=hours[:,None]+(np.arange(6)*10).astype('timedelta64[m]')[None,:]
    np.testing.assert_array_equal(expected.ravel(),utc)
    X=df.mean(axis=1).to_numpy(dtype=np.float64).reshape(-1,6)
    d=np.diff(hours).astype(int)
    starts=np.r_[0,np.flatnonzero(d>1)+1]
    lengths=np.diff(np.r_[starts,len(hours)])
    assert len(hours)>0 and np.all(d>=1)
    np.savez_compressed(series/'PEN2019_farm.npz',X=X,hours=hours,starts=starts)
    pd.DataFrame(rows).to_csv(report/'pen_unit_qc.csv',index=False)
    metadata=dict(series='PEN2019_farm',hours=len(hours),runs=len(starts),longest=int(lengths.max()),median_run=float(np.median(lengths)),
        hours_in_runs_ge24=int(lengths[lengths>=24].sum()),hours_in_runs_ge72=int(lengths[lengths>=72].sum()),
        first_start_utc=str(hours[0]),last_start_utc=str(hours[-1]),interior_gap_hours=int((d-1).sum()),
        mean_pu=X.mean(),max_pu=X.max(),above_nameplate=int((X>1).sum()),X_sha256=hashlib.sha256(X.tobytes()).hexdigest())
    pd.DataFrame([metadata]).to_csv(report/'pen_farm_qc.csv',index=False)
    (report/'pen_data.json').write_text(json.dumps(dict(doi='10.5281/zenodo.16807304',
      url='https://zenodo.org/records/16807304',creators=['Charlie Plumley','Roberta Takeuchi'],license='CC BY 4.0',
      date='2025-08-13',title='Penmanshiel wind farm data',files={name:dict(bytes=size,md5=md5) for name,(size,md5) in FILES.items()},
      turbine_ids=sorted(ids),power_kw=2050,farm=metadata),indent=2))
    print(metadata,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--series',type=Path,default=HERE/'series')
    p.add_argument('--report',type=Path,default=HERE/'pen_results')
    args=p.parse_args()
    build(args.raw,args.series,args.report)
