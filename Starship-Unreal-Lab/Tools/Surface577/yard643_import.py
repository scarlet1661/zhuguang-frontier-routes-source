"""Read back the new mesh from the isolated commandlet; match UE slots by imported name."""
import json
import os
from pathlib import Path
import unreal as ue

out=Path(os.environ['WF_YARD643'])
record=json.loads((out/'admission.json').read_bytes())
assert Path(ue.Paths.project_dir()).resolve()==out.parents[1]/'Work/Release382Assets'
lib=ue.EditorAssetLibrary
path=record['asset']
folder,name=path.rsplit('/',1)
if not lib.does_asset_exist(path):
    options=ue.FbxImportUI()
    options.automated_import_should_detect_type=False
    options.import_as_skeletal=options.import_materials=options.import_textures=False
    options.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
    data=options.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.force_front_x_axis=False
    data.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    data.vertex_color_import_option=ue.VertexColorImportOption.REPLACE
    task=ue.AssetImportTask()
    lib.make_directory(folder)
    task.filename,task.destination_path,task.destination_name=record['source'],folder,name
    task.automated,task.options,task.factory=True,options,ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
mesh=ue.load_asset(path)
assert Path(mesh.get_editor_property('asset_import_data').get_first_filename()).resolve()==Path(record['source'])
mesh.set_editor_property('allow_cpu_access',True)
sub=ue.get_default_object(ue.StaticMeshEditorSubsystem)
names=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
materials={m['name']:m for m in record['materials']}
assert len(names)==3 and set(names)==set(materials),names
counts=[0,0,0]
positions=[]
for i,name in enumerate(names):
    spec=materials[name]
    mi=ue.load_asset(spec['path'])
    assert mi
    mesh.set_material(i,mi)
    sub.enable_section_collision(mesh,False,0,i)
    vertices,indices,*rest=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
    counts[spec['slot']]=len(indices)//3
    positions.extend((v.x,v.y,v.z) for v in vertices)
bounds=[[fn(v[i] for v in positions) for i in range(3)] for fn in (min,max)]
assert counts==record['counts'] and all(abs(a-b)<.03 for x,y in zip(bounds,record['boundsCm']) for a,b in zip(x,y)),(counts,bounds)
sub.remove_collisions(mesh)
assert sub.get_simple_collision_count(mesh)==0 and not any(sub.is_section_collision_enabled(mesh,0,i) for i in range(3))
assert lib.save_loaded_asset(mesh,False)
(out/'asset.json').write_text(json.dumps(dict(asset=path,counts=counts,slotOrder=names,boundsCm=bounds,collision=False)),encoding='utf8')
