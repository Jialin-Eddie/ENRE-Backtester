"""Runs inside a fresh read-only namespace. No evaluator imports."""
import sys,json
import pandas as pd
import numpy as np
r=json.load(sys.stdin)
h=pd.DataFrame(r['history'])
f=pd.DataFrame(r['future'])
env={'__name__':'candidate'}
exec(compile(r['code'],'candidate.py','exec'),env)
# Only training observations reach the fit API.
model=env['Model'](r['gap'])
model.fit(h)
pred=np.asarray(model.predict(f),dtype=float)
print(json.dumps(pred.tolist(),allow_nan=False))
