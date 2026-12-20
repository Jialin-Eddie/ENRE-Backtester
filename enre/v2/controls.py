"""Trusted audit only. Deliberate errors never enter model selection."""
from engine import *
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
d=load(sys.argv[1]);y=d.lmp
pd.DataFrame([dict(lag=k,level=y.autocorr(k),change=y.diff().autocorr(k),
                    hour_adjusted=(y-y.groupby(d.hour).transform('mean')).autocorr(k)) for k in [1,24,48,120,168,336]]).to_csv('dependence.csv',index=False)
rows=[]
for a,g in plan():
    h,f=split(d,a,g)
    # Poison every forbidden LMP/fuel value; also change subsequent covariates.
    bad=d.copy()
    bad.loc[a-g:,['lmp','fuel_price']]=1e7
    bad.loc[a+48:,'load_local']=-1e6
    u,v=split(bad,a,g)
    assert u.equals(h) and v.equals(f)
    clean=StandardScaler().fit(h);twin=StandardScaler().fit(u)
    assert np.array_equal(clean.mean_,twin.mean_) and np.array_equal(clean.scale_,twin.scale_)
    wrong=StandardScaler().fit(bad)
    assert not np.array_equal(wrong.mean_,StandardScaler().fit(d).mean_)
    assert h.index.max()+1==a-g
    if g!=168:continue
    def x(df):
        return np.column_stack([df.load_system,df.solar_system,df.load_local,df.solar_local,np.eye(24)[df.hour]])
    X=x(h);Z=x(f);Y=h.lmp.to_numpy();target=y.iloc[a:a+48].to_numpy()
    rng=np.random.default_rng(a)
    for name,model,labels in [('tree',DecisionTreeRegressor(random_state=17),Y),
           ('ridge',make_pipeline(StandardScaler(),Ridge(alpha=10)),Y),
           ('shuffle_tree',DecisionTreeRegressor(random_state=17),rng.permutation(Y))]:
        model.fit(X,labels)
        rows.append(dict(origin=a,method=name,train_mae=np.abs(model.predict(X)-labels).mean(),
                         test_mae=np.abs(model.predict(Z)-target).mean()))
    rows.append(dict(origin=a,method='historical_mean',train_mae=np.abs(Y-Y.mean()).mean(),test_mae=np.abs(target-Y.mean()).mean()))
    # White-noise canary: unique synthetic key; full-data fit is deliberately invalid.
    z=rng.normal(size=a+48)
    train=z[:a-g];future=z[a:]
    for name,n in [('noise_clean',len(train)),('noise_leaked',len(z))]:
        m=DecisionTreeRegressor(random_state=17).fit(np.arange(n)[:,None],z[:n])
        rows.append(dict(origin=a,method=name,train_mae=np.abs(m.predict(np.arange(len(train))[:,None])-train).mean(),
                 test_mae=np.abs(m.predict(np.arange(a,a+48)[:,None])-future).mean()))
p=pd.DataFrame(rows)
p.to_csv('negative_controls.csv',index=False)
summary=p.groupby('method')[['train_mae','test_mae']].mean()
assert summary.loc['noise_leaked','test_mae']<1e-9 and summary.loc['noise_clean','test_mae']>.7
assert summary.loc['shuffle_tree','test_mae']>summary.loc['historical_mean','test_mae']
print('264 input/standardization invariance checks passed; 264 full-sample scaler errors caught')
print(summary);print(pd.read_csv('dependence.csv'))
