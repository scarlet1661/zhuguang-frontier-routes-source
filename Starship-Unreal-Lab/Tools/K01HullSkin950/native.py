import hashlib
import os
import json
from pathlib import Path

import unreal as u

dest=Path(os.environ["WF_948_OUT"])
phase=os.environ["WF_948_PHASE"]
assert Path(u.Paths.project_dir()).resolve()==Path(os.environ["WF_948_HOST"]).resolve()
spec=json.loads((dest/"recipe.json").read_bytes())
r=spec["expected"]
path=r["asset"]
lib=u.EditorAssetLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
if phase=="create":
    assert hashlib.sha256(Path(spec["fbx"]).read_bytes()).hexdigest()==spec["sha256"]
    ui=u.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    data=ui.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=u.AssetImportTask()
    task.filename=spec["fbx"]
    task.destination_path,task.destination_name=path.rsplit("/",1)
    task.automated=task.replace_existing=task.replace_existing_settings=True
    task.factory=u.FbxFactory()
    task.options=ui
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert list(task.imported_object_paths)==[path+"."+task.destination_name]
mesh=lib.load_asset(path)
slots=[str(s.get_editor_property("imported_material_slot_name")) for s in mesh.static_materials]
assert slots==r["slots"]
if phase=="create":
    for i,asset in enumerate(r["materials"]):
        mat=lib.load_asset(asset)
        assert mat,asset
        mesh.set_material(i,mat)
    mesh.set_editor_property("allow_cpu_access",True)
    assert lib.save_loaded_asset(mesh,False)
assert mesh.get_num_lods()==r["lods"] and sub.get_num_uv_channels(mesh,0)==2
assert sub.get_simple_collision_count(mesh)==r["collisions"] and mesh.get_editor_property("allow_cpu_access")
assert [mesh.get_material(i).get_path_name().split(".")[0] for i in range(len(slots))]==r["materials"]
sections=[u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i) for i in range(mesh.get_num_sections(0))]
counts=[len(s[1])//3 for s in sections]
assert sum(counts)==r["triangles"],(sum(counts),r["triangles"],counts)
# Compare actual imported vertex positions to the corrected FBX, not just the slot counts.
probe=json.loads((Path(spec["fbx"]).parent/"witness.json").read_bytes())
pts=[v for sec in sections for v in sec[0] if abs(v.x-probe[0])<1. and abs(v.z-probe[2])<1.]
err=min(max(abs(v.x-probe[0]),abs(v.y-probe[1]),abs(v.z-probe[2])) for v in pts)
assert err<.03,(err,probe)
(dest/(phase+".json")).write_text(json.dumps(dict(witnessErrorCm=err,slots=slots,triangles=r["triangles"])))
