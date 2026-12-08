"""Build the geometric lighting study in the isolated host, using the installed rock materials."""
import hashlib
import json
import math
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF_CAVERN613_LAB'])
host = lab / 'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve() == host and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
evidence = lab / 'Automation/Evidence/RockStation613'
source = evidence / 'north-query-study-cm.json'
shape = json.loads(source.read_bytes())['replacement']
base = '/Game/World428/RockMaterial578/Meshes/SM_W14_MotherRock'
asset = '/Game/World428/Cavern613/SM_Cavern613Study'
lib = u.EditorAssetLibrary

positions, normals, coords, faces, cut = [], [], [], [], []
for index, face in enumerate(shape['triangles']):
    points = [shape['vertices'][i] for i in face]
    a, b, c = [u.Vector(*p) for p in points]
    # Native front faces are clockwise.
    n = (c-a).cross(b-a)
    size = math.sqrt(n.x*n.x+n.y*n.y+n.z*n.z)
    assert size > 0, index
    normal = u.Vector(n.x/size,n.y/size,n.z/size)
    axis = max(range(3), key=lambda i: abs((n.x,n.y,n.z)[i]))
    h,v = ((1,2),(0,2),(0,1))[axis]
    faces.append(u.IntVector(3*index,3*index+1,3*index+2))
    positions.extend([a,b,c])
    normals.extend([normal]*3)
    coords.extend(u.Vector2D(p[h]/1600,p[v]/1600) for p in points)
    if all(abs(p[1]-19400)<1 and p[0]<-9000 for p in points):
        cut.append(index)

buffers = u.GeometryScriptSimpleMeshBuffers()
buffers.vertices, buffers.normals, buffers.uv0, buffers.triangles = positions,normals,coords,faces
dynamic = u.DynamicMesh()
u.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic,buffers)
assert dynamic.get_triangle_count() == len(faces) and cut
# UE's Python wrapper splits the plural "IDs" differently across engine builds.
enable, = [name for name in dir(u.GeometryScript_Materials) if name.replace('_','').lower()=='enablematerialids']
getattr(u.GeometryScript_Materials,enable)(dynamic)
for index in cut:
    _,valid = u.GeometryScript_Materials.set_triangle_material_id(dynamic,index,1,True)
    assert valid
if lib.does_asset_exist(asset):
    mesh = u.load_asset(asset)
else:
    lib.make_directory('/Game/World428/Cavern613')
    mesh = lib.duplicate_asset(base,asset)
    options = u.GeometryScriptCopyMeshToAssetOptions()
    options.enable_recompute_tangents = True
    _, outcome = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dynamic,mesh,options,u.GeometryScriptMeshWriteLOD())
    assert outcome == u.GeometryScriptOutcomePins.SUCCESS
    mesh.set_editor_property('allow_cpu_access',True)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert lib.save_loaded_asset(mesh,False)
materials = [mesh.get_material(i).get_name() for i in range(2)]
assert materials == ['MI_W14_RockPhoto','MI_W11_CutFace'],materials
sub = u.get_default_object(u.StaticMeshEditorSubsystem)
sections = [len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(2)]
assert sections[1] == len(cut) and sections[0] > 0
out = evidence/'lighting-study'
(out/'asset.json').write_text(json.dumps(dict(testOnly=True,asset=asset,meshInput=hashlib.sha256(source.read_bytes()).hexdigest(),
    materials=materials,sourceTriangles=len(faces),renderTriangles=sections,uvChannels=sub.get_num_uv_channels(mesh,0),
    units='site-local cm',visual='flat greybox with installed material, 16 m projection'),indent=2),'utf8')
