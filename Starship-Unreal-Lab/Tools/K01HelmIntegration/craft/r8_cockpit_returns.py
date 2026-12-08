"""R8 formed cockpit liners, instrument service saddles and heel-deck transition (ship cm)."""
import json
import math
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Vector

M = bpy.data.materials
ENAMEL = "Binnacle | field-grey stoved enamel"
PRIMER = "Cabin | dark olive service panel"
RUBBER = "E2 | nitrile seals"
ALLOY = "Cabin | charcoal anodised rail"
WEAR = "Field | directionally brushed clip steel"
GRIP = "Coaming finish | low sheen black stipple"
measurements = []


class Assembly:
    prefix = "R8 | "

    def __init__(self, label):
        self.collection = bpy.data.collections.new(self.prefix + label)
        bpy.context.scene.collection.children.link(self.collection)

    def loft(self, name, rings, mats, slots=None, close=False, caps=True, radius=0):
        n = len(rings[0])
        m = len(rings)
        verts = [tuple(p) for ring in rings for p in ring]
        faces, indices = [], []
        for j in range(m if close else m-1):
            k = (j+1) % m
            for i in range(n):
                faces.append((j*n+i,j*n+(i+1)%n,k*n+(i+1)%n,k*n+i))
                indices.append(slots[j] if slots else 0)
        if caps and not close:
            faces += [tuple(reversed(range(n))),tuple(range((m-1)*n,m*n))]
            indices.extend((0,0))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        for material in mats:
            mesh.materials.append(M[material])
        mesh.polygons.foreach_set("material_index",indices)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(self.prefix+name,mesh)
        self.collection.objects.link(obj)
        mesh.set_sharp_from_angle(angle=math.radians(40))
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        if radius:
            fillet = obj.modifiers.new("Rolled edge radius","BEVEL")
            fillet.width = radius
            fillet.segments = 3
            normals = obj.modifiers.new("Flat mounting lands","WEIGHTED_NORMAL")
            normals.keep_sharp = True
        return obj


def perimeter(cx,cy,w,h,r,samples=8):
    r = min(r, w*.49, h*.49)
    return [(cx+sx*(w*.5-r)+r*math.cos(a),cy+sy*(h*.5-r)+r*math.sin(a))
            for sx,sy,angle in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270))
            for a in [math.radians(angle+90*i/samples) for i in range(samples+1)]]


def ring_on(place,cx,cy,w,h,r,d):
    return [place(a,b,d) for a,b in perimeter(cx,cy,w,h,r)]


def retainer(group,name,place,x,y,d,rad=.82):
    # Recess goes through the rolled rim into the dark blind tool socket.
    rings=[]
    for size,depth,sides in ((rad,.0,48),(rad,.075,48),(rad*.78,.185,48),
                             (rad*.36,.185,6),(rad*.31,-.16,6)):
        row=[]
        for i in range(48):
            a,b = divmod(i*sides,48)
            t=b/48
            aa,bb=math.tau*a/sides,math.tau*(a+1)/sides
            row.append(place(x+size*((1-t)*math.cos(aa)+t*math.cos(bb)),
                             y+size*((1-t)*math.sin(aa)+t*math.sin(bb)),d+depth))
        rings.append(row)
    group.loft(name,rings,[ALLOY,WEAR,RUBBER],[0,1,0,2],caps=False)


