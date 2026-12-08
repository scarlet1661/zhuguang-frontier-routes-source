"""Rounded overhead wall trim, shallow service hatch and one full-width textile insert."""
from math import atan2, cos, pi, sin
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector, geometry

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sliding_fronts as geo

OUT=geo.STUDY/"berth-header-fabric-continuous"
BASE=geo.STUDY/"berth-header-plain-a"
CREAM="mat_0234"
TRIM="mat_0002"
DARK="mat_0000"
FABRIC="mat_0017"
FRONT=-307.72
OUTER=(80.16,388.13,195.85,225.67,1.15)
DOOR=(83.00,104.30,197.96,223.76,1.66)
APERTURE=(106.00,385.74,198.28,223.52,2.50)
HANDLE=(100.52,102.16,199.94,204.37,.68)


def profile(rect,inset=0.):
    x0,x1,z0,z1,r=rect
    return geo.ring(x0+inset,x1-inset,z0+inset,z1-inset,max(.04,r-inset),n=8)


class Shell:
    def __init__(self,name):
        self.part=geo.Part(name)
        self.index={}

    def vertex(self,v):
        key=tuple(round(float(s),6) for s in v)
        if key not in self.index:
            self.index[key]=len(self.part.v)
            self.part.v.append(key)
        return self.index[key]

    def ring(self,rect,inset,y):
        return [self.vertex((x,y,z)) for x,z in profile(rect,inset)]

    def connect(self,a,b,mat):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.part.face([a[i],a[j],b[j],b[i]],mat)

    def faceplate(self,outer,holes,y,mat):
        # Constrained triangulation preserves the complete openings and adds no webs between them.
        outlines=[profile(*outer),*[profile(*h) for h in holes]]
        xy=[]
        edges=[]
        for outline in outlines:
            base=len(xy)
            xy.extend(Vector(p) for p in outline)
            edges.extend((base+i,base+(i+1)%len(outline)) for i in range(len(outline)))
        verts,_,faces,*_=geometry.delaunay_2d_cdt(xy,edges,[],0,.000006)
        def inside(p,poly):
            # Every rounded opening and the outer frame are convex.
            cross=[(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
                   for a,b in zip(poly,poly[1:]+poly[:1])]
            return min(cross)>=-.00005
        for tri in faces:
            points=[verts[i] for i in tri]
            mid=sum(points,Vector((0.,0.)))/len(points)
            if inside(mid,outlines[0]) and not any(inside(mid,h) for h in outlines[1:]):
                # Keep the exact same boundary as the adjoining return, also on long coplanar edges.
                corners=[]
                for q in points:
                    _,snapped=min((float((q-v).length),i) for i,v in enumerate(xy))
                    x,z=[p for outline in outlines for p in outline][snapped]
                    corners.append(self.vertex((x,y,z)))
                self.part.face(corners,mat)

    def cap(self,rect,inset,y,mat):
        self.part.face(self.ring(rect,inset,y),mat)

    def returns(self,rect,steps,mat):
        rings=[self.ring(rect,inset,y) for inset,y in steps]
        for a,b in zip(rings,rings[1:]):
            self.connect(a,b,mat)


def make_frame():
    s=Shell("part_00004")
    back=-309.43
    s.faceplate((OUTER,.19),[(DOOR,-.075),(APERTURE,-.13)],FRONT,CREAM)
    s.faceplate((OUTER,.06),[(DOOR,.015),(APERTURE,.05)],back,CREAM)
    s.returns(OUTER,[(.19,FRONT),(.035,FRONT-.065),(0,FRONT-.20),(.06,back)],CREAM)
    for rect,steps in [(DOOR,[(-.075,FRONT),(0,FRONT-.09),(.015,back)]),
                       (APERTURE,[(-.13,FRONT),(-.02,FRONT-.06),(.06,FRONT-.17),
                                  (.11,FRONT-.46),(.05,back)])]:
        s.returns(rect,steps,CREAM)
    # The removable left leaf is a separate closed solid in the same structural asset.
    door_y=FRONT-.15
    s.faceplate((DOOR,.42),[(HANDLE,-.055)],door_y,CREAM)
    s.returns(DOOR,[(.42,door_y),(.29,door_y-.04),(.235,door_y-.12),(.235,back-.06)],CREAM)
    s.cap(DOOR,.235,back-.06,CREAM)
    s.returns(HANDLE,[(-.055,door_y),(.02,door_y-.12),(.12,door_y-.37)],TRIM)
    s.cap(HANDLE,.12,door_y-.37,DARK)
    # A low U-shaped pull, anchored at the top and bottom of the shallow stamped pocket.
    cx=101.46
    arc=[(door_y-.27,200.46),(door_y+.20,200.46),(door_y+.38,200.60),
         (door_y+.43,200.82),(door_y+.43,203.51),(door_y+.36,203.76),
         (door_y+.14,203.88),(door_y-.27,203.88)]
    rings=[]
    for i,(y,z) in enumerate(arc):
        dy,dz=np.array(arc[min(i+1,len(arc)-1)])-np.array(arc[max(0,i-1)])
        length=float(np.hypot(dy,dz))
        rings.append([(cx+.24*cos(a),y+.20*dz/length*sin(a),z-.20*dy/length*sin(a))
                      for a in np.arange(12)*pi/6])
    s.part.loft(rings,TRIM,False,True)
    return s.part.object()


def make_fabric():
    s=Shell("part_00009")
    # Rolled selvage tucked behind the continuous opening. No breaks or tension dimples mid-span.
    stages=[(-.18,FRONT-1.11),(.06,FRONT-.98),(.25,FRONT-.83),
            (.48,FRONT-.73),(.73,FRONT-.69),(.97,FRONT-.68)]
    s.returns(APERTURE,stages,FABRIC)
    s.cap(APERTURE,stages[-1][0],stages[-1][1],FABRIC)
    s.cap(APERTURE,stages[0][0],stages[0][1],FABRIC)
    obj=s.part.object()
    uv=obj.data.uv_layers[0]
    for loop in obj.data.loops:
        pos=obj.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=((pos.x-APERTURE[0])/32.,(pos.z-APERTURE[2])/32.)
    for poly in obj.data.polygons:
        if abs(poly.normal.y)<.9999:
            poly.use_smooth=True
    obj.data.update()
    return obj


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    frame,fabric=make_frame(),make_fabric()
    for obj in (frame,fabric):
        used={p.material_index for p in obj.data.polygons}
        for n in reversed(range(len(obj.data.materials))):
            if n not in used:
                obj.data.materials.pop(index=n)
    # Front triangles must cover the frame/door, but not span even a single point in the exposed textile.
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get()
    trees=[BVHTree.FromObject(o,dg) for o in (frame,fabric)]
    def cast(x,z):
        ray=Vector((x,300.,z))
        hits=[tree.ray_cast(ray,Vector((0,1,0))) for tree in trees]
        dist=[q[3] if q[0] is not None else 1e10 for q in hits]
        n=int(np.argmin(dist))
        hit=hits[n]
        return n,hit
    xs=np.linspace(108.2,383.55,109)
    zs=np.linspace(201.0,220.8,9)
    observations=[cast(x,z) for x in xs for z in zs]
    assert all(n==1 and hit[1].y<-.9999 for n,hit in observations)
    assert all(cast(x,z)[0]==0 and cast(x,z)[1][1].y<-.99 for x,z in
               [(82.0,212),(96,209),(175,197),(240.1,224.6),(386.8,214)])
    assert abs(float(np.ptp([hit[0].y for _,hit in observations])))<.003
    blend=OUT/"K01-Berth-Fabric-Continuous.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    # Preserve the stock component's slot identity for Unreal reimport; its per-slot
    # asset binding supplies the textile shader. The editable scene names the cloth directly.
    assert list(m.name for m in fabric.data.materials)==[FABRIC]
    fabric.data.materials[0]=geo.material(TRIM)
    geo.OUT=OUT
    assets=geo.export([frame,fabric])
    for row in assets.values():
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    assets["part_00009"]["bindings"]={TRIM:"/Game/Wayfarer/K01BerthHeaderFabric/M_K01_BerthFasciaTextile"}
    report=dict(assets=assets,blendSha256=geo.digest(blend),retiredIds=[],
                baselineGeometrySha256=geo.digest(BASE/"geometry.json"),outerCm=OUTER,
                serviceDoorCm=DOOR,handlePocketCm=HANDLE,fabricOpeningCm=APERTURE,
                fabricFlatCm=[APERTURE[0]+.97,APERTURE[1]-.97],fabricUVRepeatCm=32.,
                fabricSetbackCm=.68,uninterruptedFabricProbes=len(observations),
                testOnly=True,installed=False,addCollision=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("Fabric cover:",[(k,v["triangles"],v["slots"]) for k,v in assets.items()],flush=True)


if __name__=="__main__":
    main()
