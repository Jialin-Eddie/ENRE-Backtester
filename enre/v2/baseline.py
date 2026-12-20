import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

class Model:
    def __init__(self,gap):
        self.gap=gap
    def features(self,d):
        x=d[['hour','weekday','solar_system','load_system','solar_local','load_local']].copy()
        # A single fixed lag design for the four information sets.
        for lag in [216,240,336]:
            x['price'+str(lag)]=d.lmp.shift(lag)
        x['fuel']=d.fuel_price.shift(216)
        for w in (48,168):
            x['avg'+str(w)]=d.lmp.shift(216).rolling(w).mean()
        return x
    def fit(self,h):
        self.h=h.copy()
        self.est=HistGradientBoostingRegressor(max_iter=65,max_leaf_nodes=15,learning_rate=.08,
            l2_regularization=2,early_stopping=False,random_state=17)
        x=self.features(h)
        self.est.fit(x.iloc[336:],h.lmp.iloc[336:])
        # Simple historical interval proxy, not calibrated to the fitted tree.
        delta=(h.lmp-h.lmp.shift(168)).abs()
        self.width=delta.groupby(h.hour).quantile(.90)
    def predict(self,f):
        d=pd.concat([self.h,pd.DataFrame(index=range(self.gap)),f],ignore_index=True)
        x=self.features(d).tail(48)
        if x.isna().any().any(): raise ValueError('missing predictor')
        p=self.est.predict(x)
        w=f.hour.map(self.width).to_numpy()
        return np.column_stack([p,p-w,p+w])
