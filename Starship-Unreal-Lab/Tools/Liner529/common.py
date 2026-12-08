import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Liner529'
H=L/'Automation/Work/Release382Assets'
STATES=['stairs','approach','seated']
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
