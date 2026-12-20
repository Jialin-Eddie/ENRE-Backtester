from pathlib import Path
import hashlib,json
Path('protocol.lock').write_text(json.dumps({n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in ['bench.py','engine.py','isolate.py','worker.py','judge.py']},indent=2))
