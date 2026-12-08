import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2]
SHIP=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P=SHIP/'candidate-p22-cockpit-surfaces'
E=L/'Automation/Evidence/Cockpit517'
H=L/'Automation/Work/Release382Assets'
F='/Game/Wayfarer/Inspection517/C03Cockpit'
OLD='/Game/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior'
CP=L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-surface-main516.json'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')

