from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import pandas as pd,numpy as np
OUT=Path(__file__).parent/'results'
k=pd.read_csv(OUT/'kelmarsh_main_validation.csv');s=pd.read_csv(OUT/'smarteole_main_validation.csv');r=pd.read_csv(OUT/'smarteole_resolution_validation.csv');g=pd.read_csv(OUT/'kelmarsh_sensitivity.csv')
assert [len(x) for x in [k,s,r,g]]==[252,270,72,90]
assert not k.duplicated(['unit','year','cap','power','energy']).any()
assert not s.duplicated(['unit','count_threshold','cap','power','energy']).any()
assert k.contains.all() and s.contains.all()
central=k[(k.year==2019)&(k.unit!='farm')&(k.cap==.5)&(k.power==.5)].copy();central['unit']=central.unit.astype(int)
joined=central.merge(pd.read_csv(OUT/'kelmarsh_exact_sensitivity.csv').query('eta == 0.95'),on=['unit','year','energy'],suffixes=('_main','_sensitivity'),validate='one_to_one')
for c in ['lower','upper','fine_delivery','hours']:
    assert np.allclose(joined[c+'_main'],joined[c+'_sensitivity'],rtol=1e-11,atol=1e-9),c
pivot=g[g.eta==.95].pivot(index=['unit','energy'],columns='grid',values='lower')
assert (pivot[257]>=pivot[65]-1e-8).all() and (pivot[1025]>=pivot[257]-1e-8).all()
assert (g.lower<=g.fine_delivery+1e-8).all() and (g.upper>=g.fine_delivery-1e-8).all()
z=r[r.archive_minutes==60].merge(s[(s.count_threshold==30)&(s.cap==.5)&(s.power==.5)],on=['unit','energy'],suffixes=('_resolution','_main'),validate='one_to_one')
for c in ['lower','upper','fine_delivery','gain_lower','gain_upper']:
    assert np.allclose(z[c+'_resolution'],z[c+'_main'],rtol=1e-11,atol=1e-8),c
out={'status':'PASS','kelmarsh_cases':252,'smarteole_cases':270,'resolution_cases':72,'grid_baseline_cases':90,'exact_sensitivity_cases':54,'cross_script_agreement':'main/sensitivity and main/resolution endpoints agree','nested_grid_lower_monotonic':True,'max_257_grid_computational_gap':float(g[(g.grid==257)&(g.eta==.95)].computational_gap.max()),'max_1025_grid_computational_gap':float(g[g.grid==1025].computational_gap.max()),'max_grid_refinement_change':float((pivot[1025]-pivot[257]).max()),'notes':'Deterministic verification of finite scenario outputs; not statistical confidence or submission readiness'}
(OUT/'completed_field_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
