"""Fit the six original acoustic inserts and their continuous wear rails to the bent side consoles."""
from bisect import bisect_right
from math import cos, pi
import bpy
import bmesh
from mathutils import Vector

RAIL=((682,104),(724,111),(782,118.5),(825,127),(867,133),(895,137))


def rail_height(x):
    i=max(0,min(len(RAIL)-2,bisect_right([p[0] for p in RAIL],x)-1))
    x0,z0=RAIL[i]; x1,z1=RAIL[i+1]
    return z0+(z1-z0)*(x-x0)/(x1-x0)


def refit(obj,sections,side):
    verts=[]; faces=[]; n=len(sections[0]); inv=obj.matrix_world.inverted()
    for row in sections:
        verts.extend(tuple(inv@Vector(point)) for point in row)
    for i in range(len(sections)-1):
        for j in range(n):
            k=(j+1)%n
            faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    faces.extend((tuple(range(n-1,-1,-1)),tuple(range(len(verts)-n,len(verts)))))
    mesh=bpy.data.meshes.new(obj.name+" | pressed to side skin")
    for mat in obj.data.materials:mesh.materials.append(mat)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    uv=mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        for li in face.loop_indices:
            point=obj.matrix_world@mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv=(point.x/18.,point.z/18.)
    for m in list(obj.modifiers):obj.modifiers.remove(m)
    old=obj.data;obj.data=mesh
    if old.users==0:bpy.data.meshes.remove(old)
    bevel=obj.modifiers.new("Pressed edge break", "BEVEL")
    bevel.width=.09; bevel.segments=3;bevel.affect="EDGES"
    bevel.limit_method="ANGLE";bevel.angle_limit=.24
    normals=obj.modifiers.new("Rolled surface normals","WEIGHTED_NORMAL")
    normals.keep_sharp=True


def apply():
    graph=bpy.context.evaluated_depsgraph_get()
    changes=[]
    for s in (-1,1):
        skin=bpy.data.objects["Side console | formed cabin return"+(".001" if s==1 else "")].evaluated_get(graph)
        mat=skin.matrix_world;inv=mat.inverted()
        def point(x,z,proud):
            hit,p,_,_=skin.ray_cast(inv@Vector((x,s*110,z)),inv.to_3x3()@Vector((0,s,0)))
            if not hit:raise ValueError(("No support under acoustic lining",s,x,z))
            return x,(mat@p).y-s*proud,z
        for i,center in enumerate((716,769,822)):
            suffix=i+(3 if s==1 else 0)
            name="Sidewall | inset acoustic lining"+((".%03d"%suffix) if suffix else "")
            lo,hi=center-24.5,center+24.5
            xs=sorted(set([lo,lo+.22,lo+.63,lo+1.15,hi-1.15,hi-.63,hi-.22,hi]
                          +[lo+j*2.4 for j in range(1,21) if lo+j*2.4<hi]
                          +[x for x in (724,782,790,825) if lo<x<hi]))
            sections=[]
            for x in xs:
                edge=max(0.,1-min(x-lo,hi-x)/1.15)
                roundoff=edge*edge*.90
                bottom=50.+roundoff
                top=min(104.,rail_height(x)-15.-.88)-roundoff
                mid=rail_height(x)-30.
                # The visible felt rolls into a low-backed channel that the hard
                # wear strip passes through. No rail cuts across a flat cushion.
                face=1.42-roundoff
                section=((bottom+.3,-.03),(bottom,.23),(bottom+.22,.56),
                        (bottom+.79,face),(mid-2.35,face),(mid-2.03,face-.18),
                        (mid-1.71,.26),(mid-1.48,.18),(mid+1.48,.18),(mid+1.71,.26),
                        (mid+2.03,face-.18),(mid+2.35,face),(top-.70,face),
                        (top-.23,.56),(top,.23),(top-.3,-.03))
                sections.append([point(x,z,depth) for z,depth in section])
            refit(bpy.data.objects[name],sections,s);changes.append(name)
        for i,((begin,_),(end,_)) in enumerate(zip(RAIL,RAIL[1:])):
            suffix=i+(5 if s==1 else 0)
            name="Sidewall | kick strip"+((".%03d"%suffix) if suffix else "")
            # Each joint lands in the same plane as both ends beside it.
            # Metal folds back to the skin when it leaves the first or last pad.
            xs=sorted(set([begin+(0.10 if i else .25),end-(.10 if i<4 else .25)]
                          +[begin+j*2.6 for j in range(1,30) if begin+.25<begin+j*2.6<end-.25]
                          +[x for x in (724,790,858) if begin+.25<x<end-.25]))
            sections=[]
            for x in xs:
                mid=rail_height(x)-30.
                def covered_depth(x):
                    d=max(min(x-(c-24.5),(c+24.5)-x) for c in (716,769,822))
                    return max(-.035,min(.19,.19*d/.32))
                rear=covered_depth(x)
                profile=((-1.24,rear),(-1.35,.37),(-1.24,1.16),(-.92,1.48),
                         (.92,1.48),(1.24,1.16),(1.35,.37),(1.24,rear))
                sections.append([point(x,mid+dz,h) for dz,h in profile])
            refit(bpy.data.objects[name],sections,s);changes.append(name)
    return changes

