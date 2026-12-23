"""Audit regenerated reference results against the immutable GitHub release."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'legacy'))
import runtime_compat
import pandas as pd
import numpy as np
a=here/'legacy'/'results'
b=here/'repeat'/'results'
audit={}
for name,n in {'kelmarsh_main_validation':252,'kelmarsh_lp_checks':252,'smarteole_main_validation':270,
    'smarteole_resolution_validation':72,'ambiguity_witnesses':72,'ambiguity_witness_lp_checks':72,
    'engineering_screening_cases':216,'engineering_screening_summary':9}.items():
    cols=lambda path:pd.read_csv(path/(name+'.csv')).drop(columns=['seconds'],errors='ignore')
    x=cols(a)
    y=cols(b)
    assert len(x)==len(y)==n
    pd.testing.assert_frame_equal(x,y,check_exact=False,atol=1.e-9, rtol=1.e-11)
    audit[name]={'rows':n,'max_abs_change':float((x.select_dtypes('number')-y.select_dtypes('number')).abs().max().max())}
    if 'lp_error' in y:
        audit[name]['max_lp_error']=float(y.lp_error.max())
    if 'contains' in y:
        assert y.contains.all()
        audit[name]['contained']=int(y.contains.sum())
for name in ['kelmarsh_main_qc','smarteole_main_qc']:
    assert json.loads((a/(name+'.json')).read_text())==json.loads((b/(name+'.json')).read_text())
for path in [a,b]:
    obj=json.loads((path/'exact_validation_cases.json').read_text())
    assert len(obj)==600 and sum(t['lp_error'] is not None for t in obj)==250
    if path==a:
        old=pd.DataFrame(obj)
    else:
        pd.testing.assert_frame_equal(old,pd.DataFrame(obj),check_exact=False,atol=1.e-9,rtol=1.e-11)
        audit['exact']=json.loads((path/'exact_validation_summary.json').read_text())

# Independent threshold adjudication. Target is an incremental period energy.
f=pd.read_csv(b/'smarteole_resolution_validation.csv')
w=pd.read_csv(b/'ambiguity_witnesses.csv')
f=f.merge(w[['unit','archive_minutes','energy','compatible_min_gain','compatible_max_gain']],
    on=['unit','archive_minutes','energy'],validate='one_to_one')
rows=[]
for k in (5,10,10.1,20):
    for m,sub in f.groupby('archive_minutes'):
        tgt=k*sub.hours/1000
        yes=sub.gain_lower>=tgt
        no=sub.gain_upper<tgt
        unsure=(sub.compatible_min_gain<tgt)&(sub.compatible_max_gain>=tgt)
        unresolved=~(yes|no|unsure)
        assert not ((yes&no)|(no&unsure)|(yes&unsure)).any()
        assert (sub.storage_gain[yes]>=tgt[yes]).all() and (sub.storage_gain[no]<tgt[no]).all()
        rows.append(dict(target_kw_per_mw=k,archive_minutes=m,certified=int(yes.sum()),ruled_out=int(no.sum()),
            intrinsic_ambiguity=int(unsure.sum()),other_unresolved=int(unresolved.sum()),reference_meets=int((sub.storage_gain>=tgt).sum())))
pd.DataFrame(rows).to_csv(b/'threshold_recheck.csv',index=False)
row=f.query("unit=='farm' and archive_minutes==10 and energy==0.5").iloc[0]
audit['old_bound_farm']={'hours':float(row.hours),'target_10':float(row.hours*.010),'target_10.1':float(row.hours*.0101),
    'lower':float(row.gain_lower),'reference':float(row.storage_gain),
    'margin_pc':100*float(row.gain_lower/(row.hours*.010)-1),'critical_rate':1000*float(row.gain_lower/row.hours)}
audit['old_bound_thresholds']=rows
(b/'legacy_comparison.json').write_text(json.dumps(audit,indent=2))
print(json.dumps(audit,indent=2))
