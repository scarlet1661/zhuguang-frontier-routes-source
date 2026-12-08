"""Register the eight new support assets and prepare a bounded native import."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel456'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow'),str(P/'source')]
from Session370.capture import read,write,sha
from Workflow.handoff import record
import fbx_raw
reg=record(P,'60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8')
manifest=read(P/'manifest.json');parts={}
for name,item in manifest['fbx'].items():
 m=fbx_raw.model_mesh(P/item['fbx'],name);v=[(x,-y,z) for x,y,z in m['vertices']]
 assert m['materials']==item['slots'] and len(m['uvs'])==2 and sum(len(f)-2 for f in m['polygons'])==item['triangles']
 b=[[min(p[j] for p in v) for j in range(3)],[max(p[j] for p in v) for j in range(3)]]
 error=max(abs(b[i][j]-item['boundsUECm'][k][j]) for i,k in enumerate(('min','max')) for j in range(3));assert error<.02
 parts[name]=dict(triangles=item['triangles'],bounds=b,slots=item['slots'],vertices=v,boundsErrorCm=error)
write(E/'support-cpu.json',dict(identityVerified=True,packageSha256sums=sha(P/'SHA256SUMS.txt'),parts=parts,authorsChecksReused=26,authorChecksRerun=False,
 blockers=['Closed carriage beam contains and is penetrated by unfolding support','Frozen carriage crosses aft threshold; local cutout required'],installed=False,gpuVerified=False))
for old,new in [('repair_native_assets.py','support_native_assets.py'),('repair_import_assets.py','support_import_assets.py'),('repair_check_import.py','support_check_import.py')]:
 s=(LAB/'Tools/Vessel455'/old).read_text(encoding='utf-8-sig')
 s=s.replace('Vessel455','Vessel456').replace('WF455R','WF456S').replace('candidate-p1-mechanisms-r1','candidate-p2-lift-support').replace('Inspection455/C03P1R1','Inspection456/C03Support')
 s=s.replace('repair-native','support-native').replace('repair-cpu','support-cpu').replace('repair_native_assets.py','support_native_assets.py').replace('3 repaired','8 new support')
 if new=='support_native_assets.py':
  extra=(HERE/'support_transform.py').read_text(encoding='utf-8-sig')
  s+='\n'+extra
 (HERE/new).write_bytes(s.encode('utf8'))
print(dict(files=read(reg)['total'],newFbx=len(parts),triangles=sum(v['triangles'] for v in parts.values())))
