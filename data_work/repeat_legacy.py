"""Re-execute the v1.1.0 numerical checks from an immutable source folder."""
from pathlib import Path
import subprocess as sp
import sys,shutil,concurrent.futures,datetime,json,hashlib
here=Path(__file__).resolve().parent
src=here/'legacy'
dst=here/'repeat'
for f in json.loads((src/'file_manifest.json').read_text()):
    assert hashlib.sha256((src/f['file']).read_bytes()).hexdigest()==f['sha256']
dst.mkdir(exist_ok=True)
for path in src.glob("*.py"):
    shutil.copyfile(path,dst/path.name)
shutil.copytree(src/'datasets',dst/'datasets',dirs_exist_ok=True)
(dst/'results').mkdir(exist_ok=True)
def run(name):
    with open(dst/(name+'.log'),'w',encoding='utf-8') as fp:
        print(datetime.datetime.now().isoformat(),name,'start',flush=True)
        sp.run([sys.executable,'-B',name+'.py'],cwd=dst,stdout=fp,stderr=sp.STDOUT,check=True)
        print(datetime.datetime.now().isoformat(),name,'done',flush=True)
def dependent():
    for name in ['run_smarteole_resolution','run_ambiguity_witnesses','run_engineering_screening']:
        run(name)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    jobs=[pool.submit(run,n) for n in ('verify_exact','run_smarteole_validation','run_kelmarsh_validation')]
    jobs.append(pool.submit(dependent))
    for job in concurrent.futures.as_completed(jobs):
        job.result()
sp.run([sys.executable,'-B','compare_repeated.py'],cwd=here,check=True)
