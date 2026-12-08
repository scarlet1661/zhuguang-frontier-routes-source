"""Replace the unsupported left seal rail by a short formed saddle at the hull return."""
from pathlib import Path
import sys, hashlib, json
import bpy
import numpy as np

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
from seat import g, shoulder, wall
from K01Mast955 import model as mast

key="batch_003_part_00719"
out=g.out.parent/here.name/"model"
io=mast.io

def make():
    row=g.read(g.out/"model/manifest.json")["parts"][key]
    base=g.out/"model"/row["fbx"]
    assert hashlib.sha256(base.read_bytes()).hexdigest()==row["sha256"]
    raw=g.k1_fbx.batch_models(base,{key})[key]
    old=io.read_surface(raw,100,np.zeros(3))
    new=io.Surface()
    discarded=0
    for face,slot in zip(old.faces,old.slots):
        # This rail is a separate island; the transverse compression seat and
        # opposite edge never cross the cut. Nothing gets left open at a slice.
        if face[:,0].max()<-143 and face[:,1].min()>290:
            discarded+=1
        else:
            assert face[:,0].max()>-143 or face[:,1].max()<290
            new.add(face,slot)
    assert 30<discarded<len(old.faces)
    skin=shoulder()
    rings=[];anchors=[]
    for y,bevel in [(354.,.60),(354.65,0.),(356.,0.),(357.,0.),
                    (358.,0.),(359.,0.),(359.65,.60)]:
        cap=-29.1-bevel
        heel=-34.8+bevel
        root1=wall(skin,y,cap);root2=wall(skin,y,heel)
        assert np.isfinite([root1,root2]).all()
        # The top heel enters the actual shoulder skin; the lower face returns
        # to the closed door edge, clear of the entire swept leaf in ship X.
        foot=-55.75+.35*(y-357.)+bevel
        profile=[(root1-.45,cap),(-152.9-bevel,cap-.45),
                 (-150.75-bevel,cap-2.4),(-149.55-bevel,foot+2.35),
                 (-150.25-bevel,foot+.55),(-152.20-bevel,foot),
                 (-154.65-bevel,foot+1.6),(-155.8-bevel,foot+5.2),
                 (min(root2+.8,-156.6),heel-1.4),(root2-.45,heel)]
        rings.append(np.array([(x,y,z) for x,z in profile]))
        anchors.extend([(y,cap,root1),(y,heel,root2)])
    # Cross sections are clockwise in X/Z (positive Y normal). Fan end caps
    # via Blender's polygon tessellator rather than triangulating a concave fan.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    def oriented(poly,normal):
        pts=np.asarray(poly)
        n=np.cross(pts[1]-pts[0],pts[2]-pts[0])
        if n@normal<0:pts=pts[::-1]
        n=np.cross(pts[1]-pts[0],pts[2]-pts[0]);n/=np.linalg.norm(n)
        uv=pts[:,np.argsort(abs(n))[:2]]/60.
        new.add(np.column_stack((pts,np.tile(n,(len(pts),1)),uv,uv)),0)
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            quad=[a[i],a[j],b[j],b[i]]
            side=np.cross(a[j]-a[i],b[i]-a[i])
            for inds in ((0,1,2),(0,2,3)):
                oriented([quad[t] for t in inds],side)
    for ring,normal in ((rings[0],-mast.Y),(rings[-1],mast.Y)):
        for tri in tessellate_polygon([[Vector(v) for v in ring]]):
            oriented(ring[list(tri)],normal)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    io.ORIGINS[key]=np.array(row["pivot"])
    item=io.register(key,new,row["slotAssets"],list(raw["UV"]),row["sha256"],
                     dict(removedRailTriangles=discarded,addedSaddleTriangles=len(new.faces)-len(old.faces)+discarded))
    (out/"manifest.json").write_text(json.dumps(dict(parts={key:item}),indent=2))
    # X is invariant through both hinge strokes. Compare against every vertex of
    # both installed leaves (FBX cm), so clearance is bounded continuously.
    min_leaf=1e6
    prior=g.read(g.out/"model/manifest.json")["parts"]
    for k,r in g.rows.items():
        n="batch_003_"+k
        mesh=(g.k1_fbx.batch_models(g.out/"model"/prior[n]["fbx"],{n})[n]
              if n in prior else g.raw[k])
        min_leaf=min(min_leaf,min(mesh["V"][:,0])*100+r["origin"][0])
    gap=min_leaf-max(r[:,0].max() for r in rings)
    assert gap>.5
    (out/"fit.json").write_text(json.dumps(dict(saddleMaxX=max(r[:,0].max() for r in rings),
            leafMinX=min_leaf,sweepGapLowerBoundCm=gap,wallAnchorsYZandX=anchors,
            rootOverlapXcm=.45,oldRailMaxY=440.3528,newSaddleMaxY=359.65),indent=2))

if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make()
