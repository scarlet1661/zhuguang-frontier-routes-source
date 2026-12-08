"""Author the K-01 exterior forebody, landing-door surround and lower rub rails in ship cm."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin import HERE, LAB, Skin, read
from model import Surface, clip, export_surface, norm, source

KEY = "SM_K01_ForwardShell829"
SLOTS = ["mat_0239","mat_0237","mat_0236"]
PAINT, DARK, OCHRE = range(3)


class Forward:
    def __init__(self):
        self.mesh = Surface()
        self.features = {}
        self.stock = read()
        body = np.concatenate([v for k,v in self.stock.items() if k>="part_02452" and k!="part_02477"])
        self.side = Skin(body,1)
        self.roof = Skin(body,2)

    def feature(self, name, fn, *args):
        start = len(self.mesh.faces)
        fn(*args)
        count = len(self.mesh.faces)-start
        assert count>0,name
        self.features[name] = (start,count)

    def facet(self, pts, slot, outward):
        # Use the triangular plane's normal on skewed folds and preserve the UV scale of the paint.
        xyz = np.array(pts,float)
        for i in range(1,len(xyz)-1):
            p=xyz[[0,i,i+1]]
            n=norm(np.cross(p[1]-p[0],p[2]-p[0]))
            if np.dot(n,outward)<0:
                n=-n
            drop=np.argmax(abs(n))
            uv=p[:,[k for k in range(3) if k!=drop]]/70.
            self.mesh.add(np.column_stack((p,np.tile(n,(3,1)),uv,uv)),slot)

    def sweep(self, sections, slots, uvplane, cap):
        # A ring can be concave. The cap is triangulated in its cross-section plane.
        rings=np.array(sections,float)
        center=rings.mean(axis=1)
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            for i in range(len(a)):
                k=(i+1)%len(a)
                edge=(a[i]+b[i]+a[k]+b[k])*.25-(center[j]+center[j+1])*.5
                self.facet([a[i],a[k],b[k],b[i]],slots[i],edge)
        for ring,n in [(rings[0],center[0]-center[1]),(rings[-1],center[-1]-center[-2])]:
            plane=[Vector((float(p[uvplane[0]]),float(p[uvplane[1]]),0)) for p in ring]
            for t in tessellate_polygon([plane]):
                self.facet(ring[list(t)],cap,n)

    def y(self,x,z,s):
        y=self.side.outer(x,z,s)
        if y is None and x>=665:
            # At a horizontal lap between separate cockpit sheets a ray can pass
            # between their cut edges. Use the two immediately adjacent skin facets.
            near=[self.side.outer(x,z+d,s) for d in (-.22,.22)]
            if all(v is not None for v in near):
                y=sum(near)/2
        if y is None and -155<=x<=155 and z<2:
            # Doorway lower opening cuts back alongside the threshold at the first station.
            y=self.side.outer(x,2,s)
        if y is None:
            raise ValueError((x,z,s))
        return y

    def rail(self,s):
        # Taper at the leading end; both long flanks share a cranked top edge.
        fore=[(122,45,.48),(152,73,1),(191,73,1),(256,72,1),(365,71,1),
              (476,70,1),(551,69,1),(574,69,1),(602,48,.98),(654,47,.94),
              (722,46,.91),(785,45,.87),(854,44,.82),(896,43,.78),(905,42.5,.77),(917,42,.76)]
        port=[(-149,43,.35),(-129,67,.91),(-56,70,1),(48,71,1),(122,73,1)]
        stations=fore if s==1 else port+fore[1:]
        rings=[]
        for x,top,t in stations:
            # The bottom lip folds into the shadow of the dark casting.
            dz=[0,-1.4,-12*t,-36*t,-42*t,-44*t,-40*t]
            dy=[-1,6*t,21*t,21*t,16*t,5*t,-2]
            # Turn the face into the adjacent shell while retaining the full height
            # of the rail. The top line continues down to the joint without a raised toe.
            inset=float(np.interp(x,[896,905,917],[0,2,20]))
            rake=float(np.interp(x,[896,917],[0,8]))
            ring=[]
            for h,o in zip(dz,dy):
                xx=x+rake*h/(44*t)
                ring.append((xx,s*(self.y(xx,top+h,s)+o-inset),top+h))
            rings.append(ring)
        start=len(self.mesh.faces)
        self.sweep(rings,[PAINT]*4+[DARK,DARK,PAINT],(1,2),PAINT)
        # Cut two paint islands into the original outward face so neither an
        # overlay nor a stand-off is needed on the long diagonal identification marks.
        faces=self.mesh.faces[start:]
        slots=self.mesh.slots[start:]
        del self.mesh.faces[start:],self.mesh.slots[start:]
        for f,sl in zip(faces,slots):
            if sl!=PAINT or s*f[:,4].mean()<.85 or f[:,0].min()>=850 or f[:,0].max()<=805:
                self.mesh.add(f,sl)
                continue
            plain=[f]
            for x,width in [(807.,12.),(826.,4.8)]:
                mask=np.array([(x,18),(x+width,18),(x+width+10,31),(x+10,31)])
                left=[]
                for poly in plain:
                    core,rim=clip(poly,mask,True)
                    if core is None or len(core)<3:
                        left.append(poly)
                    else:
                        self.mesh.add(core,OCHRE)
                        left.extend(rim)
                plain=left
            for poly in plain:
                self.mesh.add(poly,sl)

    def lower(self,s):
        fore=[(146,38,3,6),(171,45,-20,16),(247,43,-18,15),(306,42,-17,14),
              (391,41,-17,14),(420,41,-41,17),(457,41,-49,18),(516,40,-48,18),
              (553,40,-15,15),(573,40,-15,15),(602,28,-18,14),(655,26,-19,14),
              (720,25,-20,12),(785,24,-20,12),(855,23,-17,10),(895,22,-13,9),
              (905,22,-10,5),(914,20.6,-8,-2)]
        port=[(-148,32,4,5),(-128,41,-15,13),(-52,42,-17,15),(44,43,-17,15)]
        rings=[]
        for x,top,bottom,projection in (fore if s==1 else port+fore):
            # A flat dark fascia rises into the light rail. At its lower crease the inclined
            # return cuts back sharply toward the belly without approaching the landing gear.
            cross=[(top,-2),(top,projection-1),(top-5,projection+1),(bottom+5,projection+1),
                   (bottom,projection-4),(bottom-2,-3),(bottom+6,-4)]
            rings.append([(x,s*(self.y(x,z,s)+o),z) for z,o in cross])
        self.sweep(rings,[DARK]*7,(1,2),DARK)

    def panel(self,s,outline,levels):
        # Parallel outlines are expressed about a local centre. Each level gives
        # (scale in X,scale in Z,stand-off,material), in skin-following coordinates.
        outline=np.array(outline,float)
        c=outline.mean(axis=0)
        rings=[]
        for sx,sz,offset,slot in levels:
            pts=(outline-c)*[sx,sz]+c
            rings.append(np.array([(x,s*(self.y(x,z,s)+offset),z) for x,z in pts]))
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            for j in range(len(a)):
                k=(j+1)%len(a)
                center=(a[j]+a[k]+b[j]+b[k])*.25
                outward=[center[0]-c[0],s*max(4.,np.linalg.norm(center[[0,2]]-c)*.5),center[2]-c[1]]
                self.facet([a[j],a[k],b[k],b[j]],levels[i+1][3],outward)
        for ring,out,slot in [(rings[0],-s,levels[0][3]),(rings[-1],s,levels[-1][3])]:
            projected=[Vector((p[0],p[2],0)) for p in ring]
            for t in tessellate_polygon([projected]):
                self.facet(ring[list(t)],slot,[0,out,0])

    def cheek(self,s):
        # Raked top sits below the actual lower side pane edge along its whole length.
        outside=[(668,62),(681,56),(875,55),(911,65),(913,76),(895,89),(815,156),
                 (774,182),(692,203),(670,192)]
        self.panel(s,outside,[(1,1,-1,DARK),(1,1,2.4,DARK),(.990,.985,4.2,DARK),
                              (.971,.949,8.9,PAINT),(.95,.922,9.6,PAINT)])
        inner=[(691,77),(702,70),(866,69),(879,77),(875,86),(777,160),(704,179),(691,169)]
        self.panel(s,inner,[(1,1,8,DARK),(1,1,11.2,DARK),(.981,.956,11.7,DARK),
                            (.965,.926,14.2,PAINT),(.946,.900,14.2,PAINT)])

    def door(self):
        # Follow the top chamfers and both jambs as one inverted U. The installed brow
        # projects to y=386. The new folded lip laps its top and turns onto its front.
        # Every side outline lies outside |x|=115 below the existing soffit.
        inner=[(-121,5),(-119,237),(-117,259),(-113,270),(-103,279),(103,279),
               (113,270),(117,259),(119,237),(121,5)]
        outer=[(-152,5),(-151,235),(-147,266),(-136,284),(-120,301),(120,301),
               (136,284),(147,266),(151,235),(152,5)]
        rings=[]
        for i,(a,b) in enumerate(zip(inner,outer)):
            header=i in (4,5)
            face_y = 390.5 if header else (386.5 if i in (3,6) else 381.)
            inner_y = 385.5 if header else (381. if i in (3,6) else 369.)
            # Inward bevel darkens toward the retained metal jamb and its seal.
            span=[(0,inner_y-1),(.10,inner_y+1),(.24,face_y-1.3),(.34,face_y),
                  (.76,face_y),(.97,face_y-6),(1,356),(0,356)]
            rings.append([((1-f)*a[0]+f*b[0],y,(1-f)*a[1]+f*b[1]) for f,y in span])
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            forward=norm(np.array(inner[j+1],float)-inner[j])
            lateral=np.array([forward[1],0,-forward[0]])
            face_class=[DARK,DARK,PAINT,PAINT,PAINT,PAINT,DARK,DARK]
            for k in range(len(a)):
                k1=(k+1)%len(a)
                n=[0,1,0] if k in (1,2,3,4) else (-lateral if k in (5,6) else lateral)
                self.facet([a[k],a[k1],b[k1],b[k]],face_class[k],n)
        for r in (rings[0],rings[-1]):
            for t in tessellate_polygon([[Vector((p[0],p[1],0)) for p in r]]):
                self.facet(np.asarray(r)[list(t)],DARK,[0,0,-1])

    def brow(self):
        # Compound visor: a transverse ridge over the windshield, two downturned cheeks
        # over the lateral panes, and clipped lower ends on the last opaque roof facet.
        rings=[]
        for y in [-291,-281,-245,-207,-197,-188,-176,-115,0,115,176,188,197,207,245,281,291]:
            ay=abs(y)
            span=max(0,(ay-188)/103)
            rear=749+12*span
            front=796.2-6*max(0,(ay-277)/14)
            strength=1-.5*max(0,(ay-267)/24)
            xs=[rear,rear+3,rear+12,(rear+front)*.5+4,front-4,front,front-1,front-3,rear+1]
            offs=[-.5,2,5.5,7.2,7.2,4.0,1.7,.6,-1.0]
            ring=[]
            for x,off in zip(xs,offs):
                z=self.roof.outer(x,y,1)
                assert z is not None,(x,y)
                ring.append((x,y,z+off*strength))
            rings.append(ring)
        self.sweep(rings,[PAINT]*5+[DARK,DARK,DARK,PAINT],(0,2),PAINT)

    def collar(self,s):
        # Transition from the marked straight side panel to the sloped canopy cheeks.
        # Keep the plate below the RCS and above the rail clear so the installed
        # marking and the ochre stripe are both exposed.
        seam=[(634,49),(648,49),(658,62),(658,200),(655,217),(648,226),(638,217),(635,199)]
        self.panel(s,seam,[(1,1,-1,DARK),(1,1,1.5,DARK),(.73,.95,3.2,PAINT)])

    def hatch(self,s):
        outline=[(222,-8),(231,-13),(294,-13),(303,-7),(303,16),(297,24),(231,24),(222,17)]
        self.panel(s,outline,[(1,1,11,DARK),(1,1,20,DARK),(.95,.91,21.5,DARK),
                              (.88,.76,22.7,DARK)])
        grip=[(247,5),(250,3),(275,3),(278,5),(278,9),(275,10),(249,10),(247,9)]
        self.panel(s,grip,[(1,1,22.2,DARK),(1,1,24,DARK),(.83,.65,25.1,PAINT)])

    def create(self):
        for side,tag in [(1,"starboard"),(-1,"port")]:
            for label,task in [("underbeam",self.lower),("rub_rail",self.rail),("canopy_cheek",self.cheek),
                               ("panel_termination",self.collar),("lower_access",self.hatch)]:
                self.feature(tag+"_"+label,task,side)
        self.feature("boarding_door_wrap",self.door)
        self.feature("windshield_eyebrow",self.brow)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build=Forward()
    build.create()
    fbx=HERE/(KEY+".fbx")
    data=export_surface(KEY,build.mesh,np.zeros(3),SLOTS,["UVMap","UVMap.001"],fbx)
    output=source.batch_models(fbx)[KEY]
    assert output["slots"]==SLOTS and len(output["starts"])==len(build.mesh.faces)
    v=output["V"]*[100,-100,100]
    assert np.allclose([v.min(axis=0),v.max(axis=0)],data["boundsLocalCm"],atol=.001)
    bvh_check(build)
    data.update(part=KEY,fbx=fbx.name,origin=[0,0,0],rotation=[0,0,0],scale=[1,1,1],
                collision="NoCollision",units="UE centimetres",base="MAIN828",
                materialAssets=["/Game/Wayfarer/Materials/Instances/MI_"+s for s in SLOTS],
                features={k:{"firstTriangle":v[0],"triangles":v[1]} for k,v in build.features.items()},
                checkedClearance=["glazing and seals physically disjoint","doorway |x|<112 clear below z=256",
                                  "forward gear well at |y|<=225 clear below z=-65"])
    data["parts"]={KEY:{k:data[k] for k in ("fbx","triangles","boundsLocalCm","sha256")}}
    data["parts"][KEY]["slotAssets"]=dict(zip(SLOTS,data["materialAssets"]))
    (HERE/"manifest.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(KEY,data["triangles"],data["boundsLocalCm"],data["sha256"])


def bvh_check(build):
    from mathutils.bvhtree import BVHTree
    def tree(faces):
        xyz=np.asarray(faces).reshape(-1,3)
        return BVHTree.FromPolygons(xyz.tolist(),np.arange(len(xyz)).reshape(-1,3).tolist(),all_triangles=True)
    faces=np.asarray(build.mesh.faces)[:,:,:3]
    delta=tree(faces)
    for key in ["part_01821","part_01822","part_01823","part_01839"]:
        hits=delta.overlap(tree(build.stock[key]))
        assert not hits,(key,hits[:5])
    for tri in faces:
        if tri[:,2].min()<256 and tri[:,2].max()>-25 and tri[:,1].min()>330:
            assert tri[:,0].min()>=112 or tri[:,0].max()<=-112
        if tri[:,0].max()>=509 and tri[:,0].min()<=613:
            assert np.min(abs(tri[:,1]))>225 or tri[:,2].min()>-65


if __name__=="__main__":
    main()
