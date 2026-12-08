"""Typeset Barlow on the editable K-01 cabinet. All layout dimensions are cm."""
import json
from pathlib import Path
import bpy
from mathutils import Matrix
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/CabinetType726'
out.mkdir(exist_ok=True)
font=bpy.data.fonts.load(str(lab/'Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'),check_existing=True)
font.pack()
scene=bpy.context.scene
def glyph(obj,body,height,alignment,x,z):
    curve=obj.data
    curve.font=font
    curve.body=body
    curve.align_x='LEFT'
    curve.align_y='TOP_BASELINE'
    curve.space_character=1.0
    obj.scale=(1,1,1)
    bpy.context.view_layer.update()
    corners=obj.bound_box
    left,right=min(p[0] for p in corners),max(p[0] for p in corners)
    bottom,top=min(p[1] for p in corners),max(p[1] for p in corners)
    scale=height/(top-bottom)
    origin={'left':left,'center':(left+right)*.5,'right':right}[alignment]
    obj.scale=(scale,)*3
    obj.location.x=x-origin*scale
    obj.location.z=z-bottom*scale
    return [obj.location.x+left*scale,obj.location.x+right*scale,z,z+height]
branches=[obj for obj in scene.objects if obj.name.startswith('Branch number')]
assert len(branches)==6
pairs={}
measures={}
for obj in branches:
    x,_,z=obj.location
    n=obj.data.body.split()[-1]
    prefix=obj.copy()
    prefix.data=obj.data.copy()
    obj.users_collection[0].objects.link(prefix)
    prefix.name='Circuit prefix '+n
    obj.name='Circuit number '+n
    p=glyph(prefix,'PWR /',4.1,'left',x-14.2,z-1.7)
    d=glyph(obj,n,6.2,'right',x+14.2,z-1.7)
    measures[n]=dict(prefixCm=4.1,numberCm=6.2,gapCm=round(d[0]-p[1],2))
    assert d[0]-p[1]>1.8 and d[1]<x+18
    pairs[n]=(x,z,[prefix,obj])
for obj in scene.objects:
    if obj.name.startswith('Header designation'):
        glyph(obj,'DC / 24',4.4,'center',0,206.9)
    elif obj.name.startswith('Header service legend'):
        glyph(obj,'DISTRIBUTION',2.1,'center',0,202.0)
scene.render.film_transparent=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01-Distribution-Barlow-A.blend'))
graph=bpy.context.evaluated_depsgraph_get()
def export(name,objects,transform):
    vertices,faces,keys=[],[],[]
    for obj in objects:
        evaluated=obj.evaluated_get(graph)
        mesh=evaluated.to_mesh()
        mesh.calc_loop_triangles()
        matrix=transform@obj.matrix_world
        start=len(vertices)
        vertices.extend(tuple(matrix@v.co) for v in mesh.vertices)
        key='Surface'+obj.data.materials[0].name[:2]
        for tri in mesh.loop_triangles:
            ids=tuple(start+i for i in tri.vertices)
            faces.append(ids if matrix.to_3x3().determinant()>0 else ids[::-1])
            keys.append(key)
        evaluated.to_mesh_clear()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    result=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(result)
    ordered=sorted(set(keys))
    for key in ordered: mesh.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
    for face,key in zip(mesh.polygons,keys):face.material_index=ordered.index(key)
    uv=mesh.uv_layers.new(name='UVMap')
    for corner in mesh.loops:
        v=mesh.vertices[corner.vertex_index].co
        uv.data[corner.index].uv=(v.y,v.z)
    bpy.ops.object.select_all(action='DESELECT')
    result.select_set(True)
    bpy.context.view_layer.objects.active=result
    scene.unit_settings.scale_length=1
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Y',
        axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
        mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False)
    bpy.data.objects.remove(result,do_unlink=True)
    return len(faces)
cabinet=[o for o in scene.objects if o.type in {'MESH','FONT','CURVE'} and not o.hide_render and not o.name.startswith(('Circuit prefix','Circuit number','DC identification'))]
counts={'cabinet':export('SM_K01_Distribution',cabinet,Matrix(((0,-.01,0,.1344),(.01,0,0,0),(0,0,.01,-1.42),(0,0,0,1))))}
for n,(x,z,objects) in pairs.items():
    counts[n]=export('PWR_'+n,objects,Matrix(((0,-.01,0,-.0056),(.01,0,0,-x*.01),(0,0,.01,-z*.01),(0,0,0,1))))
(out/'lettering.json').write_text(json.dumps(dict(measures=measures,triangles=counts,font=font.name),indent=2),'utf8')
