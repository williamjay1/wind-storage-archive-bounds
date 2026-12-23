"""Audit new simulations against v1.1.0 using all comparable settings."""
import csv,pathlib,json
root=pathlib.Path(__file__).resolve().parent
rows=[]
for src,prefix,time in [('kelmarsh','UK','year'),('smarteole','FR','count_threshold')]:
    latest={}
    for s in csv.DictReader(open(root/'repeat'/'results'/(src+'_main_validation.csv'))):
        k=prefix+s[time]+'_'+s['unit']
        if k not in latest:
            latest[k]=list(csv.DictReader(open(root.parent/'results'/(k+'.csv'))))
        new=[r for r in latest[k] if r['kind'] in ('unit','main') and r['minutes']=='60' and float(r['E'])==float(s['energy']) and float(r['P'])==float(s['power']) and float(r['q'])==float(s['cap'])]
        if len(new)!=1:continue
        z=new[0]
        rows.append((k,float(z['ref'])*float(z['hours'])/1000-float(s['storage_gain'])))
        if 'old' in z and z['old']:
            assert abs(float(z['old'])*float(z['hours'])/1000-float(s['gain_lower']))<1e-8
            assert abs(float(z['old_upper'])*float(z['hours'])/1000-float(s['gain_upper']))<1e-8
print('hourly matched',len(rows),max(abs(x[1]) for x in rows))
prev=[]
for s in csv.DictReader(open(root/'repeat'/'results'/'smarteole_resolution_validation.csv')):
    k='FR30_'+s['unit']
    row=next(r for r in latest[k] if r['kind'] in ('unit','main') and r['minutes']==s['archive_minutes'] and float(r['E'])==float(s['energy']) and float(r['P'])==float(s['power']) and float(r['q'])==float(s['cap']))
    prev.append((s,row))
print('resolution matched',len(prev),max(abs(float(x['storage_gain'])-float(y['ref'])*float(y['hours'])/1000) for x,y in prev))
checks=[]
for rate in (5,10,10.1,20):
    for interval in ('10','30','60'):
        sub=[(x,y) for x,y in prev if y['minutes']==interval]
        a=sum(float(y['lower'])>=rate for x,y in sub)
        b=sum(float(y['upper'])<rate for x,y in sub)
        orig=sum(float(x['gain_lower'])>=float(x['hours'])*rate/1000 for x,y in sub)
        b0=sum(float(x['gain_upper'])<float(x['hours'])*rate/1000 for x,y in sub)
        checks.append(dict(rate=rate,interval=interval,old_cert=orig,new_cert=a,old_ruled_out=b0,new_ruled_out=b))
        assert a>=orig and b>=b0
print(checks)
(root/'repeat'/'results'/'new_comparison.json').write_text(json.dumps(checks,indent=2))
print(next(y for x,y in prev if y['minutes']=='10' and y['site']=='FR30_farm' and float(y['E'])==.5))
