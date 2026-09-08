from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_block import block_delivery,delivery_lp
rng=np.random.default_rng(76235);errors=[]
for n in [2,6,24,100]:
    for i in range(30):
        x=rng.uniform(0,1.2,n);cap=rng.uniform(.1,1);power=rng.uniform(0,1);energy=rng.uniform(0,2);eta=rng.uniform(.7,1)
        a=float(block_delivery(x,cap,power,energy,eta)[0]);b=delivery_lp(x,cap,power,energy,eta)
        errors.append(abs(a-b))
assert max(errors)<1e-8,max(errors)
out={'status':'PASS','cases':len(errors),'max_objective_error':max(errors),'reference':'Independent LP with initial and terminal state zero'}
Path(__file__).with_name('results').joinpath('storage_block_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
