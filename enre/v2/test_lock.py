import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import bench,engine
class Guard(unittest.TestCase):
 def test_changed_protocol(self):
    with tempfile.TemporaryDirectory() as t:
        import shutil
        for name in list(bench.check())+['protocol.lock']:
            shutil.copy(bench.ROOT/name,t)
        (Path(t)/'judge.py').write_text('edited')
        with patch.object(bench,'ROOT',Path(t)),self.assertRaises(ValueError):bench.check()
 def test_freeze(self):
    with tempfile.TemporaryDirectory() as t:
        dest=Path(t)/'inner'
        with patch.object(engine,'plan',lambda:[(4440,48),(4440,0)]):
            bench.main('inner',DATA,'ridge_example.py',dest)
        code,items=bench.select('outer',dest)
        self.assertEqual(len(items),104)
        self.assertEqual(code,Path('ridge_example.py').read_text())
        (dest/'candidate.txt').write_text('# replaced')
        with self.assertRaises(ValueError):bench.select('outer',dest)
if __name__=='__main__':
 import sys
 DATA=sys.argv.pop(1)
 unittest.main(verbosity=2)
