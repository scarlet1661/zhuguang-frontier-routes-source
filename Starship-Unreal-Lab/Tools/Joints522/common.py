import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2]
SHIP=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P=SHIP/'candidate-p24-cockpit-joints'
E=L/'Automation/Evidence/Joints522'
O=E/'normal'
H=L/'Automation/Work/Release382Assets'
F='/Game/Wayfarer/Inspection522/C03Joints'
CP=L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-joints-main519.json'
STATES=['approach','seated','left','right']
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
