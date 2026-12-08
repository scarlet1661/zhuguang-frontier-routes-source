"""Run inside UnrealEditor-Cmd. Only new private package names are writable."""
import os
from pathlib import Path
import sys
import unreal as ue
sys.path.insert(0,os.environ["WF_TL26_BATCH_TOOLS"])
from scope import ART, HOST, OUT, PRIVATE, ORIGINAL, read, write, sha

assert Path(ue.Paths.project_dir()).resolve()==HOST.resolve() and "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
selection=read(OUT/"selection.json")
phase=os.environ["WF_TL26_BATCH_PHASE"]
assert phase in ("import","reopen")
lib=ue.EditorAssetLibrary
sub=ue.get_default_object(ue.StaticMeshEditorSubsystem)
asset_tools=ue.AssetToolsHelpers.get_asset_tools()
geometry={};registry={}
binding=read(ART/"staging-p0/data/bindings.json")
surface=lib.load_asset(ORIGINAL+"/Materials/MI_TL26_Surface")
glass=lib.load_asset(binding["instances"]["M_Glass_TwoSided"]["nativePath"])
assert surface and glass
for spec in selection["imports"]:
    name=spec["part"];asset=spec["asset"];file=ART/spec["file"]
    assert asset.startswith(PRIVATE+"/") and asset.endswith("/"+name) and sha(file)==spec["sha256"]
    if phase=="import" and not lib.does_asset_exist(asset):
        ui=ue.FbxImportUI()
        ui.automated_import_should_detect_type=False
        ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
        ui.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
        d=ui.static_mesh_import_data
        d.combine_meshes=d.convert_scene=d.convert_scene_unit=d.transform_vertex_to_absolute=True
        d.force_front_x_axis=d.generate_lightmap_u_vs=d.auto_generate_collision=False
        d.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        task=ue.AssetImportTask()
        task.filename=str(file); task.destination_path=asset.rsplit("/",1)[0]; task.destination_name=name
        task.automated=True;task.options=ui;task.factory=ue.FbxFactory()
        asset_tools.import_asset_tasks([task])
        assert len(task.imported_object_paths)==1 and task.imported_object_paths[0].split(".")[0]==asset,task.imported_object_paths
    mesh=lib.load_asset(asset);assert mesh,asset
    mat=glass if name=="SM_TL26_Glass" else surface
    if phase=="import":
        mesh.set_material(0,mat);mesh.set_editor_property("allow_cpu_access",True)
        assert lib.save_loaded_asset(mesh,False)
    assert mesh.get_material(0)==mat and mesh.get_num_lods()==1 and mesh.get_num_sections(0)==1
    slots=[str(s.material_slot_name) for s in mesh.static_materials]
    assert slots==[spec["slot"]] and sub.get_num_uv_channels(mesh,0)==2 and sub.get_simple_collision_count(mesh)==0,(asset,slots)
    points,indices,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    assert len(indices)==spec["triangles"]*3,(asset,len(indices),spec["triangles"])
    coords=[[p.x,p.y,p.z] for p in points]
    registry[asset]=dict(sourceSHA256=sha(file),triangles=len(indices)//3,slots=slots,material=mat.get_path_name().split(".")[0],
                         uvChannels=2,simpleCollision=0,bounds=[[round(f(v[k] for v in coords),4) for k in range(3)] for f in (min,max)])
    if phase=="reopen":geometry[asset]=dict(points=coords,indices=list(indices))
if phase=="reopen":write(OUT/"native-delta.json",geometry)
write(OUT/("native-"+phase+".json"),registry)

