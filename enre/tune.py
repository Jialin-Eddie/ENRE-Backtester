"""Operator-side inner search. Supply candidates in predeclared order."""
import hashlib, json, math, subprocess, sys, tempfile, io, tarfile
from pathlib import Path

TREE = '6be51bd3f9e491fe95ad44c2526a4f65363b6272'
BUDGET, PATIENCE, MIN_GAIN = 20, 5, 0.005

def checkpoint(best, stale, score):
    if not math.isfinite(score) or score < 0:
        raise ValueError('Invalid inner MAE')
    if best is None or score < best * (1 - MIN_GAIN):
        return score, 0
    return best, stale + 1

def git(*args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(Path(__file__).resolve().parents[1]),*args])

def snapshot(dest):
    tree = git('rev-parse','HEAD:enre/v2').decode().strip()
    if tree != TREE:
        raise ValueError('Wrong evaluator version')
    with tarfile.open(fileobj=io.BytesIO(git('archive',TREE))) as archive:
        archive.extractall(dest,filter='data')

def main(data, output, *models):
    import csv
    if not 1 <= len(models) <= BUDGET:
        raise ValueError('Supply 1 to 20 candidates')
    src = [Path(path).read_bytes() for path in models]
    hashes = [hashlib.sha256(b).hexdigest() for b in src]
    if len(set(hashes)) != len(hashes):
        raise ValueError('Duplicate candidate')
    root = Path(output).resolve()
    root.mkdir(parents=True,exist_ok=False)
    (root/'plan.json').write_text(json.dumps(dict(tree=TREE,models=hashes,budget=BUDGET,
        patience=PATIENCE,min_gain=MIN_GAIN,objective='inner gap 0 MAE'),indent=2))
    best, stale, winner = None, 0, None
    with tempfile.TemporaryDirectory() as tmp:
        snapshot(tmp)
        for i, b in enumerate(src,1):
            dst = root / f'run{i:02d}'
            path = root / f'candidate{i:02d}.txt'
            path.write_bytes(b)
            subprocess.run([sys.executable,'-B',str(Path(tmp)/'bench.py'),'inner',
                            str(Path(data).resolve()),str(path),str(dst)],check=True)
            with (dst/'scenarios.csv').open() as f:
                row, = [r for r in csv.DictReader(f) if (r['stage'],r['scenario'],r['gap'])==('inner','all','0')]
            score = float(row['MAE'])
            best, stale = checkpoint(best,stale,score)
            if stale == 0:
                winner = dst.name
            with (root/'log.jsonl').open('a') as f:
                print(json.dumps(dict(run=dst.name,score=score,stale=stale,winner=winner)),file=f)
            if stale >= PATIENCE:
                break
    print(winner, best)

if __name__ == '__main__':
    main(*sys.argv[1:])
