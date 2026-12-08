"""Form two continuous, symmetric external skins on the existing pressure leaves."""
import json
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from K01Nozzle832.model import build as io

out = lab / "Automation/Evidence/K01DoorLeaf974/model"
batch = lab / "SourceData/FBX/batch_005.fbx"
batch_hash = hashlib.sha256(batch.read_bytes()).hexdigest()
meta = {r["id"]: r for r in json.loads((lab/"SourceData/import-manifest.json").read_bytes())["parts"]}


def pressed_leaf(hand):
    rubber, hem, face = (io.Surface() for _ in range(3))
    # U increases from the jamb to the meeting stile on either leaf.
    # The final 3.8 cm of the sheet folds gently towards the seal.
    u = np.array([-44.25,-44.,-43.62,-42.8,-40.,36.6,40.6,43.7,44.35])
    y = np.array([343.10,345.44,346.28,346.82,347.02,347.02,346.99,346.67,346.13])
    z = np.array([1.55,1.95,2.64,3.75,5.4,268.6,270.25,271.36,272.05,272.45])
    depth = np.array([-2.75,-1.18,-.49,-.13,0.,0.,-.13,-.49,-1.18,-2.75])

    def point(i,j):
        # Shallow formed corners turn the horizontal hem into the side flange.
        turn=max(0.,4.-min(z[j]-z[0], z[-1]-z[j]))
        side=np.clip((abs(u[i])-40.)/4.35,0.,1.)
        return [hand*(u[i]-np.sign(u[i])*.18*turn*side),max(343.09,y[i]+depth[j]),z[j]]

    for j in range(len(z)-1):
        for i in range(len(u)-1):
            target = hem if j in (0,1,len(z)-3,len(z)-2) else face
            q = [point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)]
            for a,b,c in ((0,1,2),(0,2,3)):
                target.facet([q[a],q[b],q[c]], [0,1,0])
    for j in range(len(z)-1):
        a,b=point(-1,j),point(-1,j+1)
        face.facet([a,b,[b[0],343.02,b[2]],[a[0],343.02,a[2]]],[hand,0,0])
    # A bonded hollow seal on the meeting edge. The shoe sits on the original door.
    # It only runs past the skin on its centre side and stays inside the 90 cm leaf.
    profile = [(43.45,342.96),(44.87,342.96),(44.96,343.21),(44.96,345.22),
               (44.81,345.64),(44.55,345.79),(44.38,345.78),(44.38,343.05),(43.45,343.05)]
    bands = []
    for h,compression in [(1.2,.14),(1.65,.65),(2.55,1.),(271.45,1.),(272.35,.65),(272.8,.14)]:
        bands.append(np.array([[hand*x,342.96+(yy-342.96)*compression,h] for x,yy in profile]))
    for bottom,top in zip(bands,bands[1:]):
        for i in range(len(profile)):
            k=(i+1)%len(profile)
            vec=bottom[k]-bottom[i]
            rubber.facet([bottom[i],bottom[k],top[k],top[i]],[hand*vec[1],-hand*vec[0],0])
    # End caps triangulated as a concave stepped profile.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    for ring,normal in ((bands[0],[0,0,-1]),(bands[-1],[0,0,1])):
        for tri in tessellate_polygon([[Vector(p) for p in ring]]):
            rubber.facet([ring[i] for i in tri],normal)
    return rubber,hem,face


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    ids = [f"part_{n:05}" for n in (1095,1096,1097,1106,1107,1108)]
    originals=io.source.batch_models(batch,set(ids))
    rows={}
    for start,hand in ((0,1),(3,-1)):
        for short,mesh in zip(ids[start:start+3],pressed_leaf(hand)):
            name="batch_005_"+short
            original=originals[short]
            slot,=original["slots"]
            io.ORIGINS[name]=np.array(meta[short]["origin"])
            rows[name]=io.register(name,mesh,{slot:"/Game/Wayfarer/Materials/Instances/MI_"+slot},
                                   list(original["UV"]),batch_hash,{"sourcePart":short})
    (out/"manifest.json").write_text(json.dumps({"parts":rows},indent=2))

if __name__=="__main__":
    main()
