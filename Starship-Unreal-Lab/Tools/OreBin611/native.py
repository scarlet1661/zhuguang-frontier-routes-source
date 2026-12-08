"""Editor commandlet in the isolated asset host only."""
import json
import os
from pathlib import Path
import unreal as ue

lab=Path(os.environ['WF611_LAB'])
out=lab/'Automation/Evidence/OreBin611'
if os.environ.get('WF711_BIN_BEAD')=='1':
    out=lab/'Automation/Evidence/Feeder711/bin-shell/bead'
if os.environ.get('WF_BIN011_FOLD')=='1':
    out=lab/'Automation/Evidence/BinFold715'
phase=os.environ['WF611_PHASE']
assert phase in ('create','reopen') and '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
assert Path(ue.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
record=json.loads((out/'admission.json').read_bytes())
src=Path(record['fbx'])
folder='/Game/World428/OreBin611/Meshes'
if os.environ.get('WF_BIN011_FOLD')=='1':
    folder='/Game/World428/OreBin714/Meshes'
path=folder+'/'+src.stem
sub=ue.get_default_object(ue.StaticMeshEditorSubsystem)
materials=[ue.load_asset(p) for p in record['materials']]
assert all(isinstance(m,ue.MaterialInterface) for m in materials)
if phase=='create':
    assert not ue.EditorAssetLibrary.does_asset_exist(path)
    settings=ue.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,
                    mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH).items():settings.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,
                    convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,
                    remove_degenerates=False,normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        settings.static_mesh_import_data.set_editor_property(k,v)
    task=ue.AssetImportTask()
    task.filename=str(src)
    task.destination_path=folder
    task.destination_name=src.stem
    task.automated=True
    task.options=settings
    task.factory=ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh=ue.load_asset(path)
    mesh.set_editor_property('allow_cpu_access',True)
    for i,m in enumerate(materials):mesh.set_material(i,m)
    sub.remove_collisions(mesh)
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh,False)
mesh=ue.load_asset(path)
settings=sub.get_lod_build_settings(mesh,0)
assert not settings.recompute_normals and settings.recompute_tangents
assert mesh.get_num_lods()==1 and mesh.get_num_sections(0)==2 and sub.get_num_uv_channels(mesh,0)==1
assert [str(m.get_editor_property('imported_material_slot_name')) for m in mesh.static_materials]==record['slots']
assert [mesh.get_material(i) for i in range(2)]==materials
assert sub.get_simple_collision_count(mesh)==0
sections=[]
for i in range(2):
    vs,ix,ns,uv,_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
    sections.append(dict(indices=list(ix),vertices=[[p.x,p.y,p.z] for p in vs],normals=[[n.x,n.y,n.z] for n in ns],
                         uv=[[v.x,v.y] for v in uv],slot=i))
assert sum(len(s['indices']) for s in sections)==3*record['new']
(out/'native'/f'{phase}.json').write_bytes(json.dumps(dict(passed=True,asset=path,materials=record['materials'],
                      simpleCollisionCount=0,sections=sections)).encode())
