"""Flat loading bed with a real pocket for the sliding dock bridge. Units are cm."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from K01LiftDeck956 import model as d
from K01LiftDeck959 import sidewall as side

io, pivot, key = d.io, d.origin, d.key
out = lab/"Automation/Evidence/K01LiftDeck960/model"


def make():
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE, io.ASSET, io.ORIGINS[key] = out, "/Game/Wayfarer", pivot
    mesh = d.mesh = io.Surface()
    parent = json.loads((side.out/"manifest.json").read_bytes())["parts"][key]
    source = side.out/parent["fbx"]
    assert side.sha256(source.read_bytes()).hexdigest() == parent["sha256"]
    raw, _ = side.read(source)
    original = io.source.batch_models(d.previous/d.old["fbx"], {key})[key]
    mounts = io.read_surface(original, 100, pivot)
    for f, slot in zip(mounts.faces, mounts.slots):
        if slot != d.steel:
            mesh.faces.append(f)
            mesh.slots.append(slot)
    bottom = d.outline(0,0,93.5,80.5,2.65)
    broad = d.outline(0,0,95,82,2.65)
    top = d.outline(0,0,94.1,81.05,2.65)
    d.ring(bottom,broad,-10,-9.32,d.steel)
    d.ring(broad,top,-.51,0,d.rim)
    d.face(bottom,[],-10,-d.up,d.steel)
    for a,b in zip(broad,np.roll(broad,-1,axis=0)):
        if abs(a[0])==95 and a[0]==b[0]:
            yz=np.array([[pivot[1]+y,d.top+z] for y in (a[1],26.,74.,b[1]) for z in (-9.32,-.51)])
            side.press(mesh,yz.reshape(-1,2),int(np.sign(a[0])))
        elif a[1]==82 and b[1]==82:
            outside=np.array([[x,z] for x,z in [(a[0],-9.32),(b[0],-9.32),(b[0],-.51),(a[0],-.51)]])
            mouth=np.array([[-73.,-7.1],[73.,-7.1],[73.,-2.3],[-73.,-2.3]])
            plane=lambda p,y: np.array([p[0],pivot[1]+y,d.top+p[1]])
            io.stern.cap(mesh,outside,[mouth],plane,82,np.array([0.,1.,0.]),d.steel)
            io.stern.cap(mesh,mouth,[],plane,6,np.array([0.,1.,0.]),d.grip)
            for p,q in zip(mouth,np.roll(mouth,-1,axis=0)):
                normal=np.array([-(p[0]+q[0]),0.,-9.4-(p[1]+q[1])])
                io.stern.facet(mesh,[plane(p,6),plane(q,6),plane(q,82),plane(p,82)],normal,d.steel)
        else:
            n=np.array([b[1]-a[1],a[0]-b[0],0.])
            io.stern.facet(mesh,[d.project(a,-9.32),d.project(b,-9.32),d.project(b,-.51),d.project(a,-.51)],n,d.steel)
    # Two fields of grippy metal on each side of the skid lands. Flush crowns leave the axle
    # and skid landing strips continuous. The dock end needs no fixed incline or threshold.
    fields=[]
    for x in (-70.,-25.,25.,70.):
        field=d.outline(x,0,8.5,55,2)
        marks=[]
        for y in range(-48,49,8):
            mark=d.oval(x,y,5.7,.95,np.sign(x)*.22)
            marks.append(mark)
            d.face(mark,[],0,d.up,d.steel)
        d.face(field,marks,-.12,d.up,d.grip)
        d.ring(field,field,0,-.12,d.steel,True)
        for mark in marks:d.ring(mark,mark,-.12,0,d.steel)
        fields.append(field)
    d.face(top,fields,0,d.up,d.steel)
    row=io.register(key,mesh,parent["slotAssets"],list(raw["UV"]),parent["sha256"],dict(sourcePivotCm=pivot.tolist()))
    _,saved=side.read(out/row["fbx"])
    xyz=np.array(saved.faces)[:,:,:3]-pivot
    tree=BVHTree.FromPolygons(xyz.reshape(-1,3).tolist(),np.arange(xyz.shape[0]*3).reshape(-1,3).tolist(),all_triangles=True)
    def height(x,y):
        hit=tree.ray_cast((x,y,12),(0,0,-1))[0]
        assert hit is not None
        return round(hit.z,3)
    wheel=[height(x,y) for x in (-45,45) for y in (-66,66)]
    skids=[[height(x,y) for y in (-58,0,58)] for x in (-49,0,49)]
    assert wheel==[1.]*4 and skids==[[1.]*3]*3,(wheel,skids)
    for x in (-70,0,70):
        q=tree.ray_cast((x,85,-4),(0,-1,0))[0]
        assert q is not None and abs(q.y-6)<.01,q
    for sign in (-1,1):
        for y,depth in ((0,2.14),(76,0)):
            q=tree.ray_cast((sign*102,y,-3.9),(-sign,0,0))[0]
            assert abs(95-sign*q.x-depth)<.025
    (out/"manifest.json").write_text(json.dumps({"parts":{key:row}},indent=2))
    (out.parent/"contact.json").write_text(json.dumps(dict(wheelDeckLocalCm=wheel,skidDeckLocalCm=skids,
        deckTopCm=1.,deckBodyThicknessCm=10.,sidePressingDepthCm=2.14,cassetteBackYcm=6.),indent=2))
if __name__=="__main__":
    make()

