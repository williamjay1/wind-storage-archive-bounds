from bounds import *
import json
from pathlib import Path
import pandas as pd
from experiments import auxiliary,summaries,np
def check():
    out=[]
    for line in Path('math_review/cases.jsonl').read_text().splitlines():
        c=json.loads(line)
        lo,hi,size,sharp=assess(*(c[k] for k in ['X','q','P','E','eta','s0','dt']))
        X=np.array(c['X'])
        previous=auxiliary(summaries(X),X.shape[1],np.arange(len(X))==0,*[c[k] for k in ('q','P','E','eta','dt','s0')])[0]
        improvement=c['lower_milp']-previous
        assert improvement>=-1.e-7
        out.append(dict(id=c['id'],separate=previous,improvement=improvement,lo=lo,hi=hi,front=size,sharp=sharp,large=c['large'],lowerr=lo-c['lower_milp'],uperr=hi-c['upper_milp']))
    d=pd.DataFrame(out)
    print("Previously conservative",sum(d.improvement>1.e-7),d.improvement.max())
    print(d.groupby('sharp').agg({'lowerr':['size','min','max'],'uperr':['min','max'],'front':'max'}))
    assert d.lowerr.abs().max()<1.e-7 and d.uperr.min()>-1.e-7 and d.uperr[d.sharp].abs().max()<1.e-7
    Path('results').mkdir(exist_ok=True)
    d.to_csv('results/oracle_verification.csv',index=False)
if __name__=='__main__': check()
