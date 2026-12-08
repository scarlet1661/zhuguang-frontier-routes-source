"""Press the boarding surround into MAIN843's actual side sheet, in ship cm."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Boarding843.model import build as prior
from skin import Skin

io, frame = prior.io, prior.frame
base = frame.base
lab = TOOLS.parent
old = TOOLS / "K01Boarding843/model"
return_ids = ["part_01126", "part_01127", "part_01128"]


def skin_for(paths):
    tris = []
    for f in paths:
        for key, raw in io.source.batch_models(f).items():
            v = raw["V"] * [100, -100, 100] + io.ORIGINS[key]
            tris.append(v[raw["corners"][io.source.triangles(raw)]])
    return Skin(np.concatenate(tris), 1)


def face_height(body, x, z):
    y = body.outer(x, z, 1)
    # Continue the adjoining sheet's plane across the cutout and the sill.
    if y is None or y < 340:
        y = body.outer(130, max(z, 12), 1)
    assert y is not None and 335 < y < 375, (x, z, y)
    return y


def surround(body):
    piece = base.Forward.__new__(base.Forward)
    piece.mesh = io.Surface()
    inner = [(112,-11),(112,0),(112,18),(112,110),(112,215),(112,243),
             (112,249),(109,254),(105,257),(96,257),(0,257)]
    outer = [(145,-11),(145,0),(148,18),(148,110),(148,215),(148,245),
             (148,257),(143,270),(133,281),(115,287),(0,287)]
    # Inward metal return, seal bead, shallow painted fold, buried lap.
    # The inner side ends exactly at the outer rim of the three jamb liners.
    levels = [(0,-2),(0,.7),(.048,1.35),(.10,1.35),(.12,.40),
              (.18,.40),(.205,1.55),(.29,2.85),(.46,3.35),(.77,1.9),(1,-1.0)]
    slots = [frame.PRESS,frame.PRESS,frame.PRESS,frame.SEAL,frame.SEAL,
             frame.SEAL,base.PAINT,base.PAINT,base.PAINT,base.PAINT]
    stations = [(s*x,z,s*xo,zo) for s,indices in ((-1,range(len(inner))), (1,range(len(inner)-2,-1,-1)))
                for i in indices for (x,z),(xo,zo) in [(inner[i],outer[i])]]
    rings = []
    for x,z,xo,zo in stations:
        row=[]
        for t,rise in levels:
            xx,zz=x+t*(xo-x),z+t*(zo-z)
            row.append([xx, face_height(body,xx,zz)+rise, zz])
        rings.append(np.array(row))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        dx,dz = np.subtract(stations[i+1][:2],stations[i][:2])
        for j,slot in enumerate(slots):
            piece.facet([a[j],a[j+1],b[j+1],b[j]],slot,[dz,0,-dx] if j==0 else [0,1,0])
    for tip in (rings[0],rings[-1]):
        piece.facet(tip,base.GRAPHITE,[0,0,-1])
    for s in (-1,1):
        profile=[(100.65,-1.2),(101.7,0),(113.3,0),(118,-2.6),(117,-9),(100.65,-9)]
        piece.sweep([[(s*x,y,z) for x,z in profile] for y in (348.5,363.)],
                    [base.FOOT,base.SKIRT,base.PAINT,base.GRAPHITE,base.DARK,base.DARK],(0,2),base.SKIRT)
    return piece.mesh


def liners(body):
    src=lab/"SourceData/FBX/batch_005.fbx"
    sha=hashlib.sha256(src.read_bytes()).hexdigest()
    parts={}
    for key,raw in io.source.batch_models(src,set(return_ids)).items():
        mesh=io.read_surface(raw,100,io.ORIGINS[key])
        for f in mesh.faces:
            outside=f[:,1]>350
            for point in f[outside].copy():
                index=np.where((f[:,:3]==point[:3]).all(axis=1))[0][0]
                x,y,z=point[:3]
                z=257 if z>200 else -11
                f[index,1:3]=[face_height(body,x,z)-2,z]
            n=io.norm(np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3]))
            f[:,3:6]=n if np.dot(n,f[0,3:6])>=0 else -n
        name="batch_005_"+key
        io.ORIGINS[name]=io.ORIGINS[key]
        parts[name]=io.register(name,mesh,{"mat_0123":"/Game/Wayfarer/Materials/Instances/MI_mat_0123"},
                                list(raw["UV"]),sha,{})
    return parts


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    body=skin_for([old/"part_02484.fbx", TOOLS/"K01Service838/model/part_02488.fbx"])
    shell,spec,uv,meta=prior.load_mesh(old,prior.FORWARD,np.zeros(3))
    start=meta["doorStart"]
    stop=start+meta["doorFrameAdded"]
    revised=surround(body)
    old_trim=Skin(np.asarray(shell.faces[start:stop])[:,:,:3],1)
    new_trim=Skin(np.asarray(revised.faces)[:,:,:3],1)
    heights=[]
    for x in (-133,133):
        y=face_height(body,x,110)
        heights.append(dict(station=[x,110],skin=y,before=old_trim.outer(x,110,1)-y,
                            after=new_trim.outer(x,110,1)-y))
    assert all(45<p["before"]<65 and 0<p["after"]<3.5 for p in heights),heights
    shell.faces[start:stop]=revised.faces
    shell.slots[start:stop]=revised.slots
    io.ORIGINS[prior.FORWARD]=np.zeros(3)
    io.ASSET="/Game/K01Windshield831"
    new=io.register(prior.FORWARD,shell,spec["slotAssets"],uv,spec["sha256"],{})
    io.ASSET="/Game/Wayfarer"
    parts={prior.FORWARD:new,**liners(body)}
    for r in parts.values(): r["sourcePivotCm"]=r["pivotCm"]
    report=dict(doorStart=start,doorFrameAdded=len(revised.faces),doorFrameRemoved=stop-start,
                sideProudCm=heights,parts=parts)
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Boarding844",heights,flush=True)


if __name__=="__main__": main()
