"""R10 replacement for the retained 72-triangle Kestrel padded grab at part_01200.
Hull authoring cm. Assembly must suppress the original visual actor only.
"""
import math

import bpy
import bmesh
from mathutils import Vector

GROUP="R10 | Entry wall handhold"
OLD_ACTOR="part_01200"


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("R10 entry handhold already present")
    group=bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    mats=bpy.data.materials
    paint=mats["Cabin | warm grey glass-reinforced trim"]
    metal=mats["Cabin | charcoal anodised rail"]
    rubber=mats["K01 seat service | neck bushes and edge welt"]
    graphite=mats["K01 seat service | stamped graphite back pan"]
    gasket=mats["Cabin | compressed shadow seal"]

    def sweep(name,rings,materials,row_ids,loop_ids=None):
        sides=len(rings[0])
        count=len(rings)
        faces=[];slots=[]
        for i in range(count-1):
            for j in range(sides):
                jj=(j+1)%sides
                faces.append((i*sides+j,i*sides+jj,(i+1)*sides+jj,(i+1)*sides+j))
                slots.append(loop_ids[j] if loop_ids else row_ids[i])
        faces.extend((tuple(reversed(range(sides))),tuple(range((count-1)*sides,count*sides))))
        slots.extend((row_ids[0],row_ids[-1]))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([p for ring in rings for p in ring],[],faces)
        for mat in materials:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',slots)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for p in mesh.polygons:
            p.use_smooth=(len(p.vertices)==4)
            k=max(range(3),key=lambda j:abs(p.normal[j]))
            a,b=((1,2),(0,2),(0,1))[k]
            for li in p.loop_indices:
                co=mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv=(co[a]/10,co[b]/10)
        mesh.set_sharp_from_angle(angle=math.radians(45))
        obj=bpy.data.objects.new(name,mesh); group.objects.link(obj)
        return obj

    dg=bpy.context.evaluated_depsgraph_get()
    def original_surface(x,z):
        hits=[]
        # The lower flange lands on the original pierced wall; the upper
        # one beds on its sloping cove. Cast around the flange, not at the centre only.
        for name in ("Sidewall | pierced continuous inner web.001","Hull lining | CockpitWallReturnLeft"):
            ob=bpy.data.objects[name].evaluated_get(dg)
            m=ob.matrix_world;inv=m.inverted()
            hit,p,_,_=ob.ray_cast(inv@Vector((x,175,z)),inv.to_3x3()@Vector((0,1,0)))
            if hit:hits.append((m@p).y)
        if not hits:raise ValueError(f"No original wall at {x}, {z}")
        return min(hits)
    x=560.0
    # Lower flange stays below the folio. Upper flange stays below the
    # original lamp channel. Each stepped section lands on the actual wall.
    zbase,ztop=131.20,196.65
    for face,z in (("lower",zbase),("upper",ztop)):
        sections=((4.46,3.24,-.10),(4.54,3.29,.075),(4.47,3.26,.18),
                  (4.29,3.09,.25),(4.06,2.91,.36),(3.76,2.65,.65),
                  (3.42,2.46,.89),(2.90,2.22,1.0),(2.23,1.79,1.05))
        rings=[]
        for ex,ez,d in sections:
            ring=[]
            for q in range(64):
                a=q*math.tau/64;u=x+ex*math.cos(a);v=z+ez*math.sin(a)
                ring.append((u,original_surface(u,v)-d,v))
            rings.append(ring)
        sweep(face+" grip | formed saddle and bonded isolator",rings,
              (paint,metal,gasket),(2,2,2,0,0,0,0,1))

    def point(y,z):return Vector((y,z))
    lo=original_surface(x,zbase)-.75
    hi=original_surface(x,ztop)-.75
    grip_y=206.80
    # Straight ends enter their cast saddles; cubic elbows approach the grip
    # with a vertical tangent. The rubber and collars share real vertices.
    segments=[
        (point(lo,zbase),point(lo-3.52,zbase),point(grip_y,136.50),point(grip_y,144.3)),
        (point(grip_y,144.3),point(grip_y,158.0),point(grip_y,175.3),point(grip_y,184.00)),
        (point(grip_y,184),point(grip_y,189.20),point(hi-4.5,195.54),point(hi,ztop))]
    rings=[]; ids=[]
    for part,(a,b,c,d) in enumerate(segments):
        if part==1:
            ts=sorted(set([i/65 for i in range(66)]+[.015,.022,.029,.038,.047,.055,.082,.10,
                  .90,.918,.945,.953,.962,.971,.978,.985]))
        else:ts=[i/39 for i in range(40)]
        for i,t in enumerate(ts):
            if part and i==0:continue
            u=1-t
            p=a*u**3+3*b*u*u*t+3*c*u*t*t+d*t**3
            tan=(3*(b-a)*u*u+6*(c-b)*u*t+3*(d-c)*t*t).normalized()
            normal=Vector((-tan.y,tan.x))
            edge=min(t,1-t)
            rx,rz,mat=1.58,1.37,1
            if part==1:
                # The metallic collar steps down into a small rebated rubber
                # edge. The center is hand-sized and gently oval, not a pipe.
                if edge<.029:
                    h=math.sin(math.pi*edge/.029)
                    rx+=h*.16;rz+=h*.14
                elif edge<.047:
                    rx,rz,mat=1.60,1.40,2
                else:
                    gain=min(1,(edge-.047)/.06)
                    rx,rz,mat=1.65+.39*gain,1.42+.23*gain,0
            ring=[]
            for q in range(48):
                aa=math.tau*q/48
                # Shallow axial grip flutes stop before the collar at either end.
                grip= (max(0,min(1,(edge-.11)/.05)) if part==1 else 0)
                profile=1-.024*grip*(.5+.5*math.cos(8*aa))**2
                y,z=p+normal*(rz*profile*math.sin(aa))
                ring.append((x+rx*profile*math.cos(aa),y,z))
            if rings:ids.append(mat)
            rings.append(ring)
    sweep("Entry | elbowed grab, ferrules and padded continuous hand area",
          rings,(rubber,graphite,metal),ids)
    return group
