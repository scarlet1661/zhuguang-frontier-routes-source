"""Bind the already imported eight supports to the repaired carriage scene."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel457'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support'
scene=read(E/'carriage-scene.json');scene['liftSupports']=[]
for name,row in read(P/'data/lift-support.json')['parts'].items():
    scene['meshes'].append(dict(id=name,path='/Game/Wayfarer/Inspection456/C03Support/'+name));scene['parents'][name]=row['parent']
    d=row['motion'];r=dict(id=name,parent=row['parent'],motion='fixed')
    if d['kind'].startswith('turns'):r.update(motion='turn',sign=-1 if d['angleRad'].startswith('-') else 1,pivot=[0,*d['pivotYZUECm']])
    elif d['kind'].startswith('slides'):r['motion']='slide'
    scene['liftSupports'].append(r)
write(E/'support-scene.json',scene)
