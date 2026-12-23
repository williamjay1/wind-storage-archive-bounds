"""Obtain the Penmanshiel 2019 files from Zenodo record 16807304.
Use a scratch directory on the working drive. Never overwrite an original."""
from pathlib import Path
import sys,hashlib,requests,concurrent.futures,shutil,time
FILES={
'Penmanshiel_WT_static.csv':(2029,'c4cd4191234c1a67a391fe5d2978256b'),
'Penmanshiel_SCADA_2019_WT01-10_3112.zip':(473518587,'78389603cb4ae20a6a9b878f5a84bc7b'),
'Penmanshiel_SCADA_2019_WT11-15_3117.zip':(265354191,'92747a976716c5f35d9ee6462958fd7a')}
def check(path):
    expected=FILES[path.name]
    with path.open('rb') as f:actual=(path.stat().st_size,hashlib.file_digest(f,'md5').hexdigest())
    if actual!=expected: raise ValueError(f'{path.name} {actual} expected {expected}')
def main(raw,cache):
    raw.mkdir(exist_ok=True,parents=True)
    cache.mkdir(exist_ok=True,parents=True)
    chunk=8*1024*1024
    def piece(x):
        name,total,start=x
        if (raw/name).exists():return
        end=min(total,start+chunk)-1
        part=cache/(name+f'.{start:09d}')
        if part.exists() and part.stat().st_size==end-start+1:return
        for attempt in range(6):
            if (raw/name).exists():return
            url='https://zenodo.org/api/records/16807304/files/'+name+'/content'
            if attempt%2: url='https://zenodo.org/records/16807304/files/'+name+'?download=1'
            try:
                with requests.get(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'},stream=True,timeout=(15,35)) as r:
                    if r.status_code==429:
                        time.sleep(max(15,int(r.headers.get('Retry-After','20'))))
                        continue
                    if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{total}':
                        raise ValueError(f'HTTP {r.status_code} {r.headers.get("Content-Range")}')
                    with part.open('wb') as out:
                        for b in r.iter_content(256*1024): out.write(b)
                    assert part.stat().st_size==end-start+1
                    print('ok',name,start,flush=True)
                    return
            except Exception as e:
                print(name,start,attempt,str(e)[:150],flush=True)
                time.sleep(2**attempt)
        raise RuntimeError(x)
    for name,(total,md5) in FILES.items():
        dest=raw/name
        if not dest.exists():
            tasks=[(name,total,i) for i in range(0,total,chunk)]
            with concurrent.futures.ThreadPoolExecutor(5) as pool:
                list(pool.map(piece,tasks))
            if not dest.exists():
                tmp=cache/name
                with tmp.open('wb') as out:
                    for _,_,i in tasks:
                        with (cache/(name+f'.{i:09d}')).open('rb') as fp:
                            shutil.copyfileobj(fp,out)
                check(tmp)
                try:
                    with dest.open('xb') as out,tmp.open('rb') as inp:
                        shutil.copyfileobj(inp,out)
                except FileExistsError: pass
        check(dest)
        print(name,'verified',flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
