"""Audit numeric entries from unrounded row-level outputs. Run in data_work.
Optionally pass an assembled Manuscript.tex as the first argument. Timings
refer to the reference run and should not be compared across computers.
"""
from pathlib import Path
import json,csv,sys,re,math,statistics
root=Path(__file__).resolve().parent.parent
res=root/'results'
tex=Path(sys.argv[1]) if len(sys.argv)>1 else root/'paper'/'Manuscript.tex'
src=tex.read_text(encoding='utf-8') if tex.exists() else ''
def csvread(p):
    def cv(z):
        try:return float(z)
        except:return z
    with p.open(encoding='utf-8-sig',newline='') as f:
        return [{k:cv(z) for k,z in r.items()} for r in csv.DictReader(f)]
def read(n):return csvread(res/(n+'.csv'))
def choose(rows,**kw):return [r for r in rows if all(r.get(k)==v for k,v in kw.items())]
def one(rows,**kw):
    d=choose(rows,**kw)
    assert len(d)==1,(len(d),kw)
    return d[0]
def avg(rows,func):return statistics.mean(func(r) for r in rows)
def count(rows,func):return sum(bool(func(r)) for r in rows)
def verdict(rows,t=10,l='lower',u='upper'):
    a=count(rows,lambda r:r[l]>=t)
    b=count(rows,lambda r:r[u]<t)
    return (a,b,len(rows)-a-b)
def width(rows,l='lower',u='upper'):return avg(rows,lambda r:r[u]-r[l])
def coverage(rows,w=20,l='lower',u='upper'):
    return 100*(1-avg(rows,lambda r:min(w,r[u])-min(w,r[l]))/w)
def passed(rows,t=10,k='ref'):return count(rows,lambda r:r[k]>=t)
def stats(rows,k='mean',t=10):
    return [avg(rows,lambda r:r[k]-r['ref']), avg(rows,lambda r:abs(r[k]-r['ref'])),
        count(rows,lambda r:r[k]>=t>r['ref']),count(rows,lambda r:r[k]<t<=r['ref']),
        100*avg(rows,lambda r:abs(r[k]/r['ref']-1)),
        5*avg(rows,lambda r:abs(min(20,r[k])-min(20,r['ref'])))]
def fmt(z):
    # Keep commas inside (false passes, false failures). Remove only thousands separators.
    return re.sub(r'(?<=\d),(?=\d{3}(?:&|$))','',re.sub(r'\s','',z))
checks=[]
def table(label,entries):
    if not src:return
    block=src.split('\\label{tab:'+label+'}')[1].split('\\end{tabular')[0]
    lines=[fmt(line.split('\\\\')[0].split('&',1)[1]) for line in block.splitlines() if '&' in line and 'toprule' not in line]
    rows=[fmt('&'.join(row)) for row in entries]
    if len(lines)!=len(rows): checks.append((label,'length',len(lines),len(rows)))
    for i,(l,r) in enumerate(zip(lines,rows)):
        if l!=r:checks.append((label,i,l,r))

