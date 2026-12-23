from experiments import *
def additional():
    rows=[]
    for f in Path("data_work/pen_alternate").glob('*.npz'):
        a=np.load(f)
        rows+=list(evaluate(f.stem,a['X'],a['hours'],60,itertools.product(Q,P,E,[.95],[0.]),'net',False))
    a=np.load(DATA/'FR30_farm.npz')
    rows+=list(evaluate('FR30_farm',a['X'],a['hours'],20,itertools.product(Q,P,E,[.95],[0.]),'equal',True))
    df=pd.DataFrame(rows)
    assert len(df)==432 and df.sharp.all()
    df.to_csv(OUT/'additional.csv',index=False)
    for k,g in df.groupby('site'):
        print(k,len(g),g.hours.iloc[0],(g.lower>=10).sum(),(g.upper<10).sum(),(g.ref>=10).sum(),(g.upper-g.lower).mean(),1-(g.upper.clip(0,20)-g.lower.clip(0,20)).mean()/20)
if __name__=='__main__': additional()

