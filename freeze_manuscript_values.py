from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import runtime_compat
import pandas as pd,numpy as np,json
p=Path(__file__).parent;r=p/'results';old=p/'baselines/v1.0.1'
rows=[]
for fn,keys in [('kelmarsh_main_validation.csv',['unit','year','cap','power','energy']),('smarteole_main_validation.csv',['unit','count_threshold','cap','power','energy']),('smarteole_resolution_validation.csv',['unit','archive_minutes','energy'])]:
 a=pd.read_csv(r/fn);b=pd.read_csv(old/fn);a['unit']=a.unit.astype(str);b['unit']=b.unit.astype(str);z=a.merge(b,on=keys,suffixes=('_exact','_grid'),validate='one_to_one')
 for c in ['fine_delivery','upper','hours']:assert np.allclose(z[c+'_exact'],z[c+'_grid'],rtol=1e-11,atol=1e-8)
 gap=z.lower_exact-z.lower_grid;assert gap.min()>-1e-8
 for i in range(len(z)): rows.append({'file':fn,**{k:z.iloc[i][k] for k in keys},'exact_minus_grid':gap.iloc[i]})
changes=pd.DataFrame(rows);changes.to_csv(r/'exact_field_grid_comparison.csv',index=False)
vals=json.loads((r/'field_validation_summary.json').read_text());amb=pd.read_csv(r/'ambiguity_witnesses.csv');cont=pd.read_csv(r/'continuity_sensitivity.csv');ben=pd.read_csv(r/'exact_benchmark_comparison.csv');sen=pd.read_csv(r/'kelmarsh_exact_sensitivity.csv')
vals['ambiguity']={str(k):{c:{'min':float(v[c].min()),'median':float(v[c].median()),'max':float(v[c].max())} for c in ['constructive_relative_width','outer_relative_width','inner_outer_ratio','ordering_only_relative_width','constructive_width','reference_gain']} for k,v in amb.groupby('archive_minutes')}
vals['continuity']={str(k):float(v.constructive_relative_width.median()) for k,v in cont.groupby('minimum_run_hours')}
vals['exact_grid_improvement']={k:float(v.exact_minus_grid.max()) for k,v in changes.groupby('file')}
vals['benchmark_speedup']={str(k):[float(v.speedup.min()),float(v.speedup.median()),float(v.speedup.max())] for k,v in ben.groupby('grid')}
vals['efficiency_width_percent']={str(k):float(((v.upper-v.lower)/v.fine_delivery).median()*100) for k,v in sen.groupby('eta')}
vals['exact_validation']=json.loads((r/'exact_validation_summary.json').read_text())
(r/'manuscript_values.json').write_text(json.dumps(vals,indent=2))
print('Frozen result values and 594 matched exact/grid comparisons')
