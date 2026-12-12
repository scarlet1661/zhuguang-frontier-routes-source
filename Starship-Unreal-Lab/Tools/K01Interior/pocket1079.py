"""Cut the existing inner jamb, wall backing and returns to the actual sliding envelope."""
import bpy,bmesh
from mathutils import Matrix
from hab1072 import measure
from leaf1079_body import graph,inspect

def cutter():
    b=bmesh.new()
    bmesh.ops.create_cube(b,size=2.0)
    # All exterior hardware included, the shallow inside wiper is forward of the glazing.
    for v in b.verts:
        x,y,z=v.co
        v.co=(185.55*x,-335.5+y*12.15,137+137.45*z)
    data=bpy.data.meshes.new('envelope')
    b.to_mesh(data);b.free()
    tool=bpy.data.objects.new('sheet travel',data)
    bpy.context.scene.collection.objects.link(tool)
    return tool

def notch(old,name,tool,n):
    b=graph(old)
    b.transform(old.matrix_world)
    solid=n not in (1126,1127,1128,2239)
    if solid:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00015)
        bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
        raw=inspect(b)
        assert not raw[2] and raw[3]>0,(n,raw)
    else:
        raw=inspect(b)
        if n==2239:
            # Keep the original UVs and all distant edges. Trim just the starboard area
            # between X=112 and the closed end of each pocket, including the roof fillet.
            for sign in (-1,1):
                planes=[f for f in b.faces if all(v.co.y < -271 and v.co.x*sign>=111.99 for v in f.verts)]
                assert planes
                verts={v for f in planes for v in f.verts}
                edges={e for f in planes for e in f.edges}
                bmesh.ops.bisect_plane(b,geom=list(verts)+list(edges)+planes,
                                        plane_co=(sign*185.55,0,0),plane_no=(sign,0,0))
                inside=[f for f in b.faces if all(v.co.y < -271 and 111.99<=v.co.x*sign<=185.551 for v in f.verts)]
                assert inside
                bmesh.ops.delete(b,geom=inside,context='FACES')
        else:
            bmesh.ops.bisect_plane(b,geom=list(b.verts)+list(b.edges)+list(b.faces),
                plane_co=(0,-347.65,0),plane_no=(0,1,0),clear_outer=True)
            assert b.faces and max(v.co.y for v in b.verts)<-347.649
    data=bpy.data.meshes.new(name)
    b.to_mesh(data);b.free()
    ob=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    if solid:
        bpy.context.view_layer.objects.active=ob
        mod=ob.modifiers.new('travel pocket','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
        assert 'FINISHED'in bpy.ops.object.modifier_apply(modifier=mod.name)
    b=graph(ob)
    if solid:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00013)
        bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    b.normal_update()
    cut=inspect(b)
    if solid:assert not cut[2] and 0<cut[3]<raw[3],(n,cut,raw)
    uv=b.loops.layers.uv.active or b.loops.layers.uv.new("powder")
    for f in b.faces:
        f.material_index=0
        f.smooth=False
        if solid:
            axis=max(range(3),key=lambda i:abs(f.normal[i]))
            for l in f.loops:
                x,y,z=l.vert.co
                l[uv].uv=((x,y),(y,z),(x,z))[(axis+1)%3]
                l[uv].uv/=63.
    b.to_mesh(data);b.free()
    return ob,raw,cut

def carve(meta,study,rows):
    tool=cutter()
    study['staticPockets']={}
    study['travelClearance']={'boundsCm':[[-185.55,323.35,-.45],[185.55,347.65,274.45]],
                              'signs':[-1,1],'fullStrokeCm':95.0}
    for n,part,mat in [(1117,'forward jamb','mat_0232'),(1121,'aft jamb','mat_0232'),
                       (1126,'aft return','mat_0232'),(1127,'lintel return','mat_0232'),(1128,'forward return','mat_0232'),
                       (1148,'head curtain','mat_0032'),(2436,'forward inner wall','mat_0232'),(2439,'aft inner wall','mat_0232'),
                       (2239,'pressure liner','mat_0233')]:
        key='part_%05d'%n
        assert key not in meta['retire']
        old=next(o for o in bpy.context.scene.objects if o.name.startswith(key+' | '))
        ob,raw,cut=notch(old,'H24 | Receiving pocket | '+part,tool,n)
        ob.data.materials.clear()
        ob.data.materials.append(bpy.data.materials[mat])
        r=dict(action='add',zone='Airlock',support=old.name,finish=mat)
        measure(ob,r,check=n not in (1126,1127,1128,2239))
        rows[ob.name]=r
        study['staticPockets'][ob.name]=dict(original=old.name,before=raw,after=cut)
        meta['retire'].append(key)
    mesh=tool.data
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.data.meshes.remove(mesh)
