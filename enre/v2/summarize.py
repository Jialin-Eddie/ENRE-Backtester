from pathlib import Path
import pandas as pd, numpy as np,zipfile
import bench
bench.check()
p=pd.read_csv('reference/predictions.csv')
assert len(p)==264*48 and p.origin.max()+48<=15528
r=[]
for (stage,gap),z in p.groupby(['stage','gap']):
    e=(z.point-z.actual).values.reshape(-1,48)
    r.append([stage,gap,np.corrcoef(e[:-1].flatten(),e[1:].flatten())[0,1],pd.Series(abs(e).mean(axis=1)).autocorr(1)])
r=pd.DataFrame(r,columns=['stage','gap','weekly_error_corr','weekly_MAE_corr'])
print(r);r.to_csv('error_dependence.csv',index=False)
