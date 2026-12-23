"""Exact breakpoints, short duration check, and equal field count comparisons."""
from report import *
def main():
    _,a=inputs()
    A=a.query("site=='FR30_farm' and minutes==60")
    B=pd.read_csv(OUT/'additional.csv').query("kind=='equal'")[['q','P','E','lower','upper','ref']]
    g=A[['q','P','E','cl','cu','ref']].merge(B,on=['q','P','E'],validate='one_to_one')
    assert len(g)==108 and np.allclose(g.ref_x,g.ref_y)
    assert (g.cl>=g.lower-1e-8).all() and (g.cu<=g.upper+1e-8).all()
    g=g.rename(columns={'cl':'L9','cu':'U9','ref_x':'ref'})
    f=pd.read_csv(OUT/'halfgrid.csv')
    curves=[];score=[]
    for group,z in [('aligned',g),('intermediate',f)]:
        for period,b in [('all',z),('up_to_4h',z[z.E/z.P<=4.0])]:
            b=b.round(9)
            knots=np.unique(np.r_[0,5,10,10.1,15,20,50,b[['L9','U9','lower','upper','ref']].values.ravel()])
            for method,l,u in [('three_blocks','lower','upper'),('excess','L9','U9')]:
                x,y,r=b[l].to_numpy(),b[u].to_numpy(),b.ref.to_numpy()
                assert np.all((x<=r+1e-8)&(r<=y+1e-8))
                idx=dict(grid=group,duration=period,method=method,N=len(b))
                score.append(dict(**idx,pass10=sum(x>=10),exclude10=sum(y<10),width=np.mean(y-x),
                    coverage20=100-5*np.mean(np.minimum(y,20)-np.minimum(x,20))))
                for t in knots:
                    n=len(b);p=sum(x>=t);e=sum(y<t)
                    curves.append(dict(**idx,target=t,reference=sum(r>=t),guaranteed=p,excluded=e,ambiguous=n-p-e,
                          share_pass=p/n,share_exclude=e/n,share_open=(n-p-e)/n))
    for k,data in [('budget_curve',curves),('budget_summary',score)]:
        pd.DataFrame(data).to_csv(OUT/(k+'.csv'),index=False)
    print(pd.DataFrame(score))
    rows=[]
    for (site,minutes),z in a.groupby(['site','minutes']):
        for name,b in [('all',z),('up_to_4h',z[z.E/z.P<=4.])]:
            rows.append(dict(site=site,minutes=minutes,duration=name,N=len(b),pass10=(b.lower>=10).sum(),
                    exclude10=(b.upper<10).sum(),realized10=(b.ref>=10).sum()))
    pd.DataFrame(rows).to_csv(OUT/'duration_check.csv',index=False)
if __name__=='__main__':main()
