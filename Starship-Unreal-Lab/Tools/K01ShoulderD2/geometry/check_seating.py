"""Compare the manufactured skin to the actual triangle surfaces at the seated heel."""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import build
from build_r1 import PlanarEndframe


def main():
    out=Path(__file__).resolve().parent/"r1"
    manifest=json.loads((out/"geometry.json").read_bytes())
    mesh=np.load(out/"new-only.npz")
    results={}
    for name,conf in manifest["parts"].items():
        sign=-1 if name.endswith("78") else 1
        p=build.source.batch_models(Path(conf["source"]),{name})[name]
        origin=np.array(conf["componentPivotCm"])
        vertices=p["V"]*[100,-100,100]+origin
        triangles=p["corners"][build.source.triangles(p)]
        tree=BVHTree.FromPolygons(vertices.tolist(),triangles.tolist(),all_triangles=True)
        design=PlanarEndframe(p,origin,sign)
        samples={}
        for key,station_samples,angle_samples in (
            ("paint_face",np.linspace(.16,.999,46),np.linspace(-32,74,110)),
            ("heel",np.array([1.]),np.linspace(-32,74,200)),
            ("latch",np.array([build.LATCH_F]),np.array([build.LATCH_A])),
        ):
            distances=[]
            for f in station_samples:
                proposed=design.skin(np.full_like(angle_samples,f),angle_samples)
                centre=np.array([proposed[0,0],sign*470.,78.])
                for a,new in zip(angle_samples,proposed):
                    radial=build.norm(new-centre)
                    hit=tree.ray_cast(Vector(centre+radial*460),Vector(-radial),400.)[0]
                    if hit is not None:
                        distances.append((float((new-np.array(hit))@radial),float(f),float(a)))
            if distances:
                samples[key]={"count":len(distances),"minimumCm_fraction_angle":min(distances),
                              "maximumCm_fraction_angle":max(distances),"underOriginal":sum(d[0]<-.06 for d in distances)}
        # Also sample the exported triangles, so small chords at the beveled
        # breaks cannot disappear in the theoretical, unsplit surface test.
        painted=(mesh["owners"]==int(name[-4:])) & (mesh["groups"]=="paint")
        new_tris=mesh["triangles"][painted]; tri_uv=mesh["uv0"][painted]
        clearance=[]; areas=[]; exposed_depths=[]
        for tri,tex in zip(new_tris,tri_uv):
            # Only compare where the original frame exists on the same ray.
            ar=np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))*.50
            ds=[]
            for w in [[1/3]*3,[.75,.125,.125],[.125,.75,.125],[.125,.125,.75]]:
                q=np.dot(w,tri); t=np.dot(w,tex)
                center=np.array([q[0],sign*470.,78])
                v=build.norm(q-center)
                old=tree.ray_cast(Vector(center+460*v),Vector(-v),400.)[0]
                if old is not None:
                    d=float((q-np.array(old))@v);ds.append(d);clearance.append((d,t.tolist()))
            if ds:
                areas.append(ar)
                exposed_depths.append(min(ds))
        e=np.array(exposed_depths); s=np.array(areas)
        samples["exportedPaint"]=dict(sampleCount=len(clearance),samplesBelowOld=sum(d<0 for d,_ in clearance),
                                      minRadialCmAndUV=min(clearance),areaOfTestedTrianglesCm2=float(s.sum()),
                                      areaPercentWithSampleBelow=float(s[e<0].sum()/s.sum()*100))
        samples["outerSplit"]=[]
        a=build.SPLITS[1]
        for t in [.40,.65,.80,.90,.97,1.0]:
            p0=design.skin(t,a-.11);p1=design.skin(t,a+.11)
            center=np.array([p0[0],sign*470.,78])
            pc=(p0+p1)*.5; v=build.norm(pc-center)
            old=tree.ray_cast(Vector(center+460*v),Vector(-v),400.)[0]
            delta=None if old is None else float((pc-np.array(old))@v)
            samples["outerSplit"].append(dict(axialFraction=t,uvU=.16+.8*t,gapCm=float(np.linalg.norm(p0-p1)),floorDepthRadialCm=delta))
        results[name]=samples
    (out/"seating.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
    print(results)


if __name__=="__main__":main()