sites=['FR30_farm','UK2016_farm','UK2019_farm','PEN2019_farm']
D={x:read(x) for x in sites}
new=read('additional')
F=D[sites[0]]
C=choose(new,kind='equal')
D[sites[0]]=F+C
srows=[];drows=[];erows=[]
for site in sites:
    file=root/'data_work'/'series'/(site+'.npz')
    import numpy as np
    with np.load(file) as s:
        n=len(s['hours'])
        starts=s['starts']
        assert np.array_equal(starts,np.r_[0,np.flatnonzero(np.diff(s['hours']).astype(int)!=1)+1])
        srows.append([str(dict(zip(sites,[7,6,6,14]))[site]),str(60//s['X'].shape[1]),str(n),str(len(starts)),str(max(np.diff(np.r_[starts,n])))])
    for m in ([60,30,20,15,10,5] if site==sites[0] else [60,30]):
        B=choose(D[site],kind='main' if m!=20 else 'equal',minutes=m)
        assert len(B)==108 and len({(r['q'],r['P'],r['E']) for r in B})==108
        assert all(r['sharp']=='True' and r['lower']<=r['ref']+1e-8 and r['upper']>=r['ref']-1e-8 for r in B)
        drows.append([str(m),*map(str,verdict(B)),str(passed(B)),f'{coverage(B):.1f}',f'{width(B):.2f}'])
        if m==60:
            errors=[stats(B,k) for k in ['mean','smooth','reconstruction','midpoint']]
            erows.append([f'{e[1]:.3f} ({e[2]},{e[3]})' for e in errors])
            print(site,'error metrics',errors)
        if m==10:print('Anchored 10 min',stats(B,'reconstruction'))
    assert all(r['sharp']=='True' for r in D[site])
    M=choose(D[site],minutes=60,kind='moderate')
    print(site,'moderate 1',verdict(M,1))
    if site!=sites[0]:
        B=choose(new,site=site,kind='net')
        print(site,'alternate',len(B),B[0]['hours'],verdict(B))
table('samples',srows)
table('dec',drows)
table('errors',erows)
G=choose(F,minutes=60,kind='main')
T=choose(F,minutes=10,kind='main')
print('reference range',min(r['ref'] for r in G),max(r['ref'] for r in G))
print('hourly separate',verdict(G,10,'old','old_upper'),'5',verdict(G,5),'20',verdict(G,20),'coverage to 50',coverage(G,50))
print('common 10 min',passed(read('common')),width(read('common')))
for d in (G,T):
    for p in (.25,.5):
        h=choose(d,q=.5,P=p)
        print(d[0]['minutes'],p,'minima',[(k,min((r['E'] for r in h if r[k]>=10),default=None)) for k in ('old','ref','lower')])
base=dict(q=.5,P=.5,E=.5)
print('thresholds',[(k,one(T,**base)[k]) for k in ('lower','upper','mean_lower','old','ref')],passed(T,10,'mean_lower'))
print('E4',one(G,q=.5,P=.5,E=4))
U=choose(F,kind='unlimited',minutes=60)
print('Unlimited',one(U,q=.5,P=.5),[count(U,lambda r:r['lower']<t<=r['ref']) for t in (10,15)])
B=choose(read('shared'),site=sites[0])
print('equal budget',width(C),width(B,'lo','hi'),verdict(B,10,'lo','hi'),coverage(B,20,'lo','hi'),len(read('shared')),max(t['diff'] for t in read('shared')))
assert all(t['lo']>=one(C,q=t['q'],P=t['P'],E=t['E'])['lower']-1e-8 and t['hi']<=one(C,q=t['q'],P=t['P'],E=t['E'])['upper']+1e-8 for t in B)
for l,u in [('lower','upper'),('K_low','K_high'),('exactC_low','exactC_high')]:print('offgrid',l,verdict(read('offgrid'),10,l,u))
for q in (.25,.5,.75):
    H=choose(G,q=q)
    print(q,H[0]['above'],width(H))
for b in (10,12,16,24):
    print(b,verdict(choose(read('precision'),bits=b),10,'ql','qu'))
o=read('oracle_verification')
v=choose(o,sharp='True');w=choose(o,sharp='False')
print('oracle',len(o),len(v),len(w),max(abs(r['lowerr']) for r in o),max(abs(r['uperr']) for r in v),count(w,lambda r:r['uperr']>1e-7),max(r['uperr'] for r in w))
j=json.loads((root/'math_review'/'frontier.json').read_text())['results']
print('frontier',len(j),max(v['error'] for v in j),count(j,lambda r:r['relaxation_gap']>1e-7))
print('maximum pairs',max(r['frontier'] for r in G))
print('timings',[(t,m,statistics.median(r['seconds'] for r in choose(read('time'),minutes=t,mode=m))) for t,m in [(60,'bounds'),(60,'anchored'),(60,'fine'),(60,'avg'),(10,'bounds')]])
sensitivity=[]
for kind,eta in [('main',.95),('efficiency',.9),('efficiency',.98),('initial',.95),('bridge',.95),('long24',.95),('long72',.95)]:
    r=one(F,kind=kind,eta=eta,minutes=60,**base)
    sensitivity.append([str(int(r['hours'])),*[f'{r[k]:.3f}' for k in ['lower','ref','upper']]])
table('sens',sensitivity)
print('efficiency',one(F,kind='efficiency',eta=.9,minutes=10,**base)['lower'])
r=one(csvread(root/'math_review'/'ramp.csv'),limit='block',minutes=60,E=.5)
print('ramp',r['flat'],r['decreasing'])
print('precision',count(T,lambda r:r['lower']-1.5>=10 or r['upper']+1.5<10))
t=choose(read('matched_turbines'),minutes=60)
print('single units',min(r['upper']-r['lower'] for r in t),max(r['upper']-r['lower'] for r in t),width(choose(G,**base)))
print('seasons',[(k,one(D[sites[-1]],kind=k,minutes=60,**base)['ref']) for k in ['winter','spring','summer','autumn']])
legacy=root/'data_work'/'repeat'/'results'
if (legacy/'smarteole_resolution_validation.csv').exists():
    former=csvread(legacy/'smarteole_resolution_validation.csv')
    current=[r for i in range(1,8) for r in read('FR30_'+str(i)) if r['kind']=='unit']
    current.extend(r for r in F if r['kind']=='main')
    linked=[]
    for r in former:
        unit='farm' if r['unit']=='farm' else str(int(r['unit']))
        obs=one(current,site='FR30_'+unit,q=r['cap'],P=r['power'],E=r['energy'],minutes=r['archive_minutes'])
        assert obs['hours']==r['hours'] and abs(r['storage_gain']-obs['ref']*obs['hours']/1000)<1e-8
        linked.append((r,obs))
    for t,separate,joint in [(10,[17,10,4],[19,14,10]),(10.1,[16,9,4],[19,14,10])]:
        old_count=[]; new_count=[]
        for m in (10,30,60):
            part=[(r,o) for r,o in linked if o['minutes']==m]
            assert len(part)==len({(o['site'],o['E']) for r,o in part})==24
            old_count.append(sum(r['gain_lower']>=t*r['hours']/1000 for r,o in part))
            new_count.append(sum(o['lower']>=t for r,o in part))
        assert (separate,joint)==(old_count,new_count)
        print('Matched threshold',t,'separate',old_count,'joint',new_count)
else:
    print('Legacy matched threshold check skipped. Run legacy replication for this check.')
if (legacy/'exact_validation_cases.json').exists():
    cases=json.loads((legacy/'exact_validation_cases.json').read_text())
    lp=[r['lp_error'] for r in cases if r.get('lp_error') is not None]
    fields=sum(len(csvread(legacy/(s+'_main_validation.csv'))) for s in ('kelmarsh','smarteole'))
    assert (len(cases),len(lp),fields)==(600,250,522)
    print('Legacy checks, LP tests, maximum LP error and farm/turbine cases',len(cases),len(lp),max(map(abs,lp)),fields)
print('Table mismatches',checks if src else 'No manuscript supplied')
assert not checks
