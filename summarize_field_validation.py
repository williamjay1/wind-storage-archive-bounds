from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
k=pd.read_csv(OUT/'kelmarsh_main_validation.csv');s=pd.read_csv(OUT/'smarteole_main_validation.csv');r=pd.read_csv(OUT/'smarteole_resolution_validation.csv')
assert len(k)==252 and len(s)==270 and len(r)==72
assert k.contains.all() and s.contains.all()
def stats(d):
    return {'cases':len(d),'total_width_pct_range':[100*float(d.delivery_relative_width.min()),100*float(d.delivery_relative_width.max())],'total_width_pct_median':100*float(d.delivery_relative_width.median()),'gain_width_ratio_range':[float(d.gain_relative_width.min()),float(d.gain_relative_width.max())],'gain_width_ratio_median':float(d.gain_relative_width.median()),'positive_gain_certificates':int((d.gain_lower>1e-7).sum()),'median_gain_lower_fraction_actual':float((d.gain_lower/d.storage_gain).replace([np.inf,-np.inf],np.nan).median())}
summary={'kelmarsh':stats(k),'smarteole_primary':stats(s[s.count_threshold==30]),'smarteole_strict_sensitivity':stats(s[s.count_threshold==54]),'smarteole_resolution':{str(n):stats(v) for n,v in r.groupby('archive_minutes')},'max_independent_lp_error_kelmarsh':float(pd.read_csv(OUT/'kelmarsh_lp_checks.csv').lp_error.max()),'max_independent_lp_error_smarteole':float(s.lp_error.max()),'max_resolution_computational_gap':float(r.computational_gap.max())}
improvement=(k.upper-k.generic_lower)/(k.upper-k.lower)
summary['kelmarsh_interval_tightening_vs_generic']={'min':float(improvement.min()),'median':float(improvement.median()),'max':float(improvement.max())}
for n in [10,30,60]:
    z=r[r.archive_minutes==n]
    assert np.allclose(z.fine_delivery.to_numpy(),r[r.archive_minutes==10].fine_delivery.to_numpy(),rtol=1e-10,atol=1e-9)
(OUT/'field_validation_summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
