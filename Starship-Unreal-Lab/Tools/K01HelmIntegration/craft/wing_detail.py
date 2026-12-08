"""Serviceable rubbing strip on the power quadrant and tactile landing-gear selector.

Coordinates are in the existing two wing-deck frames in centimetres. Features share the
existing material library. Keeping the moving tyre parented to its wheel lets the source
be posed without leaving its tread on the fixed panel.
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"K01HelmClayOptions"))
from detail_measure import deck

GROUP = "R7 | Wing controls"


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("R7 wing fittings are already installed.")
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    left, right = deck(-1), deck(1)
    library=bpy.data.materials
    nickel=library["K01 quadrant | honed nickel guide bevel"]
    oxide=library["K01 quadrant | black oxide sleeve"]
    rubber=library["K01 quadrant | replaceable charcoal rubber"]
    edge=library["E2 | bead blasted alloy"]
    grip=library["Control finish | overmould with polished contact zones"]

    def point(frame,u,v,z):
        return frame[0]+np.array([u,v,z])@frame[1]

    def loft(name,frame,sections,materials,slots,angle,closed=False):
        """Loft real closed end faces on an open-ended strip; optionally loop the strip."""
        n=len(sections[0]); m=len(sections)
        verts=[point(frame,*p) for ring in sections for p in ring]
        faces=[];indices=[]
        for row in range(m if closed else m-1):
            after=(row+1)%m
            for j in range(n):
                k=(j+1)%n
                faces.append((row*n+j,after*n+j,after*n+k,row*n+k))
                indices.append(slots[j])
        if not closed:
            faces.extend((tuple(range(n)),tuple(reversed(range((m-1)*n,m*n)))))
            indices.extend((slots[0],slots[0]))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        for mat in materials:mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index",indices)
        editable=bmesh.new()
        editable.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(editable,faces=editable.faces)
        editable.to_mesh(mesh)
        editable.free()
        for face in mesh.polygons:face.use_smooth=True
        mesh.update()
        mesh.set_sharp_from_angle(angle=math.radians(angle))
        ob=bpy.data.objects.new("R7 wing | "+name,mesh)
        group.objects.link(ob)
        return ob

    # Measure the built casting surface, including its edge break; the pressed carrier
    # therefore lands on the sloping shoulder even at each taper. Only the central
    # rubber surface is proud. A thin, continuous nickel shoe remains visible below it.
    cast=bpy.data.objects["K01 port | single cast saddle with paired lever windows"]
    cast=cast.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=cast.matrix_world.inverted()
    def casting(u,v):
        start=inv@Vector(point(left,u,v,145))
        ray=inv.to_3x3()@Vector((0,0,-1))
        hit,p,_,_=cast.ray_cast(start,ray)
        if not hit:raise ValueError(f"Power quadrant cheek misses its casting at ({u}, {v}).")
        return (cast.matrix_world@p).z

    def smooth(t):
        t=np.clip(t,0.,1.)
        return t*t*(3-2*t)

    # Grip is inboard of both lever openings. Rolled ends lose both height and width.
    vs=np.linspace(-1.0,27.8,177)
    profile=[(-1,-.045),(-1,.055),(-.91,.12),(-.75,.14),(-.72,.23),(-.55,.36),
             (-.30,.48),(0,.52),(.30,.48),(.55,.36),(.72,.23),(.75,.14),
             (.91,.12),(1,.055),(1,-.045)]
    sections=[]
    for v in vs:
        t=min(smooth((v+1)/2.5),smooth((27.8-v)/3.0))
        u0=29.25+.27*math.sin((v+1)/28.8*math.pi)
        half=.62+1.04*t
        ring=[]
        for side,h in profile:
            u=u0+side*half
            # Six transverse finger cuts are moulded into the same cambered face.
            # Their crescent ends disappear into the rubber before reaching its metal shoe.
            cuts=sum(math.exp(-((v-c-.35*side**2)/.22)**2) for c in (5.3,8.1,10.9,13.7,16.5,19.3))
            relief=.14*cuts*max(0.,1-(abs(side)/.77)**2)**2
            rise=h if h<0 else h*(.22+.78*t)-relief
            ring.append((u,v,casting(u,v)+rise))
        sections.append(ring)
    ob=loft("replaceable inboard palm runner and rolled shoe",left,sections,[oxide,nickel,rubber],
            [0,1,1,0,2,2,2,2,2,2,0,1,1,0,0],39)
    ob["installed_on"]=cast.name

    # The existing lever casting already supplies a real machined opening. Two separate
    # replaceable liners turn down its walls. The soft lower lip has a free gap to
    # the steel shank throughout its fore/aft travel. End caps die before the two sockets.
    gear=bpy.data.objects["Gear selector | slotted casting"]
    for sign in (-1,1):
        sections=[]
        for v in np.linspace(16.60,27.40,45):
            t=min(smooth((v-16.60)/.82),smooth((27.40-v)/.82))
            path=[(.97+.11*(1-t),-.38),(.985+.11*(1-t),-.15),(1.08+.07*(1-t),-.015),
                  (1.16+.04*(1-t),.035),(1.31,.085),(1.43+.13*t,.105),(1.52+.30*t,.074),
                  (1.56+.35*t,.005),(1.55+.32*t,-.034),(1.25,-.04)]
            ring=[(-14+sign*u,v,121.59+dz*(.28+.72*t)) for u,dz in path]
            if sign<0:ring=ring[::-1]
            sections.append(ring)
        # Reverse per-edge seats along with the mirrored path.
        slots=[0,0,0,1,2,2,2,1,1,0]
        if sign<0:slots=[slots[(len(slots)-2-j)%len(slots)] for j in range(len(slots))]
        strip=loft(("inner" if sign<0 else "outer")+" sprung wiper and folded gear-gate retaining lip",
                   right,sections,[grip,oxide,edge],slots,40)
        strip["installed_on"]=gear.name
        strip["central_gap_cm"]=1.94

    # Moulded directional crown riding on the existing wheel. The sides retain the
    # exposed bearing and original hub. Broad breaks between traction lands carry
    # the pilot's fingertip without adding a sharp knurl to the rubber.
    wheel=bpy.data.objects["Gear selector | wheel profile and tyre"]
    sections=[]
    # The lower sector exposes the original tyre at the stem. Taper both ends of
    # the replaceable tread into that existing land before its metal entry.
    angle_start,angle_end=np.radians([-50.,205.])
    for a in np.linspace(angle_start,angle_end,225):
        land=min(smooth((a-angle_start)/.16),smooth((angle_end-a)/.16))
        ring=[]
        for w,base,amp in [(-.53,2.558,0),(-.53,2.61,.015),(-.46,2.66,.045),
                           (-.29,2.70,.105),(0,2.72,.155),(.29,2.70,.105),
                           (.46,2.66,.045),(.53,2.61,.015),(.53,2.558,0)]:
            lobe=(.5+.5*math.cos(18*a+1.9*(w/.53)**2))**1.45
            outer=base+amp*lobe
            radius=outer if base<2.58 else 2.574+(outer-2.574)*land
            ring.append((-14+w,24.2+radius*math.cos(a),127.15+radius*math.sin(a)))
        sections.append(ring)
    tyre=loft("replaceable selector tyre with finger lands",right,sections,[grip,oxide],
              [1,0,0,0,0,0,0,1,1],44)
    previous=tyre.matrix_world.copy()
    tyre.parent=wheel
    tyre.matrix_world=previous
    group["clearance"]="Gear throat width 1.94cm, stem <=1.41cm there. Power runner is outside the two lever liners."
    bpy.context.view_layer.update()
    return group
