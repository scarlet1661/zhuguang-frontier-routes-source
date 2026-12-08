"""Bind only the mechanical increment to the already tested interior."""
import copy,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel454'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
d=read(P/'data/m1.json');m=read(P/'data/mechanisms-p1.json');scene=read(LAB/'Automation/Evidence/Vessel453/scene.json')
oldgear={p for x in scene['mechanisms'] if x['id'].startswith('gear_') for p in x['movingParts']}
scene['meshes']=[x for x in scene['meshes'] if x['id'] not in oldgear and x['id']!='SM_C03_Hull']
scene['meshes'] += [dict(id=n,path='/Game/Wayfarer/Inspection454/C03P1/'+n) for n in read(P/'manifest.json')['fbx']]
scene['mechanisms']=[x for x in scene['mechanisms'] if not x['id'].startswith('gear_')]
scene['convex']=[x for x in scene['convex'] if x['part'] not in oldgear]
scene['convex'] += [dict(id=x['name'],part=x['file'],vertices=x['V']) for x in d['pieces']]
scene['jointMechanisms']=[];scene['parents']={};oracles=[]
def part(n,r):
    scene['parents'][n]=r['parent']
    return dict(id=n,pivot=r['localPivotUECm'],keys=[dict(t=float(k),matrix=v) for k,v in r['localToParent'].items()])
for id,g in m['landingGear'].items():
    scene['jointMechanisms'].append(dict(id=id,parts=[part(n,r) for n,r in g['parts'].items()]))
    for t in m['keys']:
        oracles.append(dict(mechanism=id,t=t,poses={n:r[f'{t:.2f}'] for n,r in g['shipSpace'].items()}))
for id,r in m['liftRamps']['ramps'].items():
    scene['jointMechanisms'].append(dict(id=id,parts=[part(r['file'],r)]))
    # All three at deck height: ground flap stays up until the platform is lowered.
    if id!='lift_ramp_ground':
        for t in (0,.5,1):oracles.append(dict(mechanism=id,t=t,poses={r['file']:r['localToParent'][f'{t:.2f}']}))
verts=[];tri=[]
for p in d['hull']['pieces']:
    off=len(verts);verts+=p['V']
    for f in p['F']:
        for i in range(1,len(f)-1):tri.extend([off+f[0],off+f[i],off+f[i+1]])
scene['outerSkin']=dict(vertices=verts,triangles=tri)
scene['sourceSha256sums']=sha(P/'SHA256SUMS.txt')
write(E/'scene.json',scene)
write(E/'oracles.json',dict(poses=oracles,vertices={n:p['vertices'] for n,p in read(E/'cpu.json')['parts'].items() if n!='SM_C03_Hull'},
    source='Frozen authored shipSpace matrices, independently exported; runtime interpolates local matrices with hinge-preserving rotation.',
    frame='Column matrices transposed once into UE FTransform; axisUE is a reflected ordinary vector, do not use the raw angle sign as an Unreal quaternion.'))
candidate=HERE/'candidate/Private';candidate.mkdir(parents=True,exist_ok=True)
for n in ('WayfarerVesselInterior.h','WayfarerVesselInterior.cpp'):
    src=LAB/'Tools/Vessel453/candidate/Private'/n
    if not (candidate/n).exists():(candidate/n).write_bytes(src.read_bytes())
verify=(LAB/'Tools/Vessel453/verify.py').read_text('utf-8-sig').replace('Vessel453','Vessel454').replace('MAIN453','MAIN454').replace('WF453','WF454')
verify=verify.replace("assets=read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['meshes']", "assets=read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['meshes'] | read(E/'native/assets.json')['meshes']")
verify=verify.replace("q=host/'Content/Wayfarer/Inspection452/C03P0'/name", "q=host/p.relative_to(LAB/'Automation/Work/Release382Assets')")
verify=verify.replace("routes=sha(E/'routes.json')", "oracles=sha(E/'oracles.json')").replace("WF454_ROUTES=str(E/'routes.json')", "WF454_ORACLES=str(E/'oracles.json')")
verify=verify.replace("out=E/'native'/", "out=E/'mechanisms'/").replace("'walk',out", "'mechanisms',out")
verify=verify.replace('Isolated new vessel geometry assembly; native contact/CharacterMovement and marker placement only. No production changes, no saving, no old rule/UI regression. GPU and actual C03 selection remain pending.', 'Incremental parent transforms and actual geometry contacts for new gear and ramps; no prior walking/UI/transactions rerun. No save access or GPU.')
(HERE/'verify.py').write_bytes(verify.encode('utf8'))
print(dict(meshes=len(scene['meshes']),joints=len(scene['jointMechanisms']),oldWalksReused=13))
