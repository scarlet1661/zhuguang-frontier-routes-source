"""Screen real orbit positions against the installed berth. No game or camera setting is changed."""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools/Foundation574'))
from check_views import read, write, sha, xyz, ue_basis

e=lab/'Automation/Evidence'
base=e/'Mouth624'
out=e/'Workface626/orbit-study'
out.mkdir(parents=True,exist_ok=True)
live=lab/'Content/World428/Data/assembly.json'
assert sha(live)==read(base/'desktop-installation.json')['installedAssemblySHA']
frame=base/'terminal/shipping/720'
sample=read(frame/'phase-108.json')['presentationMetrics']['samples'][-1]
assert sample['file']=='berth-wide.png' and sample['phase']=='inactive'
assert sha(frame/sample['file'])==read(frame/'originals.json')[sample['file']]
camera=read(base/'workface-study/geometry.json')['camera']
eye0=xyz(sample['siteCameraCm'])/100
center=eye0+160*np.array(camera['basis'][0])
assert np.linalg.norm(center-[0,0,1])<.001 and sample['fov']==52
center=np.array([0.,0.,1.])
geometry=read(e/'Transfer622/clear/blockout.json')
with np.load(geometry['siteFile']) as file:
    scene={name:file[name] for name in file}
scene['foundation574/rock00']=np.load(e/'Rim621/candidate-rim.npy')
scene['northWall']=np.array(geometry['vertices'])[geometry['faces']]
scene['berth'][:,:,2]=-1.655
names=list(scene)
ends=np.cumsum([len(scene[n]) for n in names])
vertices=np.concatenate(list(scene.values())).reshape(-1,3)
tree=BVHTree.FromPolygons(vertices.tolist(),np.arange(len(vertices)).reshape(-1,3).tolist(),all_triangles=True)
targets=read(base/'workface-study/geometry.json')['surfaceDistance']['002']
line=np.linspace(targets['wallSiteMetres'],targets['equipmentSiteMetres'],61)+[0,0,1]
focal=640/np.tan(np.deg2rad(26))

def trace(eye,direction,distance):
    return tree.ray_cast(Vector(eye),Vector(direction),distance)[2]

def assess(yaw,pitch,radius):
    axes=ue_basis([-pitch,yaw+180,0])
    eye=center-radius*axes[0]
    # Reject arms crossing the station or coming close to it. This
    # screens render triangles, not Unreal's authoritative sphere sweep.
    for t in np.arange(0,radius,2):
        location,_,_,dist=tree.find_nearest(Vector(center-t*axes[0]))
        if dist<1.5:return None
    if trace(center,-axes[0],radius) is not None:return None
    for t in [radius]:
        if tree.find_nearest(Vector(center-t*axes[0]))[3]<1.5:return None
    q=(line-eye)@axes.T
    px=640+focal*q[:,1]/q[:,0]
    py=360-focal*q[:,2]/q[:,0]
    inframe=(q[:,0]>0)&(px>5)&(px<1275)&(py>60)&(py<595)
    blockers=[]
    for point,visible in zip(line,inframe):
        if not visible:
            blockers.append('offscreen')
            continue
        d=point-eye
        length=float(np.linalg.norm(d))
        hit=trace(eye,d/length,length-.30)
        blockers.append(names[int(np.searchsorted(ends,hit,side='right'))] if hit is not None else '')
    runs=[];run=0
    for owner in blockers:
        if not owner:run+=1
        elif run:runs.append(run);run=0
    runs.append(run)
    return dict(yaw=yaw,pitch=pitch,radius=radius,eye=eye.tolist(),clear=blockers.count(''),
        inFrame=int(inframe.sum()),longest=max(runs),sourceClear=not blockers[0],crusherNearClear=not blockers[-2],
        screenSpan=round(float(np.hypot(px[-1]-px[0],py[-1]-py[0])),1),blockers=blockers,
        pixels=np.round(np.array([px,py]).T,2).tolist())

original=assess(-45,float(-xyz(sample['rotation'])[0]),160)
assert np.linalg.norm(eye0-original['eye'])<.01
rows=[]
for radius in [43,90,160]:
    for pitch in [14,24,34,44,54,64]:
        for yaw in range(-180,180,5):
            r=assess(yaw,pitch,radius)
            if r is not None:rows.append(r)
ranked=sorted((r for r in rows if r['inFrame']==61 and r['sourceClear'] and r['screenSpan']>150),
              key=lambda r:(r['longest'],r['clear'],-r['pitch'],r['screenSpan']),reverse=True)
def compact(r):return {k:v for k,v in r.items() if k not in ('pixels','blockers')}
best=ranked[0] if ranked else max(rows,key=lambda r:(r['inFrame'],r['longest'],r['clear']))
def excluded(ids):
    points=np.concatenate([mesh for name,mesh in scene.items() if name not in ids]).reshape(-1,3)
    subset=BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)
    visible=[]
    for point in line:
        d=point-eye0;distance=float(np.linalg.norm(d))
        visible.append(subset.ray_cast(Vector(eye0),Vector(d/distance),distance-.30)[2] is None)
    return visible

tests=[(),('reuse00',),('reuse03',),('000',),('reuse00','reuse03'),('reuse00','reuse03','000')]
counterfactuals=[]
for ids in tests:
    vis=excluded(ids)
    if not ids:assert vis==[not name for name in original['blockers']]
    counterfactuals.append(dict(excluded=ids,visible=sum(vis),samples=vis))
most=max(ranked,key=lambda r:r['clear']) if ranked else None
result=dict(source=sha(live),frameSHA=sha(frame/sample['file']),reference=original,best=best,
    positionsTested=72*6*3,clearArms=len(rows),options=[compact(r) for r in ranked[:10]],
    readableFramings=len(ranked),mostClear=compact(most) if most else None,
    originalCameraCounterfactuals=counterfactuals,
    note='CPU visibility of 61 points along a 120.8 m construction line raised 1 m; not a built conveyor. Static site triangle proxies. Actual camera collision, ship, HUD and photo readability require native verification.')
write(out/'orbit.json',result)
print(compact(original), compact(best),len(rows))
