from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np
from storage_robust_dp import step
from storage_block import delivery_lp
rng=np.random.default_rng(97428);errors=[]
for n in [2,6,24,100]:
    for case in range(30):
        x=rng.uniform(0,1.2,n);cap=rng.uniform(.1,1);power=rng.uniform(.01,1);energy=rng.uniform(.01,2);eta=rng.uniform(.7,1);s=rng.uniform(0,energy)
        reward,_=step(x,s,cap,power,energy,eta)
        lp=delivery_lp(x,cap,power,energy,eta,initial_state=s,terminal_zero=False)
        errors.append(abs(float(reward)-lp))
assert max(errors)<1e-8
out={'status':'PASS','cases':len(errors),'max_error':max(errors),'reference':'Independent LP with nonzero initial state and zero terminal salvage value; terminal state free'}
Path(__file__).with_name('results').joinpath('storage_initial_state_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