def wings():
    group=Assembly("Wing knee returns")
    trim=Assembly("Wing deck and floor sills")
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=rack.matrix_world.inverted()
    c,s=math.cos(math.radians(25)),math.sin(math.radians(25))
    for side,label in [(1,"port"),(-1,"starboard")]:
        origin=Vector((749,side*95,0))
        inner=Vector((s,-side*c,0)); fore=Vector((c,side*s,0))
        def point(u,v,z):
            return origin+inner*u+fore*v+Vector((0,0,z))
        def face(v,z):
            start=inv@point(45,v,z)
            ok,p,_,_=rack.ray_cast(start,(inv.to_3x3()@-inner).normalized())
            if not ok: raise ValueError(f"Missing K01 sidewall {label} {v} {z}")
            return ((rack.matrix_world@p)-origin).dot(inner)
        # Both the outer blank and the vent rebate terminate on the as-installed cabinet.
        # Sample the blank skin below the grille. The old through slots must stay open.
        def wall(v,z,h):
            return point(face(v,49)+h,v,z)
        for v in (-23,0,42,48):
            measurements.append([label,"cabinet inner land",v,49,round(face(v,49),3)])
        outer=(12.1,74.,70.,58.,3.1)
        opening=(12.,75.2,62.5,42.9,1.8)
        def shape(spec,d):
            return ring_on(wall,*spec,d)
        outer_face=(12.1,74.,69.1,57.1,2.8)
        group.loft(label+" drawn knee surround, open over the original filter",
                   [shape(outer,-.13),shape(outer,.28),shape(outer_face,.81),
                    shape((12.,75.2,64.8,45.5,2.4),.81),shape(opening,1.22),
                    shape((12.,75.2,62.1,42.5,1.7),.69)],
                   [RUBBER,PRIMER,ENAMEL,ALLOY],[0,1,2,1,3],caps=False)
        # Two sliding tongues index the cover. Upper edge tucks below the tabletop skirt,
        # bottom returns around the raised sole, matching its curvature at every station.
        for v in (-20,44):
            for z in (49,99):
                retainer(group,label+" knee panel captive screw",wall,v,z,.81,.68)
        for z,width,relief in [(46.4,1.7,.42),(101.2,1.15,.22)]:
            rows=[]
            for j in range(49):
                t=j/48;v=-18.+61*t
                f=min(1.,.08+t*12,.08+(1-t)*12)
                rows.append([wall(v,z+b*width*f,.74+h*f) for b,h in
                             ((-.51,-.09),(-.50,.03),(-.32,relief*.85),(-.16,relief),
                              (.18,relief),(.4,relief*.54),(.52,-.03),(.50,-.1))])
            group.loft(label+" stamped strengthening bead",rows,[ENAMEL])
        for z,name,profile in [
            (103.1,"cabinet rim, deck to inner wall",
             [(-.11,-.11),(.05,-.10),(1.35,.4),(1.85,.75),(1.86,3.4),
              (1.51,4.4),(.84,4.85),(-.05,4.8),(-.12,4.5),(.94,3.8),(1.06,3.25),(1.05,1.1),(-.12,.28)]),
            (41.8,"rolled skirting, cabinet to floor shoe",
             [(-.3,-3.55),(1.15,-3.48),(1.98,-2.8),(2.2,-1.6),(2.0,.1),
              (1.44,.94),(.37,1.25),(-.24,1.08),(-.25,.65),(.78,.42),(1.25,-.4),
              (1.23,-2.),(.7,-2.52),(-.3,-2.55)])]:
            rows=[]
            for j in range(75):
                v=-23+151*j/74
                u=face(v,49) if z>100 else face(v,42)
                t=min(1,.12+(v+23)/3,.12+(128-v)/4)
                rows.append([point(u+du*t,v,z+dz*t) for du,dz in profile])
            trim.loft(label+" "+name,rows,[ALLOY if z>100 else ENAMEL],radius=.09)
        # Form the toe sweep around the aft corner of each console. It sits on the original
        # kick extrusion, with a broad chamfer below normal eye level and no step in the aisle.
        v0=-21
        o=face(v0,49)
        for z in (53.0,92.4):
            rows=[[point(o+dz,v0+dv,z+offset) for dz,dv in
                   ((-.14,-1.15),(.54,-1.15),(1.01,-.64),(1.02,.27),(.30,.85),(-.14,.85))]
                  for offset in (-1.1,1.1)]
            group.loft(label+" keeper behind filter surround",rows,[WEAR],radius=.13)
        # The outer rim of the pedal tub and the rising bottom of the console leave
        # an exposed wedge of white hull. Sheet metal runs from the actual cabinet
        # to the side of the pedal tub. The pilot's floor and original heel plates
        # remain above the low edge and the seat rails end before this pressing.
        shield=trim
        def ramp(x,f,d):
            # Intersect the as-installed cabinet toe at this longitudinal station.
            v=(x-749-s*32.)/c
            for _ in range(3):
                u=face(v,42)
                v=(x-749-s*u)/c
            ledge=point(u,v,42)
            y=49.05+(abs(ledge.y)-49.05)*f
            z=36.2+4.8*f*f
            return Vector((x,side*y,z+d))
        rows=[]
        for j in range(69):
            x=774.4+j
            profile=[(-.014,-1.7),(-.014,-.45),(0,.07),(.04,.27),(.1,.24),
                     (.14,.05),(.45,.03),(.74,.02),(.88,.06),(.94,.37),
                     (.975,.66),(1.004,.65),(1.004,-.30),(.94,-.34),(.91,-.72),
                     (.4,-.77),(.023,-.74),(.009,-1.68)]
            rows.append([ramp(x,f,d) for f,d in profile])
        shield.loft(label+" kick panel turned from side cabinet into pedal tub",rows,[PRIMER],radius=.06)
        def cover(x,y,d):
            # Millimetre-scale gap and a dark gasket around a replaceable tread.
            return ramp(x,y/100,d)
        rings=[ring_on(cover,806.5,49.5,53.8,68,5.2,-.03),
               ring_on(cover,806.5,49.5,53.8,68,5.2,.16),
               ring_on(cover,806.5,49.5,52.9,66.3,4.9,.35)]
        shield.loft(label+" moulded nonslip shoe scuff insert",rings,[RUBBER,GRIP],[0,1])
        for station in (784.2,829.0):
            for fraction in (24,74):
                retainer(shield,label+" removable kick insert retainer",cover,station,fraction,.34,.66)
        for i in range(5):
            mid=790.1+7.8*i
            rows=[]
            for j in range(17):
                t=j/16
                f=.28+.41*t
                width=min(1,.19+t*7,.19+(1-t)*7)
                rows.append([ramp(mid+.68*t+jx*width,f,.31+dh*width)
                             for jx,dh in ((-.58,0),(-.50,.09),(-.29,.20),(.20,.21),(.50,.11),(.59,0))])
            shield.loft(label+" moulded transverse boot land",rows,[GRIP])
    return group


