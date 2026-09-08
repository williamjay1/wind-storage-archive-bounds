from pathlib import Path
import sys,re,json,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import pandas as pd
R=Path(__file__).resolve().parent; P=R/'paper'; O=R/'results'
title='Assessing battery storage delivery from aggregated wind power records: bounds and information limits'
d=pd.read_csv(O/'smarteole_resolution_validation.csv')
w=pd.read_csv(O/'ambiguity_witnesses.csv')
d=d.merge(w[['unit','archive_minutes','energy','compatible_min_gain','compatible_max_gain']],on=['unit','archive_minutes','energy'],validate='one_to_one')
rows=[]; details=[]
for rate in [0.005,0.010,0.020]:
 for minutes,g in d.groupby('archive_minutes'):
  target=rate*g.hours
  a=g.gain_lower>=target; b=g.gain_upper<target
  c=(g.compatible_min_gain<target)&(g.compatible_max_gain>=target)
  other=~a&~b&~c
  assert not (a&b).any() and not (a&c).any() and not (b&c).any()
  assert ((g.storage_gain>=target)|~a).all() and ((g.storage_gain<target)|~b).all()
  assert len(g)==24 and int(a.sum()+b.sum()+c.sum()+other.sum())==24
  rows.append(dict(target_kw_per_mw=int(rate*1000),archive_minutes=int(minutes),certified=int(a.sum()),ruled_out=int(b.sum()),intrinsic_ambiguity=int(c.sum()),other_unresolved=int(other.sum()),reference_meets=int((g.storage_gain>=target).sum())))
  for i,x in g.iterrows():
   details.append(dict(unit=x.unit,energy=x.energy,archive_minutes=int(minutes),target_kw_per_mw=int(rate*1000),target_energy=rate*x.hours,gain_lower=x.gain_lower,gain_upper=x.gain_upper,compatible_min=x.compatible_min_gain,compatible_max=x.compatible_max_gain,reference_gain=x.storage_gain,status='certified' if a.loc[i] else 'ruled_out' if b.loc[i] else 'intrinsic_ambiguity' if c.loc[i] else 'other_unresolved'))
pd.DataFrame(rows).to_csv(O/'engineering_screening_summary.csv',index=False)
pd.DataFrame(details).to_csv(O/'engineering_screening_cases.csv',index=False)
(O/'engineering_screening_audit.json').write_text(json.dumps({'status':'PASS','scenario_threshold_evaluations':len(details),'thresholds_kw_per_mw':[5,10,20],'disjoint_exhaustive_classification':True,'all_certified_and_ruled_out_agree_with_reference':True,'basis':'Retrospective illustrative threshold sensitivity, not economic break-even or forecast.'},indent=2))

print("PASS: 216 screening classifications")
