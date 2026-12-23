from pathlib import Path
import numpy as np,pandas as pd
OUT=Path('results')
def inputs():
    d=pd.concat([pd.read_csv(x) for x in OUT.glob('*_farm.csv')],ignore_index=True)
    b=pd.concat([pd.read_csv(x) for x in OUT.glob('*_meters.csv')],ignore_index=True)
    a=d.query('kind=="main"').merge(b,on=['site','minutes','q','P','E'],validate='one_to_one')
    assert a.sharp.all() and len(a)==len(d.query('kind=="main"'))
    return d,a
def report():
    d,a=inputs()
    targets=[1,2,5,10,10.1,15,20]
    methods=['mean','smooth','reconstruction','midpoint']
    sets=[('new','lower','upper'),('meter','cl','cu'),('separate','old','old_upper')]
    curves=[]; caps=[]; comp=[];scores=[]; precision=[]
    for (name,t),g in a.groupby(['site','minutes']):
        idx=dict(site=name,minutes=t)
        # Treat floating point ties consistently across nested information sets.
        g=g.copy()
        for col in ['ref','mean','smooth','reconstruction','lower','upper','old','old_upper','cl','cu','mean_lower','midpoint']:
            g[col]=g[col].round(9)
        assert ((g.old<=g.lower)&(g.lower<=g.cl)&(g.cl<=g.ref)&(g.ref<=g.cu)&(g.cu<=g.upper)&(g.upper<=g.old_upper)).all()
        knots=np.unique(np.r_[targets,0.,50.,g[['ref','mean','smooth','reconstruction','lower','upper','old','old_upper','cl','cu','mean_lower','midpoint']].values.ravel()])
        # Counts at exact boundaries, with equality classified as passing.
        arr={k:np.count_nonzero(g[k].values[None,:]>=knots[:,None],axis=1) for k in ['ref','mean','smooth','reconstruction','mean_lower','midpoint','lower','upper','old','old_upper','cl','cu']}
        for method,l,u in sets:
            assert np.all((g[l]<=g.ref+1e-8)&(g.ref<=g[u]+1e-8))
            curves.extend([dict(**idx,method=method,target=z,N=len(g),pass_count=arr[l][j],exclude=len(g)-arr[u][j],
              ambiguous=arr['upper'][j]-arr['lower'][j] if method!='meter' else arr['cu'][j]-arr['cl'][j],
              unresolved=(arr[u][j]-arr[l][j]-(arr['upper'][j]-arr['lower'][j])) if method=='separate' else 0,
              **{k:arr[k][j] for k in ['ref','mean','smooth','reconstruction','mean_lower','midpoint']}) for j,z in enumerate(knots)])
            for z in [10,10.1]:
                precision.append(dict(**idx,method=method,target=z,robust=((g[l]-.0>=z)|(g[u]<z)).sum(),plus_half=((g[l]-.5>=z)|(g[u]+.5<z)).sum(),plus_1p5=((g[l]-1.5>=z)|(g[u]+1.5<z)).sum()))
            for T in (20,50):
                width=(g[u].clip(0,T)-g[l].clip(0,T))
                scores.append(dict(**idx,method=method,limit=T,coverage=100*(1-width.mean()/T),width=(g[u]-g[l]).mean(),
                 pass10=(g[l]>=10).sum(),no10=(g[u]<10).sum(),amb10=((g.upper>=10)&(g.lower<10)).sum() if method!='meter' else ((g.cu>=10)&(g.cl<10)).sum(),ref10=(g.ref>=10).sum(),mean_floor10=(g.mean_lower>=10).sum()))
        for k in methods:
            diff=g[k]-g.ref
            for z in targets:
                comp.append(dict(**idx,method=k,target=z,n=len(g),bias=diff.mean(),mae=diff.abs().mean(),
                    mape=(diff.abs()/g.ref.replace(0,np.nan)).mean()*100,
                    false_yes=((g[k]>=z)&(g.ref<z)).sum(),false_no=((g[k]<z)&(g.ref>=z)).sum(),
                    wrong20=(g[k].clip(0,20)-g.ref.clip(0,20)).abs().mean()*5))
        for (q,p),b in g.groupby(['q','P']):
            for z in targets:
                caps.append(dict(**idx,q=q,P=p,target=z,**{k:b.loc[b[k]>=z,'E'].min() for k in ['lower','upper','ref','mean','old','cl','cu','mean_lower','reconstruction']}))
    for k,v in [('targets',curves),('capacity',caps),('estimates',comp),('scores',scores),('error_budget',precision)]:pd.DataFrame(v).to_csv(OUT/(k+'.csv'),index=False)
    T=pd.read_csv(OUT/'targets.csv')
    keys=['pass_count','exclude','ambiguous','unresolved']
    assert (T[keys].min()>=0).all() and (T[keys].sum(axis=1)==T.N).all()
    for col in keys+['ref']:T['share_'+col]=T[col]/T.N
    T.to_csv(OUT/'targets.csv',index=False)
    A=pd.read_csv(OUT/'scores.csv').query("limit==20")
    print(A.round(3).to_string(index=False))
    print(pd.read_csv(OUT/'estimates.csv').query('target==10 & minutes==60').round(3).to_string(index=False))
    u=d[d.kind=='unlimited'].copy()
    print('infinite',u.groupby(['site','minutes']).apply(lambda b:((b.ref>=10)&(b.lower<10)).sum()))
    assert d.sharp.all()
    print('ref',a.groupby(['site']).ref.agg(['min','max']))
    print(d[(d.kind=='moderate')&(d.minutes==60)].groupby(['site','q']).agg({'ref':['min','max'],'lower':'mean','upper':'mean'}))
    T=a.query('site=="FR30_farm" and minutes==60')
    print(T.groupby(['q','P']).apply(lambda x:pd.Series({'width':(x.upper-x.lower).mean(),'meter':(x.cu-x.cl).mean(),'straddle':x.straddle.mean()})))
if __name__=='__main__':report()

