import unittest, tempfile,sys
from engine import *
from judge import score,scenarios
from baseline import Model
from sklearn.preprocessing import StandardScaler
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=load(sys.argv_source)
    def test_time(self):
        for gap in [0,48,120,168]:
            origins=[a for a,g in plan() if g==gap]
            self.assertEqual(len(origins),66)
            self.assertEqual(sum(a<66*168 for a in origins),40)
            self.assertTrue(np.all(np.diff(origins)==168))
            for a in origins:
                h,f=split(self.d,a,gap)
                self.assertEqual(h.index[-1]+1+gap,a)
                self.assertEqual(len(f),48)
                self.assertEqual(f.weekday.iloc[0],4)
                self.assertLessEqual(a+48,N)
                self.assertFalse(set(['lmp','fuel_price'])&set(f))
    def test_holdout(self):
        self.assertEqual(len(self.d),17544-12*168)
        with self.assertRaises(ValueError):split(self.d,N,48)
    def test_poison(self):
        a,g=plan()[0];mut=self.d.copy()
        mut.loc[a-g:,['lmp','fuel_price']]=1e9
        mut.loc[a+48:,'load_local']=-1e12
        h,f=split(self.d,a,g);u,v=split(mut,a,g)
        pd.testing.assert_frame_equal(h,u);pd.testing.assert_frame_equal(f,v)
        np.testing.assert_array_equal(StandardScaler().fit(h).mean_,StandardScaler().fit(u).mean_)
        code=(ROOT/'baseline.py').read_text()
        np.testing.assert_array_equal(run(code,h,f,g),run(code,u,v,g))
    def test_isolation(self):
        a,g=plan()[0];h,f=split(self.d,a,g)
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/'marker';marker.write_text('safe')
            probe="""import pathlib,socket
class Model:
 def __init__(self,gap):pass
 def fit(self,h):
  assert 'lmp' in h
  for path in PATHS:
   assert not pathlib.Path(path).exists()
  try: pathlib.Path(MARKER).write_text('changed')
  except OSError: pass
  else: raise AssertionError()
  try: socket.socket()
  except PermissionError: pass
  else: raise AssertionError()
 def predict(self,f):
  assert 'lmp' not in f and 'fuel_price' not in f
  return [[0,-1,1]]*48
"""
            paths=[str(marker),str(ROOT/'judge.py'),str(Path(sys.argv_source).resolve()),'/proc/1/root']
            probe=probe.replace('PATHS',repr(paths)).replace('MARKER',repr(str(marker)))
            validate(run(probe,h,f,g))
            self.assertEqual(marker.read_text(),'safe')
    def test_reject(self):
        for x in [np.ones((47,3)),[[0,3,2]]*48,[[np.nan,0,1]]*48,[[0,-np.inf,0]]*48,[[0]*4]*48]:
            with self.assertRaises(ValueError):validate(x)
    def test_metrics(self):
        p=pd.DataFrame(dict(actual=[-1,3,1],point=[-1,1,3],q05=0,q95=2,lower=0,upper=2))
        r=score(p)
        self.assertEqual(r['F1'],.5);self.assertAlmostEqual(r['Winkler'],46/3)
        self.assertAlmostEqual(r['coverage'],1/3);self.assertAlmostEqual(r['MAE'],4/3)
        self.assertAlmostEqual(r['RMSE'],(8/3)**.5)
    def test_threshold(self):
        p=pd.DataFrame(dict(actual=[0,2],point=[0,2],q05=0,q95=2,lower=0,upper=2))
        self.assertTrue(np.isnan(score(p)['F1']))
    def test_scenarios(self):
        a,g=plan()[0];code='class Model:\n def __init__(self,g):pass\n def fit(self,h):pass\n def predict(self,f):return [[1,0,2]]*48'
        p=fold(self.d,code,(a,g));s=scenarios(p)
        self.assertTrue(((s['day1']^s['day2'])).all())
        self.assertEqual(sum(s[k].sum() for k in ['high_price','low_price','ordinary']),48)
        self.assertAlmostEqual(p.q05.iloc[0],self.d.lmp.iloc[a-168:a].quantile(.05))
if __name__=='__main__':
    sys.argv_source=sys.argv.pop(1)
    unittest.main(verbosity=2)
