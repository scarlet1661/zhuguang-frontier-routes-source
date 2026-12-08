"""Make the B guide shoes and folded metal clamps on a private copy of the level cargo deck."""
import json
import sys
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01LiftDeck960 import model as base
io,pivot,key=base.io,base.pivot,base.key
out=base.out.parents[1]/"K01LiftDeck961/model"

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    parent=json.loads((base.out/"manifest.json").read_bytes())["parts"][key]
    source=base.out/parent["fbx"]
    assert base.side.sha256(source.read_bytes()).hexdigest()==parent["sha256"]
    raw,mesh=base.side.read(source)
    def face(v,n,slot):
        io.stern.facet(mesh,np.asarray(v)+pivot,n,slot)
    def tree(m):
        v=np.asarray(m.faces)[:,:,:3]-pivot
        return BVHTree.FromPolygons(v.reshape(-1,3).tolist(),np.arange(v.shape[0]*3).reshape(-1,3).tolist(),all_triangles=True)
    def hit(t,x,z):
        v=t.ray_cast((x,86,z),(0,-1,0))[0]
        return None if v is None else float(v.y)
    original=tree(mesh)
    # Fit a closed bezel to the existing pocket. Preserve any existing front triangles by
    # replacing just the planar fascia, including any partially authored patches.
    faces=np.array(mesh.faces)[:,:,:3]-pivot
    front=(np.abs(faces[:,:,1]-82.).max(1)<.001)&(np.abs(faces[:,:,0]).max(1)<92.351)&(faces[:,:,2].min(1)>=-8.321)&(faces[:,:,2].max(1)<=.491)
    count=int(front.sum())
    mesh.faces=[f for i,f in enumerate(mesh.faces) if not front[i]]
    mesh.slots=[s for i,s in enumerate(mesh.slots) if not front[i]]
    kept=len(mesh.faces)
    outer=[(-92.35,-8.32),(92.35,-8.32),(92.35,.49),(-92.35,.49)]
    inner=[(-73.,-6.1),(73.,-6.1),(73.,-1.3),(-73.,-1.3)]
    def xz(path,y):return [(x,y,z) for x,z in path]
    for i in range(4):
        j=(i+1)%4;face(xz([outer[i],outer[j],inner[j],inner[i]],82.),(0,1,0),0)

    def wall(a,b,mat):
        for i,v in enumerate(a):
            j=(i+1)%len(a)
            p=[v,a[j],b[j],b[i]]
            n=np.cross(np.subtract(p[1],p[0]),np.subtract(p[2],p[0]))
            mid=np.mean(p,axis=0)
            if np.dot(n,mid-np.mean(a+b,axis=0))<0:n=-n
            face(p,n,mat)
    def circle(x,z,r,n):
        t=np.arange(n)*2*np.pi/n+np.pi/6
        return list(zip(x+r*np.cos(t),z+r*np.sin(t)))
    for s in (-1,1):
        poly=[(s*x,z) for x,z in [(73.10,-6.63),(87.,-6.63),(91.74,-4.60),(91.74,-.55),(76.5,-.55),(73.10,-2.88)]]
        if s==-1:poly=poly[::-1]
        ctr=np.mean(poly,axis=0)
        inset=(ctr+(np.array(poly)-ctr)*[.973,.938]).tolist()
        wall(xz(poly,82.0),xz(poly,82.43),1)
        wall(xz(poly,82.43),xz(inset,82.64),1)
        well=circle(s*81,-3.43,.85,16)
        # The socket is recessed into the shoe. The original plate provides the backing.
        for tri in io.stern.tessellate(np.asarray(inset),[np.asarray(well)],None):
            face(xz(tri,82.64),(0,1,0),1)
        nut=circle(s*81,-3.43,.66,16)
        for a,b,ya,yb,slot in [(well,nut,82.64,82.41,2)]:
            for i in range(len(a)):
                j=(i+1)%len(a);face(xz([a[i],a[j]],ya)+xz([b[j],b[i]],yb),(0,1,0),slot)
        hexagon=circle(s*81,-3.43,.34,6)
        for tri in io.stern.tessellate(np.asarray(nut),[np.asarray(hexagon)],None):
            face(xz(tri,82.41),(0,1,0),0)
        wall(xz(hexagon,82.41),xz(hexagon,82.10),1)
        face(xz(hexagon,82.10),(0,1,0),1)

    # The metal retainers stop outside the passage of the leading edge and both telescopic guides.
    clamps=[[(81.99,-1.27),(82.025,-1.20),(82.065,-.98),(82.065,-.55),(82.008,-.45)],
            [(82.05,-7.02),(82.40,-6.90),(82.40,-6.42),(82.16,-6.20),(81.94,-6.14)]]
    for path in clamps:
        for a,b in zip(path,path[1:]):
            p=[(x,*v) for x,v in [(-72.88,a),(72.88,a),(72.88,b),(-72.88,b)]]
            face(p,(0,abs(b[1]-a[1]),a[0]-b[0]),2)
        for x in (-72.88,72.88):face([(x,*v) for v in path],(np.sign(x),0,0),0)
    io.HERE,io.ASSET,io.ORIGINS[key]=out,"/Game/Wayfarer",pivot
    row=io.register(key,mesh,parent["slotAssets"],list(raw["UV"]),parent["sha256"],dict(sourcePivotCm=pivot.tolist()))
    _,saved=base.side.read(out/row['fbx'])
    t=tree(saved)
    scans=0
    for x in np.arange(-91.5,92,1.0):
        for z in np.arange(-7.95,.5,.5):
            inside=abs(x)<73. and -6.1<z<-1.3
            y=hit(t,x,z)
            assert y is not None and (abs(y-6.)<.01 if inside else 81.99<=y<=82.66),(x,z,y,inside)
            scans+=1
    assert row["slots"]==parent["slots"]
    receipt=dict(baseTriangles=len(faces),planarFrontTrianglesReplaced=count,retainedTriangles=kept,
        oldFaceRayYcm=[hit(original,x,z) for x,z in [(-83,-4),(83,-4),(0,-.8),(0,-7)]],
        newFaceRayYcm=[hit(t,x,z) for x,z in [(-83,-4),(83,-4),(0,-.8),(0,-7)]],
        clearMouthCm=[146,4.8],clampsYZ=clamps,scanCount=scans,meshTriangles=row["triangles"])
    (out/"manifest.json").write_text(json.dumps({"parts":{key:row}},indent=2))
    (out.parent/"geometry.json").write_text(json.dumps(receipt,indent=2))
if __name__=="__main__":make()

