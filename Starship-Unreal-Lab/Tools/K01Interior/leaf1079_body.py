"""Recess the cabin face of the pressure leaves, preserving their backs and edges."""
import sys,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import pi,cos,sin
def outline(w,h,r,samples):
    return [(sx*(w/2-r)+r*cos((i+j/samples)*pi*.5),sz*(h/2-r)+r*sin((i+j/samples)*pi*.5))
             for i,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))) for j in range(samples)]
def lathe(r,N=128):
    return [(r*cos(i*2*pi/N),r*sin(i*2*pi/N)) for i in range(N)]
def cutter(x,z,shape,depth):
    bm=bmesh.new()
    first,second=[[bm.verts.new((u+x,-327-d,v+z)) for u,v in shape] for d in (-.8,depth)]
    bm.faces.new(first)
    bm.faces.new(second[::-1])
    for i in range(len(shape)):bm.faces.new((first[i-1],first[i],second[i],second[i-1]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    data=bpy.data.meshes.new('temporary bore')
    bm.to_mesh(data);bm.free()
    ob=bpy.data.objects.new('cutter',data)
    bpy.context.scene.collection.objects.link(ob)
    return ob
def graph(o):
    b=bmesh.new()
    b.from_mesh(o.data);return b
def points(b):return [v.co.copy() for v in b.verts]
def inspect(b):
    return len(b.faces),len(b.verts),sum(not e.is_manifold for e in b.edges),round(b.calc_volume(signed=True),4)
def body(old,sign,name):
    b=graph(old)
    b.transform(old.matrix_world)
    bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00018)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    raw=inspect(b)
    ext=lambda b:sorted({tuple(round(t,4)for t in p)for p in points(b) if p.y< -327.002})
    stock=ext(b)
    assert raw[2]==0 and raw[3]>0,raw
    data=bpy.data.meshes.new(name)
    b.to_mesh(data);b.free()
    copy=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(copy)
    bpy.context.view_layer.objects.active=copy
    for x,z,plan,depth in [(sign*45,160,lathe(11.85),4.48),(sign*12.5,113,outline(8.28,24.4,1.69,12),5.05)]:
        tool=cutter(x,z,plan,depth)
        mod=copy.modifiers.new(name='concealed mortise',type='BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
        outcome=bpy.ops.object.modifier_apply(modifier=mod.name)
        assert 'FINISHED' in outcome,outcome
        mesh=tool.data
        bpy.data.objects.remove(tool,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    b=graph(copy)
    bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00015)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
    new=inspect(b)
    assert new[2]==0 and 2750<raw[3]-new[3]<3200,(raw,new)
    assert set(stock).issubset(ext(b)),len(set(stock)-set(ext(b)))
    assert not [p for p in points(b)if tuple(round(v,4)for v in p)not in stock and p.y< -332.06]
    # Bottom relief above threshold, blending to the original heel by z=1.5.
    for v in b.verts:
        if v.co.z<1.5:v.co.z=.12+.92*v.co.z
    b.normal_update()
    preserved=len(set(stock)&set(ext(b)))
    new=inspect(b)
    # Keep the wall paint in centimetre scale. Do not stretch the face across the back or bore.
    uv=b.loops.layers.uv.active or b.loops.layers.uv.new("Enamel")
    for f in b.faces:
        f.material_index=0
        v=max(range(3),key=lambda i:abs(f.normal[i]))
        f.smooth=False
        for l in f.loops:
            p=l.vert.co
            l[uv].uv=(p.x/63+.33,p.z/63+.07) if v==1 else ((p.y/63,p.z/63)if v==0 else(p.x/63,p.y/63))
    b.to_mesh(data);b.free()
    data.materials.clear();data.materials.append(bpy.data.materials['Liner1037'])
    print('TEST-LEAF',sign,raw,new)
    return copy,dict(source=old.name,original=raw,cut=new,unchangedOuterVertices=preserved,oldOuterVertices=len(stock),nominalBottomGapCm=.12)
if __name__=='__main__':
    for part,side in [('part_01102',1),('part_01090',-1)]:
        old=next(o for o in bpy.context.scene.objects if o.name.startswith(part+' | '))
        body(old,side,'test')
