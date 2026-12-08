"""Compress the two original brow ends into their different cast landing faces."""
import bpy
from mathutils import Vector


def face(o,start,d):
    m=o.matrix_world
    inv=m.inverted()
    ok,p,_,_=o.ray_cast(inv@Vector(start),inv.to_3x3()@Vector(d))
    if not ok:raise ValueError((o.name,start))
    return m@p


# Section around the mould, starting at the upper undercut of the original
# pinned welt and walking over its outside radius and back around the foot.
PROFILE=((.72,.91),(.14,1.),(-.30,.98),(-.60,.86),(-.86,.66),(-.97,.42),
         (-1.,.24),(-.97,.11),(-.83,.032),(-.52,0.),(.02,0.),(.48,.006),
         (.78,.045),(.95,.18),(1.,.47))


def attach(obj,casting,sign):
    verts=obj.data.vertices
    assert len(verts)==90
    root=[v.co.copy() for v in list(verts)[:15]]
    a=min(p.x for p in root);b=max(p.x for p in root)
    center=(a+b)*.5
    span=(b-a)*.5
    yc=sum(p.y for p in root)/15
    if sign>0:
        # This casting presents a horizontal top. Round the end in plan while
        # landing the broad elastomer sole fully on that top, like a moulded
        # finisher. It should not dive diagonally through the white enamel.
        rows=((.13,.99,1.35,.65),(.34,.95,1.23,1.),(.57,.88,1.04,1.),
              (.78,.72,.82,1.),(.89,.50,.59,1.))
        for r,(advance,width,h,weight) in enumerate(rows,1):
            for j,(u,v) in enumerate(PROFILE):
                p=root[j]
                x=center+.028*r+u*span*width
                # The distal face itself follows a rounded nose, instead of
                # leaving a cut-off polygon with a point at either side.
                y=yc+advance+(.036*r)*(1.-u*u)+.038*v
                foot=face(casting,(x,y,160),(0,0,-1)).z-.023
                z=foot+h*v
                candidate=Vector((x,y,z))
                verts[r*15+j].co=p.lerp(candidate,weight) if weight<1 else candidate
    else:
        # The berth cheek instead presents a vertical face. Measure its real
        # inside wall for each vertex rather than pulling the boot up through
        # the casting's horizontal crown.
        zm=sum(p.z for p in root)/15
        zh=(max(p.z for p in root)-min(p.z for p in root))*.5
        for r,(progress,width,ht,weight) in enumerate(((.23,1.,1.,.32),(.5,.97,.99,.62),
                (.73,.9,.94,.90),(.91,.83,.86,1.),(1.,.80,.82,1.)),1):
            for j,(u,v) in enumerate(PROFILE):
                p=root[j]
                x=center+u*span*width+.035*r
                z=zm+(v-.5)*2*zh*ht-.15*progress
                wall=face(casting,(x,-78,z),(0,-1,0)).y-.027
                y=yc+(wall-yc)*progress
                candidate=Vector((x,y,z))
                verts[r*15+j].co=p.lerp(candidate,weight) if weight<1 else candidate
    obj.data.update()


def apply():
    edited=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for sign,suffix in ((1,''),(-1,'.001')):
        name='Binnacle | moulded brow end return'+suffix
        steel=bpy.data.objects['K01 selector | instrument cluster curved end casting'+suffix].evaluated_get(graph)
        attach(bpy.data.objects[name],steel,sign)
        edited.append(name)
    bpy.context.view_layer.update()
    return edited
