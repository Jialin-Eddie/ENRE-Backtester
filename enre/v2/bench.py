"""Operator entrypoint. Never import code from a candidate file."""
import sys,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def check():
    locked=json.loads((ROOT/'protocol.lock').read_text())
    for name,h in locked.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h:
            raise ValueError('protocol changed: '+name)
    return locked
def select(stage,source):
    from engine import digest,plan
    if stage=='inner':
        code=Path(source).read_text()
    elif stage=='outer':
        previous=Path(source)
        m=json.loads((previous/'manifest.json').read_text())
        code=(previous/'candidate.txt').read_text()
        if m['stage']!='inner' or m['model']!=digest(code.encode()) or m['protocol']!=check():
            raise ValueError('not a frozen inner candidate')
        if m['predictions']!=digest((previous/'predictions.csv').read_bytes()):
            raise ValueError('inner record changed')
    else: raise ValueError('inner or outer only')
    return code,[(a,g) for a,g in plan() if (a<66*168)==(stage=='inner')]
def main(stage,src,source,dest):
    locked=check()
    from engine import load,fold,digest,pd,ThreadPoolExecutor,SOURCE
    from judge import report
    code,items=select(stage,source)
    d=load(src)
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    (dest/'candidate.txt').write_text(code)
    with ThreadPoolExecutor(4) as pool:
        p=pd.concat(list(pool.map(lambda ag:fold(d,code,ag),items)),ignore_index=True)
    p.to_csv(dest/'predictions.csv',index=False)
    report(p,dest)
    m=dict(stage=stage,source=SOURCE,protocol=locked,model=digest(code.encode()),
           predictions=digest((dest/'predictions.csv').read_bytes()))
    (dest/'manifest.json').write_text(json.dumps(m,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
