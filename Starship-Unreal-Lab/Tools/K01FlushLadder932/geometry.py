"""Cut the storage bay and its one-piece sliding skin directly from MAIN931."""
import sys, json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Transom920.model.inspect import base
from K01ServiceLadder930 import geometry as g
from Exterior748.model import clip
out=here.parents[1]/'Automation/Evidence/K01FlushLadder932'
model=out/'model';model.mkdir(parents=True,exist_ok=True)
io=g.io;io.HERE=model
body,row,uv=base(out.parent/'K01RoofLadder931/model')
original=np.array(body.faces);slots=np.array(body.slots);xyz=original[:,:,:3]
tree=BVHTree.FromPolygons(xyz.reshape(-1,3).tolist(),np.arange(len(xyz)*3).reshape(-1,3).tolist(),all_triangles=True)
def skin(x,z):
    hit=tree.ray_cast((x,-620,z),(0,1,0),650.)[0]
    if hit is None:raise ValueError((x,z))
    return hit.y
parts={}
def emit(key,mesh,materials,pivot=(0,0,0),prefix='/Game/K01Flush932',donor=None):
    used=sorted(set(mesh.slots));mats=list(materials.items())
    mesh.slots=[used.index(v) for v in mesh.slots];materials=dict(mats[i] for i in used)
    io.ASSET=prefix;io.ORIGINS[key]=np.array(pivot)
    parts[key]=io.register(key,mesh,materials,uv,donor,{'sourcePivotCm':list(pivot)})
outer=g.outline(325,405,91,306,3.5);inner=g.outline(325.32,404.68,91.32,305.68,3.18)
keep=np.ones(len(xyz),bool);cuts=io.Surface();door=io.Surface();liner=io.Surface()
sel=(xyz[:,:,0].max(1)>325)&(xyz[:,:,0].min(1)<405)&(xyz[:,:,2].max(1)>91)&(xyz[:,:,2].min(1)<306)&(xyz[:,:,1].min(1)<-318)&(xyz[:,:,1].max(1)>-375)
for i in np.flatnonzero(sel):
    face,rim=clip(original[i],outer,True)
    if face is None or len(face)<3:continue
    x,y,z=face[:,:3].mean(0)
    if abs(y-skin(x,z))>1.0:continue
    keep[i]=False
    for r in rim:cuts.add(r,slots[i])
    inside,_=clip(face,inner)
    if inside is not None and len(inside)>2:door.add(inside,slots[i])
    back=face.copy();back[:,1]+=53;liner.add(back,g.SAGE)
assert len(door.faces)>2 and 0<(~keep).sum()<300
body.faces=list(original[keep])+cuts.faces;body.slots=list(slots[keep])+cuts.slots
emit('part_02484',body,row['slotAssets'],row['pivotCm'],row['asset'].split('/Meshes')[0],row['sha256'])
# Each boundary edge is subdivided at the source triangles so the curved upper return follows the skin.
bounds={}
for f in door.faces:
    for a,b in zip(f,np.roll(f,-1,axis=0)):
        key=tuple(sorted([tuple(a[:3].round(4)),tuple(b[:3].round(4))]))
        if key in bounds:del bounds[key]
        else:bounds[key]=(a[:3].copy(),b[:3].copy())
outer_faces=len(door.faces);lip=list(row['slotAssets']).index('mat_0237')
for f in list(door.faces):
    back=f[::-1].copy();back[:,1]+=.86;back[:,3:6]*=-1;door.add(back,lip)
for a,b in bounds.values():
    q=np.array([a,b,b+[0,.86,0],a+[0,.86,0]])
    g.face(door,q,np.cross(b-a,[0,1,0]),lip)
emit('SM_K01_FlushSkin',door,row['slotAssets'])
# Aft side opens into a shallow sleeve; its lip is interrupted where the cover travels.
for a,b in bounds.values():
    A=a.copy();B=b.copy()
    for point in (A,B):
        point[0]+=(.32 if point[0]>402 else -.32 if point[0]<328 else 0)
        point[2]+=(.32 if point[2]>302 else -.32 if point[2]<95 else 0)
        point[1]=skin(point[0],point[2])
    start=12. if (A[0]+B[0])/2<328 else 0.
    mid=(A+B)/2
    g.face(liner,[A+[0,start,0],B+[0,start,0],B+[0,53,0],A+[0,53,0]],[365-mid[0],0,199-mid[2]],g.SAGE)
for x in (336.,394.):
    for z in (107.,196.):
        g.slab(liner,(x,skin(x,z)+51,z),(8,4,9),g.FRAME,1.1)
for z in (220.,247.,274.,300.):
    for x in (339.,391.):
        g.slab(liner,(x,skin(x,z)+51,z),(7,4,6),g.FRAME,1.)
# Retain the existing four roof landing grip strips and the small socket rims.
for x,roofz in ((329,316.60),(401,315.37)):
    for y,dz in ((-309,0),(-266,6.9)):
        g.tube(liner,(x,y,roofz+dz-.9),(x,y,roofz+dz+.65),2.7,g.SAGE)
for y,z in ((-318,314.0),(-309,316.1),(-300,317.55),(-291,318.86)):
    g.tube(liner,(344,y,z+.3),(386,y,z+.3),.65,g.FRAME)
emit('SM_K01_FlushBay',liner,g.MATERIALS)
# The reference geometry on both sides of the seam came from identical triangle interpolation.
# Check the lateral storage path against the uncut stock skin, including the roof bevel.
exterior=np.concatenate(door.faces[:outer_faces])[:,:3]
clear=[]
for dist in np.linspace(0,83,45):
    for p in exterior:
        clear.append(p[1]+7-skin(p[0]-dist,p[2]))
assert min(clear)>1.,min(clear)
report={'nativeMeshes':len(parts),'cutSourceFaces':int((~keep).sum()),'coverOuterTriangles':outer_faces,'seamCm':.32,'pocketDepthCm':53,'doorStrokeCm':83,'slideSkinClearanceCm':round(min(clear),3),
'fixtureYs':[[skin(x,z)+51 for x in (336,394)] for z in (196,107)],'upperYs':[[skin(x,z)+51 for x in (339,391)] for z in (220,247,274,300)]}
(model/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))
(out/'layout.json').write_text(json.dumps(report,indent=2))
print(report)

