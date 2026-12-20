"""Operator-owned SSH forced command. Inputs: candidate source on stdin only."""
import os, sys, json, hashlib, tempfile, fcntl, datetime, signal
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import bench
DATA=Path('/srv/enre/data/train.csv')
STATE=Path('/srv/enre/log')
def submit(raw):
    if os.environ.get('SSH_ORIGINAL_COMMAND') or not 0<len(raw)<=65536:raise ValueError()
    text=raw.decode('utf8')
    if '\0' in text:raise ValueError()
    protocol=bench.check()
    day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    with (STATE/'submit.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if len(list(STATE.glob(day+'-*')))>=10:raise ValueError()
        job=Path(tempfile.mkdtemp(prefix=day+'-',dir=STATE))
        src=job/'submission.txt';src.write_bytes(raw)
        bench.main('inner',DATA,src,job/'run')
        import pandas as pd
        table=pd.read_csv(job/'run/scenarios.csv')
        view=table[(table.stage=='inner') & (table.scenario=='all')][['gap','MAE','RMSE','F1','Winkler','coverage']]
        if sorted(view.gap.tolist())!=[0,48,120,168]:raise ValueError()
        result=dict(job=job.name,candidate=hashlib.sha256(raw).hexdigest(),
                    protocol=hashlib.sha256((ROOT/'protocol.lock').read_bytes()).hexdigest(),
                    metrics=json.loads(view.to_json(orient='records',double_precision=5)))
        (job/'receipt.json').write_text(json.dumps(result))
        return result
if __name__=='__main__':
    os.umask(0o077)
    try:
        signal.alarm(20)
        data=sys.stdin.buffer.read(65537)
        signal.alarm(0)
        print(json.dumps(submit(data)))
    except Exception:
        print('{"error":"submission rejected"}')
        sys.exit(1)
