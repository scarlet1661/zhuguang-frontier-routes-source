"""Native isolated mesh of the remaining mine bench, with its existing cut material."""
import hashlib
import json
import math
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
variant=os.environ.get('WF_MOUTH620','cut')
source_dirs={'1':'Mouth620/bench','fracture':'Rim621/fracture','gallery':'Transfer622/clear','cut':'CutFace616'}
asset_dirs={'1':'Mouth620','fracture':'Mouth621','gallery':'Mouth622','cut':'CutFace616'}
mouth=variant!='cut'
out=lab/'Automation/Evidence'/source_dirs[variant]
src=out/'shape.json'
s=json.loads(src.read_bytes())
path=s['asset']
lib=u.EditorAssetLibrary
assert path.startswith('/Game/World428/'+asset_dirs[variant]+'/')
mat=u.load_asset(s['material'])
assert mat
if mouth:
    material_path='/Game/World428/Mouth620/M_BlockoutGrey'
    if not lib.does_asset_exist(material_path):
        lib.make_directory('/Game/World428/Mouth620')
        grey=u.AssetToolsHelpers.get_asset_tools().create_asset('M_BlockoutGrey','/Game/World428/Mouth620',
            u.Material,u.MaterialFactoryNew())
        graph=u.MaterialEditingLibrary
        base=graph.create_material_expression(grey,u.MaterialExpressionConstant3Vector)
        base.set_editor_property('constant',u.LinearColor(.23,.23,.23,1))
        assert graph.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
        rough=graph.create_material_expression(grey,u.MaterialExpressionConstant)
        rough.set_editor_property('r',.86)
        assert graph.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
        graph.recompile_material(grey)
        assert lib.save_loaded_asset(grey,False)
    mat=u.load_asset(material_path)
vertices,normals,uvs,triangles=[],[],[],[]
for i,(a,b,c) in enumerate(s['outwardTriangles']):
    points=[s['siteVerticesCm'][j] for j in (a,c,b)]
    p,q,r=[u.Vector(*v) for v in points]
    n=(r-p).cross(q-p)
    length=math.sqrt(n.x*n.x+n.y*n.y+n.z*n.z)
    normal=u.Vector(n.x/length,n.y/length,n.z/length)
    axis=max(range(3),key=lambda j:abs((normal.x,normal.y,normal.z)[j]))
    h,v=[(1,2),(0,2),(0,1)][axis]
    vertices.extend([p,q,r]);normals.extend([normal]*3)
    uvs.extend([u.Vector2D(pt[h]/1600,pt[v]/1600) for pt in points])
    triangles.append(u.IntVector(3*i,3*i+1,3*i+2))
buffers=u.GeometryScriptSimpleMeshBuffers()
buffers.vertices,buffers.normals,buffers.uv0,buffers.triangles=vertices,normals,uvs,triangles
dynamic=u.DynamicMesh()
u.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic,buffers)
assert dynamic.get_triangle_count()==len(triangles)
lib.make_directory(path.rsplit('/',1)[0])
if not lib.does_asset_exist(path):
    mesh=lib.duplicate_asset('/Game/World428/RockStation613/SM_W14_MotherRock',path)
else:
    mesh=u.load_asset(path)
options=u.GeometryScriptCopyMeshToAssetOptions()
options.enable_recompute_tangents=True
_,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dynamic,mesh,options,u.GeometryScriptMeshWriteLOD())
assert result==u.GeometryScriptOutcomePins.SUCCESS
slot=u.StaticMaterial()
slot.material_interface=mat
slot.material_slot_name='BlockoutGrey' if mouth else 'MI_CavernCut'
mesh.set_editor_property('static_materials',[slot])
mesh.set_editor_property('allow_cpu_access',True)
mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
if mouth:
    edit=u.get_default_object(u.StaticMeshEditorSubsystem)
    edit.remove_collisions(mesh)
    edit.enable_section_collision(mesh,False,0,0)
    assert not edit.is_section_collision_enabled(mesh,0,0) and edit.get_simple_collision_count(mesh)==0
assert lib.save_loaded_asset(mesh,False)
actual,ix,_,uv,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
assert len(ix)==3*len(triangles) and len(uv)==len(actual) and mesh.get_material(0)==mat
bounds=[[fn(getattr(p,axis) for p in actual) for axis in 'xyz'] for fn in (min,max)]
for j,fn in enumerate((min,max)):
    assert all(abs(bounds[j][d]-fn(v[d] for v in s['siteVerticesCm']))<.1 for d in range(3))
receipt=dict(asset=path,triangles=len(triangles),material=mat.get_path_name(),boundsCm=bounds,
    sourceSHA=hashlib.sha256(src.read_bytes()).hexdigest(),installed=False)
if mouth:
    receipt.update(privateDependencies=[material_path[6:]],collisionTrianglesEnabled=False,simpleColliders=0)
else:
    receipt['material']=s['material']
(out/'asset.json').write_text(json.dumps(receipt,indent=2),'utf8')
