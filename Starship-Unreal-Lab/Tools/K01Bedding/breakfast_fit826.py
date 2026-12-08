"""Read the stored 825 and 826 meshes and measure albumen, yolk and rice contact in mm."""
import hashlib
import json
from math import cos, sin, tau, hypot
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parents[2]/"Automation/Evidence"
CX,CY=184.2,-227.9
EX,EY,EW,EH=2.05,-3.45,5.53,3.93
YX,YY=EX+.45,EY+.18


class Surface:
    def __init__(self,name):
        obj=bpy.data.objects[name]
        mesh=obj.data
        assert np.allclose(np.array(obj.matrix_world),np.eye(4))
        mesh.calc_loop_triangles()
        v=np.empty(3*len(mesh.vertices),dtype=np.float32)
        f=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
        mesh.vertices.foreach_get("co",v)
        mesh.loop_triangles.foreach_get("vertices",f)
        self.v,self.f=v.reshape((-1,3)),f.reshape((-1,3))
        self.digest=hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()
        self.bvh=BVHTree.FromPolygons(self.v.tolist(),self.f.tolist(),all_triangles=True)

    def ray(self,x,y,above=True):
        z,d=(105.,-1.) if above else (82.,1.)
        pos=self.bvh.ray_cast((CX-x,CY-y,z),(0.,0.,d))[0]
        return None if pos is None else pos.z

    def underside(self):
        minimum={}
        for x,y,z in self.v:
            key=(float(x),float(y))
            minimum[key]=min(minimum.get(key,z),z)
        bottom=np.array([z==minimum[float(x),float(y)] for x,y,z in self.v])
        faces=self.f[bottom[self.f].all(axis=1)]
        # Hash the triangle coordinates directly, in a consistent order, so a
        # reindexing of the mesh does not masquerade as a change in support.
        keys=sorted(b"".join(sorted(self.v[t].tobytes() for t in face)) for face in faces)
        return dict(triangles=len(faces),sha256=hashlib.sha256(b"".join(keys)).hexdigest()), BVHTree.FromPolygons(self.v.tolist(),faces.tolist(),all_triangles=True)


def mmstats(a):
    v=np.asarray(a)*10
    return dict(zip(("min","p05","median","p95","max"),np.percentile(v,[0,5,50,95,100]).round(4).tolist()))


def sample(version):
    path=ROOT/("K01Breakfast"+str(version))/"model"
    meta=json.loads((path/"geometry.json").read_bytes())
    blend=path/meta["editableScene"]
    assert hashlib.sha256(blend.read_bytes()).hexdigest()==meta["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    white,yolk=Surface("Breakfast-Egg-white"),Surface("Breakfast-Egg-yolk")
    rice={name:Surface("Breakfast-Rice-"+name) for name in ("bed","grains")}
    basis,underside=white.underside()
    intersections={n:len(underside.overlap(r.bvh)) for n,r in rice.items()}
    white_probes={}
    for i in range(-46,47):
        for j in range(-32,33):
            x,y=EX+i*.13,EY+j*.13
            u,v=(x-EX)/EW,(y-EY)/EH
            hi=white.ray(x,y)
            lo=white.ray(x,y,False)
            if hi is None or lo is None:continue
            under=[s.ray(x,y) for s in rice.values()]
            under=[z for z in under if z is not None]
            gap=lo-max(under) if under else None
            white_probes[i,j]=dict(top=hi,base=lo,gap=gap,thickness=hi-lo,
                                   center=hypot(u,v)<=.38,front=-.85<=v<=-.42 and abs(u)<=.45)
    contact=[]
    for k in range(96):
        a=(k+.23)*tau/96
        dx,dy=cos(a),sin(a)
        lo,hi=0.,2.3
        for _ in range(15):
            r=(lo+hi)/2
            if yolk.ray(YX+r*dx,YY+r*dy) is None:hi=r
            else:lo=r
        # Sample just inboard of the true silhouette on each radial spoke.
        for t in (.95,.985):
            x,y=YX+lo*t*dx,YY+lo*t*dy
            top,bottom=yolk.ray(x,y),yolk.ray(x,y,False)
            w=white.ray(x,y)
            assert None not in (bottom,top,w)
            contact.append([bottom-w,top-w,bottom,top,w])
    crown=yolk.ray(YX,YY)-white.ray(YX,YY)
    return dict(blendSha256=meta["blendSha256"],riceGeometry={k:r.digest for k,r in rice.items()},
                underside=basis,riceUndersideTrianglePairs=intersections,white=white_probes,
                yolk=np.asarray(contact),yolkCrownAboveWhiteMm=round(10*crown,4))


def main():
    old,new=sample(825),sample(826)
    first,last=old.pop("white"),new.pop("white")
    shared=sorted(first.keys()&last.keys())
    wet=[k for k in shared if first[k]["gap"] is not None and last[k]["gap"] is not None]
    result=dict(baseline=old,candidate=new,
                sameRiceTriangles=old["riceGeometry"]==new["riceGeometry"],
                sameAlbumenUndersideTriangles=old["underside"]==new["underside"],
                whiteSamples=dict(common=len(shared),only825=len(first)-len(shared),only826=len(last)-len(shared)),
                whiteBaseVerticalChangeMm=mmstats([last[k]["base"]-first[k]["base"] for k in shared]),
                riceGapChangeMm=mmstats([last[k]["gap"]-first[k]["gap"] for k in wet]),
                riceGapSamples=len(wet))
    for label,samples in (("baseline",first),("candidate",last)):
        result[label]["undersideAboveRiceMm"]=mmstats([samples[k]["gap"] for k in wet])
        for region in ("center","front"):
            result[label][region+"ThicknessMm"]=mmstats([samples[k]["thickness"] for k in shared if samples[k][region]])
    for region in ("center","front"):
        keys=[k for k in shared if first[k][region]]
        result[region+"ThicknessGainMm"]=mmstats([last[k]["thickness"]-first[k]["thickness"] for k in keys])
    a,b=old.pop("yolk"),new.pop("yolk")
    for label,r in (("baseline",a),("candidate",b)):
        result[label]["contactRing"]=dict(samples=len(r),probeRadiiAsFractionOfSilhouette=[.95,.985],
                gapAboveWhiteMm=mmstats(r[:,0]),exposedYolkAboveWhiteMm=mmstats(r[:,1]),
                gapOverQuarterMm=int(np.count_nonzero(r[:,0]>.025)),
                entirelyBelowWhite=int(np.count_nonzero(r[:,1]<=0.)))
    result["contactGapChangeMm"]=mmstats(b[:,0]-a[:,0])
    result["visibleContactHeightChangeMm"]=mmstats(b[:,1]-a[:,1])
    dest=ROOT/"K01Breakfast826/model/egg-assembly-fit.json"
    dest.write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result,indent=2),flush=True)


if __name__=="__main__":
    main()
