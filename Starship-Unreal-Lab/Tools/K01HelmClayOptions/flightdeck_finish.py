"""Finish the physical joints identified in visual review, in stock hull coordinates."""
import math
import bpy
import numpy as np
from mathutils import Vector


def finish(ctx):
    mesh,box,rod,profile,material=[ctx[k] for k in ("mesh","box","rod","profiled","material")]
    carbon,alloy,seal,lip,olive,felt=[ctx[k] for k in ("carbon","alloy","seal","lip","olive","felt")]
    panel=ctx["panel"]; glass=ctx["glass"]; scene=ctx["scene"]
    glassramp=next(n for n in glass.node_tree.nodes if n.type=="VALTORGB")
    glassramp.color_ramp.elements[0].color=(.025,.03,.035,1)
    glassramp.color_ramp.elements[1].color=(.21,.21,.21,1)

    def circular(name,center,axis,r,depth,mat):
        n=Vector(axis).normalized()
        u=n.cross(Vector((0,0,1)) if abs(n.z)<.85 else Vector((0,1,0))).normalized()
        v=n.cross(u);p=Vector(center)
        sections=[[p+n*z+(math.cos(t)*u+math.sin(t)*v)*radius
                   for t in np.arange(24)*math.tau/24] for z,radius in
                  ((-.04,r*.86),(0,r),(depth*.75,r),(depth,r*.84))]
        return profile(name,sections,mat)
    def fastener(p,axis=(0,0,1),r=.53):
        n=Vector(axis).normalized();p=Vector(p)
        circular("Captive stud | dark cup",p,n,r*1.17,.055,seal)
        circular("Captive stud | flush head",p+n*.055,n,r,.10,lip)
        u=n.cross(Vector((1,0,0)) if abs(n.x)<.85 else Vector((0,1,0))).normalized();v=n.cross(u)
        box("Head | recessed drive",p+n*.161,(r*1.12,r*.16,.01),seal,basis=(u,v,n))

    # Develop the cowl between the physical lower glass seal and the backs of
    # the three instrument modules. Vent openings are holes in this sheet.
    xs=[0,66,93,126,160,182,200]
    xf=[888,888,881,864,854,848,856]
    zf=[146.4,146.0,140.4,131.4,126.6,119.5,119]
    xb=[913,913,913,913,912,910,909]
    zb=[148.8,148.8,148.8,148.8,148.7,144,132]
    def cowl(y,t):
        a=abs(y);x0=np.interp(a,xs,xf);x1=np.interp(a,xs,xb)
        z0=np.interp(a,xs,zf);z1=np.interp(a,xs,zb)
        return Vector((x0+(x1-x0)*t,y,z0+(z1-z0)*t+.16*math.sin(t*math.pi)))
    ports=[(-147,-119),(-63,-22),(22,63),(119,147)]
    rings=sorted(set([-v for v in xs]+xs+[v for pair in ports for v in pair]+[-78,78]))
    # The four sill outlets replace the two embedded early shroud mockups.
    for ob in list(ctx["hardware"].objects):
        if ob.name.startswith(("Demist | dark well","Outlet | end bridge","Outlet | rolled lip","Demist | fixed angled fin")):
            bpy.data.objects.remove(ob,do_unlink=True)
    top_verts=[];top_faces=[];indices={}
    for lo,hi in zip(rings,rings[1:]):
        mid=(lo+hi)/2
        bands=[(0,.60),(.78,1)] if any(a<mid<b for a,b in ports) else [(0,.60),(.6,.78),(.78,1)]
        for t0,t1 in bands:
            p=[cowl(lo,t0),cowl(hi,t0),cowl(hi,t1),cowl(lo,t1)]
            face=[]
            for i in (0,3,2,1):
                key=tuple(p[i])
                if key not in indices:indices[key]=len(top_verts);top_verts.append(p[i])
                face.append(indices[key])
            top_faces.append(tuple(face))
        for t,drop in ((0,11),(1,5)):
            a,b=cowl(lo,t),cowl(hi,t)
            mesh("Sill | turned underside",[a,b,b-Vector((0,0,drop)),a-Vector((0,0,drop))],[(0,1,2,3)],alloy)
        a,b=cowl(lo,1),cowl(hi,1)
        rod("Laminated windshield | lower rubber heel",a+Vector((-.45,0,.05)),b+Vector((-.45,0,.05)),1.2,.52,seal,r=.19)
    deck_skin=mesh("Sill | developed anti-glare surface",top_verts,top_faces,carbon)
    for face in deck_skin.data.polygons:face.use_smooth=True
    for lo,hi in ports:
        corners=[cowl(lo,.60),cowl(hi,.60),cowl(hi,.78),cowl(lo,.78)]
        below=[p-Vector((0,0,2.3)) for p in corners]
        mesh("Demist plenum | pressed recess",corners+below,
             [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],seal)
        for y in np.arange(lo+.8,hi-.55,1.65):
            a,b=cowl(y,.60),cowl(y+.35,.78)
            rod("Demist plenum | angled louvre",a-Vector((0,0,.34)),b-Vector((0,0,.78)),.31,.22,alloy,r=.05)
        for j in (0,2):rod("Demist | rolled opening edge",corners[j],corners[j+1],.26,.17,alloy,r=.05)
    for s in (-1,1):
        y=-75.658 if s==-1 else 78.166
        def top_z(x,py):
            a,b=cowl(py,0),cowl(py,1)
            return cowl(py,(x-a.x)/(b.x-a.x)).z
        arch=[]
        # Follow the cowl under the entire shoe. The pads on each side are wide
        # enough for the head of an accessible captive stud to sit on top.
        for x,peak in ((901.7,.82),(902.5,.86),(903.4,1.12),(904.4,1.66),
                       (905.5,2.40),(906.5,2.80),(907.5,2.85),(908.5,2.30),
                       (909.5,1.55),(910.5,.94),(911.5,.82),(912.7,.82)):
            arch.append([(x,y+s*dy,top_z(x,y+s*dy)+h) for dy,h in
                         ((-6.1,-.20),(-6.1,.50),(-5.65,.81),(-3.10,.81),(-1.85,peak),
                          (1.85,peak),(3.10,.81),(5.65,.81),(6.1,.50),(6.1,-.20))])
        profile("Windscreen bow | forged mounting foot",arch,alloy,bevel=.08)
        for offset in (-4.48,4.48):
            py=y+offset
            fastener((905.7,py,top_z(905.7,py)+.81),r=.56)
        # Narrow glazing on the side aperture returns onto the original corner
        # posts, avoiding second coincident front panes.
        mesh("Side transparency | laminate",[(799,s*202,239),(799,s*285,187),
             (909,s*267,95),(909,s*185,148)],[(0,1,2,3)],glass,ctx["glazing"])

        # The upper sidewall and screen mount meet on a return with an exposed
        # gasket. The visible gap follows the wall sweep instead of ending square.
        rail=[(682,157,104),(724,167,111),(782,181,118.5),(825,191,127),(867,199,133),(895,201,137)]
        for i,(a,b) in enumerate(zip(rail,rail[1:])):
            a=Vector((a[0],s*a[1],a[2]));b=Vector((b[0],s*b[1],b[2]))
            profile("Sidewall | folded deck return",[[p+Vector((0,s*y,z)) for y,z in
                    ((0,-15),(0,-1),(.45,0),(3.15,.12),(3.45,-.37),(3.45,-15))] for p in (a,b)],olive,bevel=.24)
            rod("Sidewall | captive edge packing",a+Vector((0,s*-.32,-.6)),b+Vector((0,s*-.32,-.6)),.49,.58,seal)
            rod("Sidewall | kick strip",a+Vector((0,-s*.16,-30)),b+Vector((0,-s*.16,-30)),.75,2.65,alloy)
            mid=a.lerp(b,.48)
            fastener(mid+Vector((0,-s*.08,-6.2)),(0,-s,0),.44)
        # Continuous cowl down to the existing forward bulkhead, hiding the
        # set from sight behind the side displays and pedal mechanism.
        row=[(913,s*5,145),(913,s*92,146),(912,s*162,145),(909,s*200,130)]
        for a,b in zip(row,row[1:]):
            mesh("Pressure bulkhead | inner cover",[a,b,(b[0],b[1],15),(a[0],a[1],15)],[(0,1,2,3)],felt)
    # A few real operating annunciators. The inactive caps stay unlit; the
    # small lens volumes are part of the pre-existing button geometry.
    lamps=[]
    for p in ctx["pieces"](panel):
        center,span=ctx["bounds"](p,(ctx["origin"],ctx["axes"]))
        if abs(center[1]-34.06)>.3 or not (6.8<span[0]<7.9):continue
        if not any(abs(center[0]-x)<.42 for x in (-49.92,-31.8,13.6)):continue
        amber=center[0]<-45
        source=material("Ground state | backlit amber" if amber else "Ground state | backlit sea green",
                       (.27,.13,.024) if amber else (.051,.17,.13),.34)
        b=source.node_tree.nodes["Surface"]
        b.inputs["Emission Color"].default_value=(.84,.39,.067,1) if amber else (.20,.71,.47,1)
        b.inputs["Emission Strength"].default_value=.65
        panel.data.materials.append(source)
        lamps.append(source)
        for i in p.faces:panel.data.polygons[i].material_index=len(panel.data.materials)-1

    # Conform the tailored upholstery to the actual seat's rear surface.
    # Rays are limited to the original seat objects, away from the flight deck.
    fabric=material("Seat | blue graphite aviation twill",(.061,.092,.105),.84,grain=7)
    nt=fabric.node_tree;geo=nt.nodes.new("ShaderNodeNewGeometry");surf=nt.nodes["Surface"]
    surf.inputs["Sheen Weight"].default_value=.28
    noise=nt.nodes.new("ShaderNodeTexNoise");nt.links.new(geo.outputs["Position"],noise.inputs[0])
    noise.inputs["Scale"].default_value=2.7;noise.inputs["Detail"].default_value=3
    weave=nt.nodes.new("ShaderNodeTexWave");weave.wave_type="BANDS";weave.bands_direction="DIAGONAL"
    nt.links.new(geo.outputs["Position"],weave.inputs[0]);weave.inputs["Scale"].default_value=1.0
    mult=nt.nodes.new("ShaderNodeMath");mult.operation="MULTIPLY_ADD"
    nt.links.new(weave.outputs["Fac"],mult.inputs[0]);mult.inputs[1].default_value=.46;nt.links.new(noise.outputs["Fac"],mult.inputs[2])
    tint=nt.nodes.new("ShaderNodeValToRGB")
    for e,v in zip(tint.color_ramp.elements,((.038,.057,.067,1),(.12,.168,.18,1))):e.color=v
    nt.links.new(mult.outputs[0],tint.inputs[0]);nt.links.new(tint.outputs[0],surf.inputs["Base Color"])
    for name in ("part_00063","part_00065","part_00066","part_00067","part_00068"):
        o=bpy.data.objects.get(name)
        if o and o.material_slots:o.material_slots[0].material=fabric
    nodes=[o for o in scene.objects if o.name.startswith("part_000") and o.type=="MESH"]
    def back(y,z):
        pt=Vector((645,y,z));direction=Vector((1,0,0));hits=[]
        for o in nodes:
            inv=o.matrix_world.inverted();found,p,_,_=o.ray_cast(inv@pt,(inv.to_3x3()@direction).normalized())
            if found:hits.append((o.matrix_world@p).x)
        if not hits:raise ValueError(("Seat cover fell outside the stock headrest",y,z))
        return min(hits)
    def cover_point(y,z,bulge=.16):
        return Vector((back(y,z)-bulge,y,z))
    def edge(t):
        co,si=math.cos(t),math.sin(t)
        return 20.2*math.copysign(abs(co)**.50,co),161+12.4*math.copysign(abs(si)**.50,si)
    angles=np.arange(112)*math.tau/112;vs=[cover_point(0,161)];fs=[]
    for j,r in enumerate(np.linspace(.05,1,18)):
        for t in angles:
            y,z=edge(t);y*=r;z=161+(z-161)*r
            vs.append(cover_point(y,z,.18+.31*(1-r*r)))
        for i in range(112):
            a=1+j*112+i;b=1+j*112+(i+1)%112
            fs.append((0,b,a) if not j else (a-112,b-112,b,a))
    o=mesh("Head restraint | tailored rear upholstery panel",vs,fs,fabric)
    for p in o.data.polygons:p.use_smooth=True
    bd=[cover_point(*edge(t),.29) for t in angles]
    for i,(a,b) in enumerate(zip(bd,bd[1:]+bd[:1])):
        rod("Head restraint | sewn welt",a,b,.20,.20,ctx["threadmat"],r=.05)
        a=Vector((a.x-.015,a.y*.981,161+(a.z-161)*.969))
        b=Vector((b.x-.015,b.y*.981,161+(b.z-161)*.969))
        rod("Head restraint | double needle return",a.lerp(b,.10),a.lerp(b,.60),.07,.09,ctx["threadmat"],r=0)

    spine=bpy.data.objects["part_00064"]
    if spine.material_slots:spine.material_slots[0].material=carbon

    # Removable avionics cooling covers on the inboard faces of both stations.
    # Locate the face from the actual inboard surface, then form louvers into
    # the plate with folded sides, a bottom recess and a front overhang.
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"];inv=rack.matrix_world.inverted()
    for s in (-1,1):
        ok,pt,_,_=rack.ray_cast(inv@Vector((768,0,78)),(inv.to_3x3()@Vector((0,s,0))).normalized())
        if not ok:raise ValueError("No workstation cheek for the service panel")
        ctr=rack.matrix_world@pt
        u=Vector((1,s*.466,0)).normalized();v=Vector((0,0,1));n=Vector((.466,-s,0)).normalized()
        def P(x,z,h):return ctr+u*x+v*z+n*h
        rim=[(-24,-13),(21,-13),(24,-10),(24,11),(21,13),(-24,13),(-25,12),(-25,-12)]
        for size,h1,h2,mat in ((1.04,.0,.28,seal),(1,.26,.65,alloy)):
            profile("Avionics cheek | pressed service cover",[[P(x*size,z*size,h) for x,z in rim] for h in (h1,h2)],mat,bevel=.14)
        for i in range(4):
            z=-6+i*3.5
            shape=[(-14,z-.9),(13,z-.9),(14,z),(13,z+1.0),(-14,z+1.0),(-15,z)]
            mesh("Cooling port | shaded throat",[P(x,h,.69) for x,h in shape],[tuple(range(6))],seal)
            profile("Cooling port | press-formed hood",[[P(x,z+dz,h) for dz,h in
                        ((1.15,.68),(1.05,.96),(.46,1.46),(-.32,1.61),(-.39,1.48),(.48,.69))]
                        for x in (-14.1,13.4)],olive,bevel=.10)
        for x in (-22,20):
            for z in (-10.2,10.2):fastener(P(x,z,.65),n,.53)

        # The aft face directly below the palm rest, visible in the seat-back
        # camera, is perpendicular to the inboard cooling cover above.
        ok,pt,_,_=rack.ray_cast(inv@Vector((650,s*90,87)),(inv.to_3x3()@Vector((1,0,0))).normalized())
        if not ok:raise ValueError("Missing aft avionics face")
        ctr=rack.matrix_world@pt
        u=Vector((.422618,-s*.906308,0));n=Vector((-.906308,-s*.422618,0))
        outline=[(-21,-17),(19,-17),(22,-14),(22,15),(20,17),(-21,17),(-23,15),(-23,-15)]
        profile("Aft LRU cover | isolating edge",[[P(x,z,h) for x,z in outline] for h in (0,.29)],seal,bevel=.18)
        profile("Aft LRU cover | folded service flange",[[P(x*.98,z*.98,h) for x,z in outline] for h in (.25,.72)],olive,bevel=.23)
        # Stamped-out intake cassette occupies the upper part. A recessed dark
        # return is visible through each slot between the formed hood blades.
        shape=[(-17,-2),(14,-2),(16,0),(16,12),(-16,12),(-17,11)]
        profile("Aft cover | pressed grille bed",[[P(x,z,h) for x,z in shape] for h in (.72,.81)],seal,bevel=.12)
        for z in (1,4.6,8.2):
            sec=[[(x,z+1.68,.84),(x,z+1.30,1.26),(x,z+.35,1.49),(x,z-.31,1.47),(x,z-.38,1.28),(x,z+.84,.83)]
                 for x in (-15.8,-14,13.5,15.1)]
            profile("Aft cover | cooling louvre with closed ends",[[P(x,y,h) for x,y,h in r] for r in sec],alloy,bevel=.09)
        for x in (-19.1,18.4):
            for z in (-13.5,13.5):fastener(P(x,z,.72),n,.72)
        # Engraved module identifier on the replaceable cover.
        legend=bpy.data.curves.new("Service legend","FONT")
        legend.body="ENV   /   01" if s==1 else "NAV   /   02";legend.size=1.48
        label=bpy.data.objects.new("Aft cover | service marking",legend);ctx["hardware"].objects.link(label)
        from mathutils import Matrix
        e=u if u.cross(v).dot(n)>0 else -u
        basis=Matrix((e,v,n)).transposed().to_4x4();basis.translation=P(-6 if e==u else 6,-8,.735)
        label.matrix_world=basis;legend.materials.append(bpy.data.materials["E2 | warm ivory infill"])
    return lamps
