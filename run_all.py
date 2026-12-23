"""Offline replay of the revision from the distributed normalized farm data."""
import sys,subprocess,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def run(name,*args):
    print("Running",name,flush=True)
    subprocess.run([sys.executable,'-B',name+'.py',*args],check=True)
if '--solve' in sys.argv:
    for s in ['exact_oracle','half_oracle']:run('math_review/'+s)
for s in ('math_review/check_oracle','math_review/check_frontier','validate','experiments'):run(s)
run('logging_test',*(['--timing'] if '--timing' in sys.argv else []))
for s in ['shared','additional','offgrid','halfgrid','precision_test','matched','field_witness','math_review/ramp','report','equal_budget','data_work/check_matched','data_work/check_manuscript_numbers']:run(s)
if '--no-figures' not in sys.argv:
    run('figures',*(['--raster'] if '--raster' in sys.argv else []))
print('All requested stages completed.')
