"""Independent check of model inputs with a direct scalar simulator against all old cases."""
from pathlib import Path
import numpy as np
import csv
root=Path(__file__).resolve().parent
def replay(x, h, starts, q, power, energy, eta):
    charging=np.minimum(power,np.maximum(0,x-q))*eta/h
    demand=np.minimum(power,np.maximum(0,q-x))/(eta*h)
    stops=list(starts[1:])+[len(x)]
    withdrawn=0.
    for begin,end in zip(starts,stops):
        s=0.
        for incoming,requested in zip(charging[begin:end].ravel(),demand[begin:end].ravel()):
            s=min(energy,s+incoming)
            ds=min(s,requested)
            s-=ds
            withdrawn+=ds
    return eta*withdrawn, np.minimum(x,q).sum()/h

def main():
    rows=[]
    for site,kind,col in [('kelmarsh','UK','year'),('smarteole','FR','count_threshold')]:
        table=root/'repeat'/'results'/(site+'_main_validation.csv')
        with table.open() as f:
            previous=None
            for row in csv.DictReader(f):
                key=kind+row[col]+'_'+row['unit']
                if previous!=key:
                    with np.load(root/'series'/(key+'.npz')) as z:
                        x,starts,hours=z['X'],z['starts'],z['hours']
                    previous=key
                assert len(hours)==int(row['hours']) and len(starts)==int(row['runs'])
                q,power,e,eta=(float(row[t]) for t in ['cap','power','energy','eta'])
                g,n=replay(x,x.shape[1],starts,q,power,e,eta)
                fine_err=abs(g+n-float(row['fine_delivery']))
                gain_err=abs(g-float(row['storage_gain']))
                assert max(fine_err,gain_err)<1.e-7
                rows.append(dict(series=key,q=q,power=power,energy=e,gain=g,no_storage=n,
                     gain_difference=gain_err,total_difference=fine_err))
    with (root/'repeat'/'results'/'npz_replay.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(len(rows),max(r['gain_difference'] for r in rows),max(r['total_difference'] for r in rows))
    assert len(rows)==522
if __name__=='__main__':
    main()
