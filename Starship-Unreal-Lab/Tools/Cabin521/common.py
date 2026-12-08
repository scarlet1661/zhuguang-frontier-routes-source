import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Cabin521'
O=E/'normal'
STATES=['approach','seated','stairs']
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
