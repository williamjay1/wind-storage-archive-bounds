from experiments import *
def matched():
    f=np.load(DATA/'FR30_farm.npz')
    out=[]
    for i in range(1,8):
        name='FR30_'+str(i)
        d=np.load(DATA/(name+'.npz'))
        ii=np.searchsorted(d['hours'],f['hours'])
        np.testing.assert_array_equal(d['hours'][ii],f['hours'])
        for t in (10,60):out.extend(evaluate(name,d['X'][ii],f['hours'],t,[(.5,.5,.5,.95,0.)],'same_hours',False))
    d=pd.DataFrame(out)
    print(d.groupby('minutes').apply(lambda g: (g.ref.min(),g.ref.max(), (g.upper-g.lower).min(), (g.upper-g.lower).max())))
    d.to_csv(OUT/'matched_turbines.csv',index=False)
if __name__=='__main__':matched()

