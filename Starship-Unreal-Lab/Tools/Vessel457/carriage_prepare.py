"""Receive only the changed carriage, keeping eight support imports and timing."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel457'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow'),str(P/'source')]
from Session370.capture import read,write,sha
from Workflow.handoff import record
import fbx_raw
registry=record(P,'1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206')
m=read(P/'manifest.json');assert len(m['fbx'])==1
for name,item in m['fbx'].items():
    f=fbx_raw.model_mesh(P/item['fbx'],name)
    assert f['materials']==['mat_0003'] and len(f['uvs'])==2 and sum(len(x)-2 for x in f['polygons'])==180
write(E/'carriage-cpu.json',dict(identityVerified=True,packageSha256sums=sha(P/'SHA256SUMS.txt'),registry=str(registry),
    authorsChecksReused=21,authorChecksRerun=False,triangles=180,onlyChangedMesh=name,installed=False,gpuVerified=False,
    acceptedScope='Greybox sliding channel, original top and stroke retained. 0.18cm roof is not a load-bearing certification. Robot contact sites remain proposals until native adaptation.'))
for old,new in [('repair_native_assets.py','carriage_native_assets.py'),('repair_import_assets.py','carriage_import_assets.py'),('repair_check_import.py','carriage_check_import.py')]:
    s=(LAB/'Tools/Vessel455'/old).read_text('utf-8-sig')
    for a,b in [('Vessel455','Vessel457'),('WF455R','WF457C'),('candidate-p1-mechanisms-r1','candidate-p2-lift-support-r1'),
        ('Inspection455/C03P1R1','Inspection457/C03Carriage'),('repair-native','carriage-native'),('repair-cpu','carriage-cpu'),
        ('repair_native_assets.py','carriage_native_assets.py'),('3 repaired','1 repaired carriage')]:s=s.replace(a,b)
    (T/new).write_bytes(s.encode('utf8'))
print(dict(files=read(registry)['total'],newFbx=1,triangles=180))