def instrument_joints():
    group=Assembly("Binnacle and windshield saddles")
    brow=bpy.data.objects["R7 brow | moulded anti-glare sleeve and skived return"]
    centre=bpy.data.objects["Instrument joint | removable demist shelf 2"]
    graph=bpy.context.evaluated_depsgraph_get()
    def height(obj,x,y):
        inv=obj.matrix_world.inverted()
        hit,p,_,_=obj.ray_cast(inv@Vector((x,y,170)),inv.to_3x3()@Vector((0,0,-1)))
        return (obj.matrix_world@p).z if hit else None
    brow,centre=brow.evaluated_get(graph),centre.evaluated_get(graph)
    # Capture the actual cut line at each station. The cowl narrows toward the wing;
    # a constant-X strip over it would hang in the gap at its outboard end.
    rows=[]
    for j in range(165):
        y=-33.5+110*j/164
        lo,hi=878.,889.
        for _ in range(15):
            mid=(lo+hi)/2
            if height(brow,mid,y) is None:hi=mid
            else:lo=mid
        front=lo-.60
        z1=height(brow,front,y)
        end=893.8-1.3*(abs((y-20)/59)**2)
        z2=height(centre,end,y)
        if z1 is None or z2 is None:raise ValueError(("Brow to demist overlap",y,front,end))
        def at(t,lift):
            return (front+(end-front)*t,y,z1+(z2-z1)*t+lift)
        rows.append([at(t,lift) for t,lift in [(0,-.10),(0,.05),(.075,.13),
                    (.14,.18),(.21,.15),(.30,.05),(.67,.045),(.72,.13),(.80,.19),(.88,.16),
                    (.96,.085),(1,-.03),(1,-.21),(.79,-.17),(.22,-.25),(0,-.19)]])
        if j in (0,41,82,123,164):measurements.append(["brow to sill",round(y,2),round(front,2),round(z1,3),round(z2,3)])
    group.loft("continuous flexible expansion boot beneath instrument brow",rows,[RUBBER])
    # Split clamp shoes seat on the far lip, so the shield can move in its rubber rebate.
    for y in (-30.,4.5,41.,72.):
        def bearing(x,b,d):
            z=height(centre,x,b)
            if z is None:raise ValueError("Clamp outside the centre shelf")
            return Vector((x,b,z+d))
        group.loft("rolled windshield-side hold-down tab",
                   [ring_on(bearing,895.4,y,6.3,3.1,.85,-.08),
                    ring_on(bearing,895.4,y,6.28,3.08,.85,.12),
                    ring_on(bearing,895.4,y,5.91,2.75,.72,.26)],
                   [ALLOY,PRIMER],[0,1])
        retainer(group,"captive demist-boot retainer",bearing,896.65,y,.26,.66)
    for sign,label in ((1,"port"),(-1,"starboard")):
        # Lower flange follows the existing outrigger. Upper webs stop below the demister
        # shelf. Both faces of the open hand hole are rolled into the pressed sheet.
        def joint(y,h,proud):
            t=(y-78.7)/50.
            return Vector((873-10.6*t+.104*h-proud,sign*y,94.5+22*t+h))
        outer=(103.3,8.0,45.7,17.6,3.6)
        through=(102.6,7.9,27.4,7.2,3.45)
        rows=[ring_on(joint,*outer,-.20),ring_on(joint,*outer,.30),
              ring_on(joint,103.3,8.,44.2,16.1,3.2,.78),
              ring_on(joint,102.6,7.9,29.0,8.8,4.25,.78),
              ring_on(joint,*through,-.16),ring_on(joint,102.6,7.9,27.18,6.98,3.35,-1.00)]
        group.loft(label+" formed service saddle and rolled cable window",rows,[PRIMER,ENAMEL,ALLOY],[1,1,0,1,2],caps=False)
        for y in (85.,121.2):
            retainer(group,label+" saddle fastener",joint,y,7.2,.77,1.04)
        # Outboard demister panels are removable; a rolled cross-section beds the outer
        # shoulders against the casting without running a shiny strip across the windscreen.
        shelf=bpy.data.objects["Instrument joint | removable demist shelf "+("3" if sign==1 else "1")].evaluated_get(bpy.context.evaluated_depsgraph_get())
        inv=shelf.matrix_world.inverted()
        def on_shelf(x,y,proud):
            ok,p,_,_=shelf.ray_cast(inv@Vector((x,sign*y,177)),inv.to_3x3()@Vector((0,0,-1)))
            if not ok:raise ValueError(f"Missing demist panel {label}, {x}, {y}")
            return shelf.matrix_world@p+Vector((0,0,proud))
        # The block lands left/right of the demist mouth, keeping its entire grille clear.
        for i,y in enumerate((111.2,158.5)):
            x=891.8 if i==0 else 888.
            for j in range(2):
                cx=x+7.0*j
                rings=[ring_on(on_shelf,cx,y,5.8,2.45,.85,-.07),
                       ring_on(on_shelf,cx,y,5.7,2.35,.80,.17),
                       ring_on(on_shelf,cx,y,5.25,1.95,.68,.28)]
                group.loft(label+" demister clamp sole",rings,[ALLOY,PRIMER],[0,1],radius=.04)
                retainer(group,label+" demister quarter-turn",on_shelf,cx,y,.28,.72)
            measurements.append([label,"demister clamp bedding",x,y,round(on_shelf(x,y,0).z,3)])


