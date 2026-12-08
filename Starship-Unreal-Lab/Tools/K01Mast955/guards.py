"""Finish the three folding guards visible behind the reviewed mast on the same platform."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import bpy

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import importlib.util
spec=importlib.util.spec_from_file_location("mast955",here/"model.py")
mast=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mast)
io=mast.io
out=mast.OUT.parent/"guards"
out.mkdir(exist_ok=True)
io.HERE,io.ASSET=out,"/Game/Wayfarer"
index={p["id"]:p for p in json.loads((mast.LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
ids=[505,508,511,515,518,521,525,528,531]
src=mast.LAB/"SourceData/FBX/batch_002.fbx"
raw=io.source.batch_models(src,{f"part_{i:05d}" for i in [494,*ids]})
basehash=hashlib.sha256(src.read_bytes()).hexdigest()
rows={}

def guard_tube(form,r,stations):
    a=np.arange(16)*np.pi/8
    ring=r*np.column_stack((np.cos(a),np.sin(a)))
    form.loft([s for s,_,_ in stations],[ring*f for _,f,_ in stations],
              [i for _,_,i in stations[:-1]],round_surface=True)

for n in ids:
    key=f"part_{n:05d}"
    p=index[key]
    at=io.ORIGINS[key].copy()
    lo,hi=np.array(p["boundsMin"]),np.array(p["boundsMax"])
    mesh=io.Surface()
    if n in (505,515,525):
        axis=mast.X if n==525 else mast.Y
        f=mast.frame(mesh,at,axis,mast.Z)
        L=(hi-lo).dot(axis)/2
        end=L if n==525 else 708.05-at[1]
        stations=[(-L,.76,1),(-L+.42,.91,1),(-L+1.2,.91,1),(-L+1.45,.85,0),
                  (-L+1.64,.88,0),(end-1.64,.88,0),(end-1.45,.85,1),
                  (end-1.2,.91,1),(end-.42,.91,1),(end,.76,1)]
        guard_tube(f,2.72,stations)
    else:
        if n in (511,521):at[1]-=8.60
        f=mast.frame(mesh,at,mast.Z,mast.X)
        L=(hi[2]-lo[2])/2
        r=(hi[0]-lo[0])/2
        # Collar on the fold axis; post meets the underside of the round handrail.
        stations=[(-L,.96,1),(-L+.55,1,1),(-L+4.0,1,1),(-L+5.25,.81,0),
                  (-L+6.4,.75,0),(L-5.6,.75,0),(L-4.1,.84,0),(L-2.3,.89,0),(L-.5,.71,0)]
        guard_tube(f,r,stations)
    name="batch_002_"+key
    io.ORIGINS[name]=io.ORIGINS[key]
    slots=["mat_0032","mat_0034"]
    rows[name]=io.register(name,mesh,{s:mast.stair.hinge.material(int(s[-4:])) for s in slots},
                           list(raw[key]["UV"]),basehash,dict(sourcePivotCm=io.ORIGINS[key].tolist()))

# Fixed bearing seats stay on the deck while each moving rail turns around its own pin.
# Keep the original deck faces and UVs. Each fork has two small independent feet,
# leaving the underside clear when the side rail is folded flat.
key="part_00494"
at=io.ORIGINS[key]
deck=io.read_surface(raw[key],100,at)
for n in (508,511,518,521,528,531):
    side=n<525
    pos=io.ORIGINS[f"part_{n:05d}"].copy()
    if n in (511,521):pos[1]-=8.60
    pos[2]=-159.50 if side else -151.50
    ax=mast.Y if side else mast.X
    u=-mast.X if side else mast.Y
    h=3. if side else 11.
    gap=2.99 if side else 2.25
    f=mast.frame(io.Surface(),pos,ax,u)
    section=np.array([[-3.2,-h+.40],[-2.9,-h+.02],[2.9,-h+.02],[3.2,-h+.40],
                      [2.4,-h+1.3],[1.85,.45],[1.46,1.40],[.70,1.88],
                      [-.70,1.88],[-1.46,1.40],[-1.85,.45],[-2.4,-h+1.3]])
    for sign in (-1,1):
        center=sign*(gap+.42)
        f.loft([center-.42,center+.42],[section,section],[1])
        foot=mast.frame(f.mesh,pos+ax*center,mast.Z,ax)
        foot.loft([-h-.04,-h+.50], [mast.stair.section(.68,3.50,.27),mast.stair.section(.62,3.32,.27)], [1])
    a=np.arange(16)*np.pi/8
    ring=np.column_stack([np.cos(a),np.sin(a)])*1.13
    t=gap+.98
    f.loft([-t,-t+.16,t-.16,t],[ring*.82,ring,ring,ring*.82],[2]*3,round_surface=True)
    deck.faces.extend(f.mesh.faces)
    deck.slots.extend(f.mesh.slots)
name="batch_002_"+key
io.ORIGINS[name]=at
slots=["mat_0031","mat_0034","mat_0032"]
rows[name]=io.register(name,deck,{s:mast.stair.hinge.material(int(s[-4:])) for s in slots},
                       list(raw[key]["UV"]),basehash,dict(sourcePivotCm=at.tolist(),stockDeckTriangles=12))
(out/"manifest.json").write_text(json.dumps({"parts":rows},indent=2),encoding="utf8")
print("Folding-guard meshes",len(rows),sum(r["triangles"] for r in rows.values()))
