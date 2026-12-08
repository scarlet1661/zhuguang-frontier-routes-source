"""Import the seven isolated FBXs and inspect their installed sections after reopen."""
import os
import json
from pathlib import Path
import hashlib
import unreal as ue

dest=Path(os.environ["WF_948_OUT"])
host=Path(os.environ["WF_948_HOST"])
assert Path(ue.Paths.project_dir()).resolve()==host.resolve()
phase=os.environ["WF_948_PHASE"]
recipe=json.loads((dest/"recipe.json").read_bytes())
lib=ue.EditorAssetLibrary
sub=ue.get_default_object(ue.StaticMeshEditorSubsystem)
output={}
for name,row in recipe["rows"].items():
    path=row["asset"]
    assert path=="/Game/Wayfarer/Meshes/"+name
    if phase=="create":
        staged=host/"Content"/(path.removeprefix("/Game/")+".uasset")
        if staged.is_file():
            assert hashlib.sha256(staged.read_bytes()).hexdigest()==recipe["inputs"][path]
            staged.unlink()
        options=ue.FbxImportUI()
        options.automated_import_should_detect_type=False
        options.import_as_skeletal=options.import_textures=options.import_materials=False
        options.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
        si=options.static_mesh_import_data
        si.convert_scene=si.convert_scene_unit=si.combine_meshes=si.transform_vertex_to_absolute=True
        si.generate_lightmap_u_vs=si.auto_generate_collision=si.remove_degenerates=False
        si.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task=ue.AssetImportTask()
        task.automated=True;task.factory=ue.FbxFactory();task.options=options
        task.filename=row["fbx"];task.destination_path,task.destination_name=path.rsplit("/",1)
        assert hashlib.sha256(Path(task.filename).read_bytes()).hexdigest()==row["sha256"]
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert list(task.imported_object_paths)==[path+"."+name]
    mesh=lib.load_asset(path)
    slots=[str(s.get_editor_property("imported_material_slot_name")) for s in mesh.static_materials]
    assert slots==row["slots"],(name,slots)
    if phase=="create":
        for i,s in enumerate(slots):
            m=lib.load_asset(row["slotAssets"][s]); assert m
            mesh.set_material(i,m)
        mesh.set_editor_property("allow_cpu_access",True)
        assert lib.save_loaded_asset(mesh,False)
    assert mesh.get_num_lods()==1 and sub.get_simple_collision_count(mesh)==0 and sub.get_num_uv_channels(mesh,0)==2
    assert all(mesh.get_material(i).get_path_name().split(".")[0]==row["slotAssets"][s] for i,s in enumerate(slots))
    sections={};errors=[1e9]*3
    for i in range(mesh.get_num_sections(0)):
        v,ix,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        sections[slots[sub.get_lod_material_slot(mesh,0,i)]]=len(ix)//3
        for j,(x,y,z) in enumerate(row["orientationWitnessesLocalCm"]):
            errors[j]=min(errors[j],min(max(abs(p.x-x),abs(p.y-y),abs(p.z-z)) for p in v))
    assert sections==row["sectionTriangles"] and max(errors)<.05,(name,sections,errors)
    output[name]=dict(sections=sections,slots=slots,witnessCm=errors)
(dest/(phase+".json")).write_text(json.dumps(output,indent=2))
