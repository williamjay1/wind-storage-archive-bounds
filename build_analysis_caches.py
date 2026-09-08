"""Rebuild thin caches from original source files without modifying originals."""
from pathlib import Path
import argparse,csv,io,zipfile
import runtime_compat
import pandas as pd
p=argparse.ArgumentParser()
p.add_argument('--kelmarsh-2016',type=Path,required=True)
p.add_argument('--kelmarsh-2019',type=Path,required=True)
p.add_argument('--smarteole-csv',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--compare',type=Path)
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
(a.output/'kelmarsh').mkdir(exist_ok=True)
for year,path in [(2016,a.kelmarsh_2016),(2019,a.kelmarsh_2019)]:
 with zipfile.ZipFile(path) as z:
  for member in z.namelist():
   if not member.endswith('.csv') or Path(member).name.startswith('Status_'):continue
   unit=member.split('_Kelmarsh_')[1].split('_')[0]
   columns=None
   with z.open(member) as f:
    for line in io.TextIOWrapper(f,encoding='utf-8-sig'):
     if line.startswith('# Date and time,'):
      columns=next(csv.reader([line.removeprefix('# ')]));break
   if columns is None:raise ValueError(member)
   with z.open(member) as f:d=pd.read_csv(f,comment='#',names=columns,usecols=['Date and time','Power (kW)'])
   d['Date and time']=pd.to_datetime(d['Date and time'],utc=True)
   d=d[['Date and time','Power (kW)']]
   name=Path('kelmarsh')/f'kelmarsh_{unit}_{year}.parquet'
   d.to_parquet(a.output/name,index=False)
   if a.compare:pd.testing.assert_frame_equal(d,pd.read_parquet(a.compare/name))
cols=['time']+[f'active_power_{i}_{tag}' for i in range(1,8) for tag in ['avg','min','max','count']]
d=pd.read_csv(a.smarteole_csv,usecols=cols);d['time']=pd.to_datetime(d.time,utc=True)
name='smarteole_power_1min.parquet';d.to_parquet(a.output/name,index=False)
if a.compare:pd.testing.assert_frame_equal(d,pd.read_parquet(a.compare/name))
print('PASS: rebuilt 13 caches'+(' and verified exact dataframe equality' if a.compare else ''))
