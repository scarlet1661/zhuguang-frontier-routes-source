"""Correct the one inverted closed flight-side elastomer without moving its installed lands."""
import bmesh
import bpy

NAME='Binnacle | moulded brow end return'

def apply():
    ob=bpy.data.objects[NAME];mesh=ob.data
    if mesh.users!=1 or mesh.has_custom_normals:
        raise ValueError('Unexpected shared or separately-authored vertex normals')
    bm=bmesh.new();bm.from_mesh(mesh)
    if len(bm.verts)!=90 or len(bm.faces)!=77 or any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
        raise ValueError('The measured closed elastomer was not found')
    initial=bm.calc_volume(signed=True)
    if not -2.60 < initial < -2.57:
        raise ValueError(f'Unexpected as-installed winding {initial}')
    if mesh.uv_layers:raise ValueError('This moulding uses generated native UVs')
    mesh.calc_loop_triangles()
    triangles={p.index:[] for p in mesh.polygons}
    for t in mesh.loop_triangles:triangles[t.polygon_index].append(tuple(t.vertices))
    faces=[tuple(p.vertices) for p in mesh.polygons]
    shading={(p.index,mesh.loops[i].vertex_index):tuple(-mesh.corner_normals[i].vector) for p in mesh.polygons for i in p.loop_indices}
    props=[(p.use_smooth,p.material_index) for p in mesh.polygons]
    # Blender may choose a different diagonal for non-planar polygons when their
    # order reverses. Lock only those faces to their original exported triangles.
    for p in mesh.polygons:p.flip()
    mesh.update();mesh.calc_loop_triangles()
    flipped={p.index:set() for p in mesh.polygons}
    for t in mesh.loop_triangles:flipped[t.polygon_index].add(tuple(sorted(t.vertices)))
    out=[];owners=[]
    for i,face in enumerate(faces):
        keep=flipped[i]=={tuple(sorted(t)) for t in triangles[i]}
        selected=[tuple(mesh.polygons[i].vertices)] if keep else [t[::-1] for t in triangles[i]]
        out.extend(selected);owners.extend([i]*len(selected))
    result=bpy.data.meshes.new('R17 | outward moulded brow end')
    result.from_pydata([tuple(v.co) for v in mesh.vertices],[],out)
    for m in mesh.materials:result.materials.append(m)
    for p,i in zip(result.polygons,owners):p.use_smooth,p.material_index=props[i]
    result.update();result.normals_split_custom_set([shading[i,result.loops[c].vertex_index] for p,i in zip(result.polygons,owners) for c in p.loop_indices]);result.calc_loop_triangles()
    if sorted(tuple(sorted(t.vertices)) for t in result.loop_triangles)!=sorted(tuple(sorted(t)) for sub in triangles.values() for t in sub):raise ValueError('Correction changed source triangle positions')
    bm.clear();bm.from_mesh(result)
    if bm.calc_volume(signed=True)<=0 or any(not e.is_manifold or not e.is_contiguous for e in bm.edges):raise ValueError('Winding correction failed')
    ob.data=result
    bm.free()
    return [NAME]
