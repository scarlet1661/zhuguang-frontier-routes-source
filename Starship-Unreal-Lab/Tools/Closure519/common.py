import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2]
SHIP=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P=SHIP/'candidate-p23-cockpit-closure'
E=L/'Automation/Evidence/Closure519'
H=L/'Automation/Work/Release382Assets'
F='/Game/Wayfarer/Inspection519/C03Closure'
CP=L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-closure-main517.json'
STATES=['approach-before','approach-after','seated-before','seated-after','left-after','right-after']
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