def pedal_deck():
    group=Assembly("Pedal deck sill")
    # Only the centre land between the two retained heel runners is occupied.
    # Old longitudinal heel slides remain open. The outboard spill edges sit behind
    # the rounded edge of the existing non-slip platform, about 37.4 cm above datum.
    def top(x,y,h):return Vector((x,y,37.40+h))
    for y in (-1,1):
        rows=[]
        for j in range(63):
            t=j/62; x=777+60*t
            ease=min(1,.12+t*12,.12+(1-t)*12)
            rows.append([top(x,y*(3.7+w*ease),-.075+h*ease) for w,h in
                         ((-.58,0),(-.55,.12),(-.39,.34),(-.2,.39),(.11,.39),(.36,.28),(.57,.04),(.59,0))])
        group.loft("centre nonskid insert swaged side rail",rows,[ALLOY])
    # Thin bonded wear strips around the leading outboard corners; the metal turns
    # over the real platform edge and under the tray, rather than ending in mid-air.
    for sign in (-1,1):
        rows=[]
        for j in range(51):
            t=j/50; y=sign*(6+37*t)
            rows.append([(773.12+dx,y,37.36+dz) for dx,dz in
                         ((2.70,-.08),(2.60,.15),(1.45,.24),(.64,.22),(.24,.04),
                          (-.05,-.22),(-.06,-.86),(.0,-1.36),(.29,-1.48),(.35,-.58),
                          (.51,-.26),(1.1,-.07))])
        group.loft("radiused front lip, heel tray",rows,[WEAR],radius=.035)
    for x in (780.1,834.0):
        retainer(group,"flush stud between heel runners",top,x,0,.14,.82)


def build():
    wings()
    instrument_joints()
    pedal_deck()
