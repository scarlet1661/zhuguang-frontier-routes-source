"""Removable interior retainers seated on the retained red K01 windscreen frame."""
import math
import bmesh
import bpy
from mathutils import Vector

TOP=Vector((799.018,0,243.964))
DOWN=Vector((907.623-799.018,0,152.067-243.964)).normalized()
SIDE=Vector((0,1,0))
INWARD=DOWN.cross(SIDE).normalized()*-1


def cast(frame,y,d):
    point = TOP+SIDE*y+DOWN*d
    inv=frame.matrix_world.inverted()
    hit,pos,normal,_=frame.ray_cast(inv@(point+INWARD*60),inv.to_3x3()@-INWARD)
    if hit:
        pos=frame.matrix_world@pos
        return pos,(pos-point).dot(INWARD)
    return None


MODULE="Cabin | lining, side services and window header"
FINISH=("Cabin | compressed shadow seal","Binnacle | field-grey stoved enamel",
        "Binnacle | dark microporous hard anodise","Binnacle | bead-blasted cut aluminium")


def retainer(frame,group,title,a,b,stud_count):
    """Bed and return the rail on the actual casting. Form each fixing *into* its face."""
    start,end=Vector(a),Vector(b)
    delta=end-start
    length=delta.length
    forward=delta.normalized()
    across=Vector((-forward.y,forward.x))
    verts,faces,slots=[],[],[]
    def spot(t,w,h):
        yz=start+forward*t+across*w
        hit=cast(frame,*yz)
        if not hit:
            raise ValueError(("Retainer left the original hull frame",title,t,w))
        return hit[0]+h*INWARD
    def add(t,w,h):
        i=len(verts)
        verts.append(spot(t,w,h))
        return i
    def poly(points,slot):
        faces.append(points)
        slots.append(slot)
    # A perimeter section with original casting -> compressed seal -> sheet-metal
    # foot -> rolled outer edge -> flat removable face. Across the crown the
    # carpet of dark strips now separates into true corner/centre service lengths.
    half=1.56
    section=[(-half,1.25),(-1.87,1.10),(-2.14,.76),(-2.14,.37),
             (-2.42,.33),(-2.47,.16),(-2.38,.014),
             (0,.014),(2.38,.014),(2.47,.16),(2.42,.33),(2.14,.37),
             (2.14,.76),(1.87,1.10),(half,1.25)]
    mat=[1,1,2,1,0,0,0,0,0,0,0,2,1,1]
    centers=[length*(i+.5)/stud_count for i in range(stud_count)]
    stops={0.,length,*[length*i/math.ceil(length/3) for i in range(1,math.ceil(length/3))]}
    for c in centers:
        stops={s for s in stops if abs(s-c)>1.15}
        stops.update((c-1.1,c+1.1))
    stops=sorted(stops)
    strips=[[add(t,w,h) for w,h in section] for t in stops]
    poly(strips[0][::-1],2)
    poly(strips[-1],2)
    for i,(l,r) in enumerate(zip(strips,strips[1:])):
        for j,m in enumerate(mat):
            poly([l[j],l[j+1],r[j+1],r[j]],m)
        s,e=stops[i:i+2]
        center=next((c for c in centers if abs(s-(c-1.1))<1e-5),None)
        if center is None:
            poly([l[0],r[0],r[-1],l[-1]],1)
            continue
        # Square-to-circle transition, stepped seat, retained slotted drive.
        # The same surface topology goes down into the slot; no coplanar decals.
        prev=None
        n=48
        corners=[r[-1],l[-1],l[0],r[0]]
        for radius,height,slot,size_y in ((.73,1.25,1,1.),(.65,1.15,2,1.),(.57,1.18,3,1.),
                                          (.53,1.31,3,1.),(.42,1.33,2,1.),(.37,1.33,2,.25),
                                          (.33,1.18,2,.23)):
            ring=[]
            for j in range(n):
                ang=math.pi/4+j*math.tau/n
                ring.append(add(center+radius*math.cos(ang),radius*math.sin(ang)*size_y,height))
            if prev is None:
                for k in range(4):
                    poly([corners[k],corners[(k+1)%4],
                          *[ring[j%n] for j in range((k+1)*12,k*12-1,-1)]],1)
            else:
                for j in range(n):
                    k=(j+1)%n
                    poly([prev[j],prev[k],ring[k],ring[j]],slot)
            prev=ring
        poly(prev,2)
    name="R24 windscreen | "+title
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for key in FINISH:
        mesh.materials.append(bpy.data.materials[key])
    mesh.polygons.foreach_set("material_index",slots)
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if any(not e.is_manifold for e in bm.edges):
            raise ValueError(("Open weatherstrip",name))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    return dict(object=name,action="add",module=MODULE)


def build():
    frame=bpy.data.objects["part_01838"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    group=bpy.data.collections.new("R24 | Interior windscreen clamp")
    bpy.context.scene.collection.children.link(group)
    rows=[]
    # Stop each clamp before the existing bow/header feet. All sections are on
    # the opaque casting outside the glazed aperture; no pane, pillar or light moves.
    for i,(a,b) in enumerate(((-177,-91),(-78,79),(94,178))):
        rows.append(retainer(frame,group,"crown rail "+str(i+1),(a,-5.1),(b,-5.1),max(2,round((b-a)/39))))
    for label,side in (("port",1),("starboard",-1)):
        def edge(d):
            return (side*((188.7 if side>0 else 187.6)-.114*d),d)
        rows.append(retainer(frame,group,label+" upper jamb",edge(3.0),edge(68.0),2))
        rows.append(retainer(frame,group,label+" lower jamb",edge(68.6),edge(130.0),2))
    return rows
