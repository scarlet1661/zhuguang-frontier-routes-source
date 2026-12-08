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
SLOTS = ["K01_Ivory","mat_0237","mat_0236","K01_Graphite","mat_0238","K01_SkirtMetal","K01_FootSteel"]
PAINT, DARK, OCHRE, GRAPHITE, STEEL, SKIRT, FOOT = range(7)
MATERIALS=["/Game/K01ShellMatch830/Materials/MI_K01_Ivory",
           "/Game/Wayfarer/Materials/Instances/MI_mat_0237",
           "/Game/Wayfarer/Materials/Instances/MI_mat_0236",
           "/Game/K01ShellMatch830/Materials/MI_K01_Graphite",
           "/Game/Wayfarer/Materials/Instances/MI_mat_0238",
           "/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal",
           "/Game/K01ShellMatch830/Materials/MI_K01_FootSteel"]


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
            for distance in (.22,.6,1.2,2.):
                for dx,dz in ((0,distance),(distance,0)):
                    near=[self.side.outer(x+dx*i,z+dz*i,s) for i in (-1,1)]
                    if all(v is not None for v in near) and abs(near[1]-near[0])<7:
                        y=sum(near)/2
                        break
                if y is not None:
                    break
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

    def folded_panel(self,s,outline,levels,grid_x,grid_z):
        # Each tessellated patch follows the original pressing. A single triangular
        # fan between the top and bottom edges would slice through the chine.
        outline=np.asarray(outline,float);c=outline.mean(axis=0)
        axes=(grid_x,grid_z)
        def map3(v,h):return (v[0],s*(self.y(*v,s)+h),v[1])
        def clip2(poly,ax,cut,sign):
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                va=(a[ax]-cut)*sign;vb=(b[ax]-cut)*sign
                if va>=0:out.append(a)
                if (va<0<vb) or (vb<0<va):
                    out.append(a+(b-a)*(va/(va-vb)))
            return out
        def faces(poly,depth,slot):
            polys=[poly]
            for ax,coords in enumerate(axes):
                for cut in coords:
                    divided=[]
                    for pp in polys:
                        if min(p[ax] for p in pp)<cut-1.e-7 and max(p[ax] for p in pp)>cut+1.e-7:
                            divided.extend(q for sg in (1,-1) if len(q:=clip2(pp,ax,cut,sg))>=3)
                        else:divided.append(pp)
                    polys=divided
            for p in polys:self.facet([map3(a,depth) for a in p],slot,[0,s,0])
        ring_xy=[(outline-c)*[sx,sz]+c for sx,sz,depth,slot in levels]
        for j,(a,b) in enumerate(zip(ring_xy,ring_xy[1:])):
            da,db=levels[j][2],levels[j+1][2]
            for i in range(len(a)):
                k=(i+1)%len(a);a0,a1,b0,b1=a[i],a[k],b[i],b[k]
                sample={0.,1.}
                for axis,cuts in enumerate(axes):
                    for start,end in [(a0,a1),(b0,b1)]:
                        if abs(end[axis]-start[axis])>1.e-7:
                            sample.update((cut-start[axis])/(end[axis]-start[axis]) for cut in cuts if min(start[axis],end[axis])<cut<max(start[axis],end[axis]))
                tt=sorted(sample)
                for t,t1 in zip(tt,tt[1:]):
                    av=a0+(a1-a0)*t;bv=b0+(b1-b0)*t
                    av1=a0+(a1-a0)*t1;bv1=b0+(b1-b0)*t1
                    radial=(av+bv+av1+bv1)*.25-c
                    self.facet([map3(av,da),map3(av1,da),map3(bv1,db),map3(bv,db)],
                               levels[j+1][3],[radial[0],s*np.linalg.norm(radial)*.8,radial[1]])
        p=ring_xy[-1]
        for tri in tessellate_polygon([[Vector((v[0],v[1],0)) for v in p]]):
            faces(list(p[list(tri)]),levels[-1][2],levels[-1][3])

    def cheek(self,s):
        # One folded sheet under the side window. Its broad face meets the sill and
        # the existing cockpit skin through a narrow rebate, with no second raised badge.
        panel=[(678,56),(686,49),(872,48),(888,53),(889,85),(803,149),
               (713,184),(680,189),(677,182)]
        self.folded_panel(s,panel,[(1,1,-.7,DARK),(1,1,1.6,DARK),(.988,.983,2.0,DARK),
                            (.982,.976,2.8,PAINT)],[696,721,747,766,788,810,840,870],[59,75,108,149,174])
        for x,z in [(689,60),(689,175),(877,61),(874,81)]:
            self.rivet(s,x,z,1.7,3.4)
        self.panel(s,[(685,91),(688,90),(688,121),(685,123)],
                   [(1,1,2.7,GRAPHITE),(1,1,3.8,GRAPHITE)])

    def rivet(self,s,x,z,r,offset):
        angles=np.arange(8)*np.pi/4.
        shape=np.column_stack((x+r*np.cos(angles),z+r*np.sin(angles)))
        self.panel(s,shape,[(1,1,offset-.55,GRAPHITE),(1,1,offset,GRAPHITE),
                            (.58,.58,offset+.08,STEEL)])

    def chin(self,s):
        # Two overlapping nose pressings, the large trapezoidal graphite plate
        # climbing toward the fore sill. Both follow the underlying stock facets.
        plate=[(902,-29),(911,-33),(1003,-22),(1025,-8),(1037,24),
               (1031,32),(942,42),(934,37)]
        self.folded_panel(s,plate,[(1,1,-.5,DARK),(1,1,1.3,DARK),
                            (.981,.96,2.0,GRAPHITE),(.974,.948,2.1,GRAPHITE)],
                          [909,914,919,920,925,932,945,974,1008,1026],[-26,-16,-6,-.5,1.7,8,24])
        for x,z in [(918,-23),(994,-15),(1024,24),(945,33)]:
            self.rivet(s,x,z,2.1,2.65)
        tip=[(1032,-13),(1038,-15),(1059,-11),(1061,-6),(1060,21),
             (1057,27),(1045,24)]
        self.folded_panel(s,tip,[(1,1,-.4,DARK),(1,1,1.1,DARK),(.93,.87,2.4,GRAPHITE)],
                          [1040,1053],[-8,-4,-.5,1.7,8,22])

    def glass_reveal(self,s):
        # The painted lip follows the outer side of the window. Set the sloping
        # edge by the two surveyed glass corners, with the rubber reveal showing
        # between lip and glass. This feature folds into the rear jamb of the visor.
        rings=[]
        for x in (789,794,801,817,844,873,896,907,914):
            z=188-(x-799)*.816
            strength=float(np.interp(x,[789,799,904,914],[.3,1,1,.32]))
            ring=[]
            for dz,offset in [(-7,-1),(-6,2.1),(-5,5.8),(-2,7),(-.5,5.0),(0,.8),(-1,-1)]:
                zz=z-5+dz*strength
                ring.append((x,s*(self.y(x,zz,s)+offset*strength),zz))
            rings.append(ring)
        self.sweep(rings,[PAINT,PAINT,PAINT,PAINT,GRAPHITE,DARK,DARK],(1,2),PAINT)

    def gear_shroud(self,s):
        # A stationary split exterior fairing covers the upper well, leaving
        # the deployed shock and the pad fully free inboard of the inner return.
        stations=[(365,8,17,338,340),(379,-19,24,315,342),(413,-83,20,276,344),
                  (431,-111,20,258,343),(438,-115,20,255,342),(502,-115,20,254,337),
                  (518,-107,20,257,333),(545,-73,19,271,328),(565,-32,18,303,327),
                  (572,-16,15,316,326)]
        rings=[]
        for x,bottom,top,foot,shoulder in stations:
            h=top-bottom
            # Inner lower edge stays above/beside the free-volume of the door
            # and pad. Long broad and short clipped planes converge on the foot.
            points=[(shoulder-15,top),(shoulder+3,top),(shoulder+7,top-h*.13),
                    (foot+9,bottom+h*.16),(foot+5,bottom+h*.055),(foot,bottom),
                    (foot-12,bottom+2),(foot-13,bottom+h*.22),(shoulder-16,top-h*.14)]
            rings.append([(x,s*y,z) for y,z in points])
        self.sweep(rings,[DARK,SKIRT,SKIRT,GRAPHITE,GRAPHITE,DARK,DARK,DARK,DARK],
                   (1,2),DARK)

    def rear_gear_shroud(self,s):
        # Wide shoulder saddle narrows toward the true heel at (-825, ±370).
        # Across the whole projected stroke keep the inner wall outboard of
        # the existing rear panel and shoe. The foot remains independently movable.
        levels=[
            # Z, aft/front X, inner/outboard Y at X=-825, face yaw slope, corner width
            (-13,-947,-659,461,618,-.375,18),
            (-37,-939,-667,446,616,-.375,18),
            (-47,-927,-676,439,609,-.33,19),
            (-64,-906,-689,433,590,-.30,21),
            (-106,-874,-719,424,546,-.19,17),
            (-133,-868,-758,418,502,-.095,11),
            (-139,-864,-764,416,494,-.06,9),
            (-141,-863,-765,416,493,-.06,8),
            (-143,-865,-763,415,495,-.06,8),
            (-149,-865,-763,415,495,-.06,8),
            (-152,-862,-766,415,492,-.06,7)]
        rings=[]
        for z,x0,x1,in_y,out_y,yaw,corner in levels:
            def outer(x):return min(624.,out_y+yaw*(x+825.))
            rings.append(np.array([(x,s*y,z) for x,y in [
                (x0+corner,in_y),(x0,in_y+9),(x0,outer(x0)-corner),
                (x0+corner,outer(x0+corner)),(x1-corner,outer(x1-corner)),
                (x1,outer(x1)-corner),(x1,in_y+9),(x1-corner,in_y)]]))
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            for i in range(8):
                k=(i+1)%8
                mid=(a[i]+a[k]+b[i]+b[k])*.25
                direction=mid-(a.mean(axis=0)+b.mean(axis=0))*.5
                # Sloping face and the end folds have deliberately different
                # reflections. The lower collar has a top land and a rolled hem.
                slot=SKIRT if i in (2,3,4,5) else GRAPHITE
                if j>=6:slot=FOOT if j in (7,8) and i in (2,3,4,5) else GRAPHITE
                self.facet([a[i],a[k],b[k],b[i]],slot,direction)
        self.facet(rings[0],GRAPHITE,[0,0,1])
        self.facet(rings[-1],GRAPHITE,[0,0,-1])

    def door(self):
        # Follow the top chamfers and both jambs as one inverted U. The installed brow
        # projects to y=386. The new folded lip laps its top and turns onto its front.
        # Every side outline lies outside |x|=115 below the existing soffit.
        inner=[(-113,-13),(-113,221),(-113,256),(-108,262),(-97,270),(97,270),
               (108,262),(113,256),(113,221),(113,-13)]
        outer=[(-155,-13),(-156,222),(-155,263),(-146,285),(-125,304),(125,304),
               (146,285),(155,263),(156,222),(155,-13)]
        rings=[]
        for i,(a,b) in enumerate(zip(inner,outer)):
            header=i in (4,5)
            face_y = 413 if header else (414 if i in (3,6) else 415)
            # The reveal reaches the fixed old return, then its seal, machined
            # bevel, narrow flat and shoulder turn all the way back to hull skin.
            span=[(0,352),(0,face_y-11),(.09,face_y-8),(.15,face_y-7),
                  (.30,face_y-1.4),(.39,face_y),(.63,face_y),
                  (.89,face_y-9),(1,377),(1,348)]
            rings.append([((1-f)*a[0]+f*b[0],y,(1-f)*a[1]+f*b[1]) for f,y in span])
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            forward=norm(np.array(inner[j+1],float)-inner[j])
            lateral=np.array([forward[1],0,-forward[0]])
            face_class=[GRAPHITE,DARK,GRAPHITE,PAINT,PAINT,PAINT,PAINT,PAINT,PAINT,DARK]
            for k in range(len(a)):
                k1=(k+1)%len(a)
                n=[0,1,0] if 1<=k<=7 else (-lateral if k==0 else lateral)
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
            offs=[-.5,2.5,7.5,11.2,11.2,6.7,2.9,1.0,-1.0]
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
                               ("panel_termination",self.collar),("lower_access",self.hatch),
                               ("nose_bumper",self.chin),("gear_fairing",self.gear_shroud),
                               ("window_reveal",self.glass_reveal),("rear_gear_fairing",self.rear_gear_shroud)]:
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
                materialAssets=MATERIALS,hideVisualIds=["part_01138","part_01139","part_02473","part_02474","part_02477"],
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
