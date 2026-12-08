"""One rigid load deck, with a ground-side transfer tongue within its original footprint."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01LiftDeck956 import model as d
from K01LiftDeck957 import model as last
io=d.io
out=lab/"Automation/Evidence/K01LiftDeck958/model"
previous=last.out
origin=d.origin
top=d.top
# Coordinates on the rigid deck. Real mast and rail mounts sit on the narrow lands at |X| >= 83.
lanes=[-83.,-72.,72.,83.]
stations=[26.,74.]
def surface(x,y):
    cross=np.clip((83.-abs(x))/11.,0.,1.)
    along=np.clip((y-26.)/48.,0.,1.)
    return -9.8*along*cross

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    k=d.key
    raw=io.source.batch_models(d.previous/d.old["fbx"],{k})[k]
    original=io.read_surface(raw,100,origin)
    mesh=d.mesh=io.Surface()
    for tri,slot in zip(original.faces,original.slots):
        if slot!=d.steel:mesh.faces.append(tri);mesh.slots.append(slot)
    # Reuse the recessed tread pressing on the flat bed. The ground tongue is an unbroken metal face.
    a=d.panel(-73.,-18.)
    b=d.panel(-12.,23.)
    border=d.outline(0,0,94.1,81.05,2.65)
    bottom=d.outline(0,0,93.5,80.5,2.65)
    # Insert identical vertices at profile breaks on every perimeter loop.
    def subdiv(path):
        points=[]
        for p,q in zip(path,np.roll(path,-1,axis=0)):
            ts=[0.]
            for ax,breaks in enumerate((lanes,stations)):
                if abs(q[ax]-p[ax])>1e-7:
                    ts.extend((v-p[ax])/(q[ax]-p[ax]) for v in breaks if min(p[ax],q[ax])<v<max(p[ax],q[ax]))
            points.extend(p+(q-p)*t for t in sorted(set(ts)))
        return np.array(points)
    def rows(path,level):
        return np.array([d.project(p,level(*p)) for p in subdiv(path)])
    body_edge=d.outline(0,0,95.,82.,2.65)
    # Shared section narrows towards the thin outer lip. The main three faces form one 10 cm box.
    profile=[rows(bottom,lambda x,y:-10.), rows(body_edge,lambda x,y:-10.+min(.68,(10+surface(x,y))*.25)),
             rows(body_edge,lambda x,y:surface(x,y)-min(.51,(10+surface(x,y))*.25)),rows(border,surface)]
    for p,q,slot in zip(profile,profile[1:],[0,0,2]):
        for j in range(len(p)):
            i=(j+1)%len(p)
            for tri in (np.array([p[j],p[i],q[i]]),np.array([p[j],q[i],q[j]])):
                io.stern.facet(mesh,tri,np.cross(tri[1]-tri[0],tri[2]-tri[0]),slot)
    # Constrain the top tessellation to the tongue and the two fixed outside lands.
    loop=subdiv(border); loops=[loop,a,b]
    pts=[];polys=[];ed=[]
    for poly in loops:
        begin=len(pts);pts.extend(poly.tolist());polys.append(list(range(begin,len(pts))))
    def index(p):
        v=list(map(float,p))
        if v not in pts:pts.append(v)
        return pts.index(v)
    for y in stations:
        line=sorted([p for p in loop if abs(p[1]-y)<.00001],key=lambda p:p[0])
        ids=[index(line[0]),*[index((x,y)) for x in lanes],index(line[-1])]
        ed.extend(zip(ids,ids[1:]))
    for x in lanes:
        ys=[*stations,81.05]
        ed.extend((index((x,y0)),index((x,y1))) for y0,y1 in zip(ys,ys[1:]))
    verts,_,faces,_,_,owners=delaunay_2d_cdt([Vector(p) for p in pts],ed,polys,0,1.e-6)
    for f,g in zip(faces,owners):
        if g!=[0]:continue
        xyz=np.array([d.project(verts[i],surface(*verts[i])) for i in f])
        sign=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])
        io.stern.facet(mesh,xyz,sign if sign[2]>0 else -sign,d.steel)
    d.face(subdiv(bottom),[],-10.,-d.up,d.steel)
    batch=lab/"SourceData/FBX/batch_002.fbx"
    rows_out={}
    previous_rows=json.loads((previous/"manifest.json").read_bytes())["parts"]
    def register(name,part,raw,pivot):
        parent=previous_rows[name]
        assert hashlib.sha256((previous/parent["fbx"]).read_bytes()).hexdigest()==parent["sha256"]
        io.ORIGINS[name]=pivot
        rows_out[name]=io.register(name,part,parent["slotAssets"],list(raw["UV"]),parent["sha256"],dict(sourcePivotCm=pivot.tolist()))
    register(k,mesh,raw,origin)
    strip_raw=io.source.batch_models(batch,{"part_00497","part_00500"})
    for short,raw in strip_raw.items():
        name="batch_002_"+short
        pivot=io.ORIGINS[short];m=io.Surface()
        # Read the accepted marker minus its previous undulating beam height.
        src=io.source.batch_models(previous/(name+".fbx"),{name})[name]
        data=io.read_surface(src,100,pivot)
        for f,slot in zip(data.faces,data.slots):
            tri=f.copy()
            tri[:,2]-=[last.rise(y-origin[1]) for y in tri[:,1]]
            n=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
            tri[:,3:6]=n/np.linalg.norm(n)
            m.faces.append(tri);m.slots.append(slot)
        register(name,m,raw,pivot)
    (out/"manifest.json").write_text(json.dumps({"parts":rows_out},indent=2),encoding="utf-8")

if __name__=="__main__":make()
