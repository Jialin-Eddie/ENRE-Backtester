import unittest, tempfile, os,sys
from unittest.mock import patch
from pathlib import Path
import gateway,engine
class TestGateway(unittest.TestCase):
 def test_fixed(self):
    with patch.dict(os.environ,{'SSH_ORIGINAL_COMMAND':'outer'}),self.assertRaises(ValueError):
        gateway.submit(b'x')
    with self.assertRaises(ValueError):gateway.submit(b'x'*65537)
 def test_inner_only(self):
    with tempfile.TemporaryDirectory() as temp,patch.object(gateway,'STATE',Path(temp)),patch.object(gateway,'DATA',DATA),patch.object(engine,'plan',lambda:[(4440,g) for g in (168,120,48,0)]):
        r=gateway.submit(Path('baseline.py').read_bytes())
        self.assertEqual(len(r['metrics']),4)
        self.assertEqual(set(r['metrics'][0]),{'gap','MAE','RMSE','F1','Winkler','coverage'})
        self.assertEqual(set(r),{'job','candidate','protocol','metrics'})
if __name__=='__main__':
 DATA=sys.argv.pop(1)
 unittest.main(verbosity=2)
