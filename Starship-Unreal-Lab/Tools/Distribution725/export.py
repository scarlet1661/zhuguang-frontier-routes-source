from pathlib import Path
import json
import bpy
from mathutils import Matrix, Vector

lab = Path(__file__).resolve().parents[2]
out = lab / 'Automation/Evidence/Distribution725'
out.mkdir(exist_ok=True)
outname = 'SM_K01_Distribution'
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
verts, faces, groups, palette = [], [], [], {}
transform = Matrix(((0,-.01,0,.1344),(.01,0,0,0),(0,0,.01,-1.42),(0,0,0,1)))
for obj in list(scene.objects):
    if obj.type not in {'MESH','FONT','CURVE'} or obj.hide_render:
        continue
    if obj.name.startswith(('Branch number','DC identification')):
        continue
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    mat = obj.data.materials[0]
    key = 'Surface' + mat.name[:2]
    shader = mat.node_tree.nodes.get('Principled BSDF')
    palette[key] = dict(rgb=list(mat.diffuse_color)[:3], metal=shader.inputs['Metallic'].default_value,
                        rough=shader.inputs['Roughness'].default_value)
    matrix = transform @ obj.matrix_world
    start = len(verts)
    verts.extend([tuple(matrix @ v.co) for v in mesh.vertices])
    for t in mesh.loop_triangles:
        tri = tuple(start+i for i in t.vertices)
        faces.append(tri if matrix.to_3x3().determinant() > 0 else tri[::-1])
        groups.append(key)
    evaluated.to_mesh_clear()
mesh = bpy.data.meshes.new(outname)
mesh.from_pydata(verts,[],faces)
mesh.update()
result = bpy.data.objects.new(outname,mesh)
scene.collection.objects.link(result)
keys = sorted(palette)
for key in keys:
    mesh.materials.append(bpy.data.materials.new(key))
for p,key in zip(mesh.polygons,groups):
    p.material_index = keys.index(key)
uv = mesh.uv_layers.new(name='UVMap')
for loop in mesh.loops:
    v = mesh.vertices[loop.vertex_index].co
    uv.data[loop.index].uv = (v.y,v.z)
bpy.ops.object.select_all(action='DESELECT')
result.select_set(True)
bpy.context.view_layer.objects.active = result
scene.unit_settings.scale_length = 1
bpy.ops.export_scene.fbx(filepath=str(out/(outname+'.fbx')),use_selection=True,object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
    bake_space_transform=False,mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False)
points = [(100*x,-100*y,100*z) for x,y,z in verts]
(out/'export.json').write_text(json.dumps(dict(triangles=len(faces),palette=palette,
    bounds=[[fn(p[i] for p in points) for i in range(3)] for fn in (min,max)]),indent=2),'utf8')
