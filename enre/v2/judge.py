import pandas as pd,numpy as np
def score(p):
    y=p.actual;err=p.point-y
    truth=(y<p.q05)|(y>p.q95)
    flag=(p.point<p.q05)|(p.point>p.q95)
    tp=int((truth&flag).sum());den=int(truth.sum()+flag.sum())
    miss=(p.lower-y).clip(lower=0)+(y-p.upper).clip(lower=0)
    return dict(n=len(y),MAE=err.abs().mean(),RMSE=np.sqrt((err**2).mean()),
        F1=2*tp/den if den else np.nan,TP=tp,FP=int(flag.sum())-tp,FN=int(truth.sum())-tp,
        Winkler=(p.upper-p.lower+20*miss).mean(),coverage=(miss==0).mean(),width=(p.upper-p.lower).mean(),bias=err.mean())
def scenarios(p):
    return {'all':p.hour>=0,'day1':p.lead<=24,'day2':p.lead>24,'midday':p.hour.between(10,15),
            'evening':p.hour.between(17,20),'high_load':p.high_load,'high_solar':p.high_solar,
            'high_price':p.actual>p.q95,'low_price':p.actual<p.q05,
            'ordinary':p.actual.between(p.q05,p.q95),'early':p.week<=52,'late':p.week>52}
def report(p,dest):
    rows=[];folds=[]
    for (g,s),v in p.groupby(['gap','stage']):
        for label,mask in scenarios(v).items():
            if mask.any():
                metrics=score(v[mask])
                if label in ['high_price','low_price','ordinary']:metrics['F1']=np.nan
                rows.append(dict(gap=g,stage=s,scenario=label,**metrics))
        for a,z in v.groupby('origin'):
            folds.append(dict(gap=g,stage=s,origin=a,week=z.week.iloc[0],**score(z)))
    pd.DataFrame(rows).to_csv(dest/'scenarios.csv',index=False)
    pd.DataFrame(folds).to_csv(dest/'folds.csv',index=False)
    # Paired circular block bootstrap on contiguous weeks, descriptive only.
    summary=[]
    for s,v in p.groupby('stage'):
        e=v.assign(ae=(v.point-v.actual).abs()).groupby(['origin','gap']).ae.mean().unstack()
        for gap in sorted(set(e.columns)-{0}):
            diff=(e[gap]-e[0]).to_numpy()
            rng=np.random.default_rng(17);n=len(diff)
            idx=(rng.integers(n,size=(3000,(n+3)//4,1))+np.arange(4))%n
            boot=diff[idx.reshape(3000,-1)[:,:n]].mean(axis=1)
            lo,hi=np.quantile(boot,[.025,.975])
            summary.append(dict(stage=s,weeks=n,gap=gap,MAE_delta_vs_0=diff.mean(),p025=lo,p975=hi))
    pd.DataFrame(summary).to_csv(dest/'paired.csv',index=False)
