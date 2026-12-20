import numpy as np,pandas as pd,sys,hashlib,os,json,platform,sklearn
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from isolate import run
ROOT=Path(__file__).resolve().parent
N=15528
FUTURE=['week','weekday','hour','load_local','load_system','solar_local','solar_system']
SOURCE='30884853895822a6a8e8462b1d97b3ee8e92efc73680058d9f338f7067553b82'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(path):
    # Only the development rows are parsed. Full-file digest verifies provenance.
    import io
    data=Path(path).read_bytes()
    if digest(data)!=SOURCE:raise ValueError('unexpected official dataset')
    return pd.read_csv(io.BytesIO(data),nrows=N)
def plan():
    return [(a,g) for a in range(26*168+72,N-47,168) for g in (168,120,48,0)]
def split(d,a,g):
    if (a,g) not in plan() or len(d)!=N:raise ValueError('invalid origin')
    return d.iloc[:a-g].copy(),d.iloc[a:a+48][FUTURE].copy().reset_index(drop=True)
def validate(values):
    v=np.asarray(values)
    if v.dtype.kind not in 'iuf' or v.shape!=(48,3) or not np.isfinite(v).all() or np.any(abs(v.astype(float))>1e12) or (v[:,1]>v[:,2]).any():
        raise ValueError('expected 48 finite [point,lower,upper] triples with lower <= upper')
    return v.astype(float)
def fold(d,code,ag):
    a,g=ag
    h,f=split(d,a,g)
    v=validate(run(code,h,f,g))
    f[['point','lower','upper']]=v
    f['gap']=g;f['origin']=a;f['train_end_exclusive']=a-g;f['lead']=np.arange(1,49)
    f['stage']='inner' if a<66*168 else 'outer'
    f['high_load']=f.load_system>h.load_system.quantile(.9)
    f['high_solar']=f.solar_system>h.solar_system.quantile(.9)
    # Only the judge sees realized outcomes and the reference week.
    f['actual']=d.lmp.iloc[a:a+48].values
    f['q05'],f['q95']=d.lmp.iloc[a-168:a].quantile([.05,.95])
    return f
def execute(src,model,dest):
    d=load(src);code=Path(model).read_text()
    dest=Path(dest);dest.mkdir(exist_ok=False,parents=True)
    meta={'source':SOURCE,'model':digest(code.encode()),'python':platform.python_version(),'pandas':pd.__version__,'sklearn':sklearn.__version__,'numpy':np.__version__}
    for name in ['engine.py','worker.py','isolate.py','judge.py']:
        meta[name]=digest((ROOT/name).read_bytes())
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2))
    (dest/'candidate.txt').write_text(code)
    with ThreadPoolExecutor(4) as pool:
        frames=[]
        for i,z in enumerate(pool.map(lambda ag:fold(d,code,ag),plan())):
            frames.append(z)
            if i%10==0:print(i+1,flush=True)
    p=pd.concat(frames,ignore_index=True)
    p.to_csv(dest/'predictions.csv',index=False)
    from judge import report
    report(p,dest)
if __name__=='__main__':execute(*sys.argv[1:])
