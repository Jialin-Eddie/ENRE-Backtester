"""Minimal replaceable submission. Parameters are part of the frozen source."""
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
class Model:
    def __init__(self,gap):
        self.reg=make_pipeline(StandardScaler(),Ridge(alpha=10))
    def x(self,d):
        return np.column_stack([d.load_local,d.load_system,d.solar_local,d.solar_system,np.eye(24)[d.hour],np.eye(7)[d.weekday-1]])
    def fit(self,h):
        split=len(h)-672
        train,cal=h.iloc[:split],h.iloc[split:]
        self.reg.fit(self.x(train),train.lmp)
        self.radius=np.quantile(np.abs(self.reg.predict(self.x(cal))-cal.lmp),.9)
    def predict(self,f):
        p=self.reg.predict(self.x(f))
        return np.column_stack([p,p-self.radius,p+self.radius])
