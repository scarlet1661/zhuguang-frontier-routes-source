"""Import and reopen the four visual-only assemblies in the isolated NullRHI host."""
import json
import os
from pathlib import Path
import unreal as u

out=Path(os.environ["WF_K01_MATCH830"])
phase=os.environ["WF_EXTERIOR_PHASE"]
lab=Path(os.environ["WF_EXTERIOR_LAB"])
assert out.is_relative_to(lab/"Automation/Evidence/K01ShellMatch830")
assert Path(u.Paths.project_dir()).resolve()==(lab/"Automation/Work/Release382Assets").resolve()
assert phase in ("import","reopen") and "-nullrhi" in u.SystemLibrary.get_command_line().lower()
rows=json.loads((out/"parts.json").read_bytes())
folder="/Game/K01ShellMatch830"
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
sage=folder+"/Materials/MI_K01_Sage"
coatings=json.loads((out/"coatings.json").read_bytes())
if phase=="import":
    parent=lib.load_asset("/Game/Wayfarer/Materials/M_Industrial")
    for name,(tint,rough,metal) in coatings["swatches"].items():
        mi=tools.create_asset("MI_K01_"+name,folder+"/Materials",u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        assert mi and parent
        edit.set_material_instance_parent(mi,parent)
        edit.set_material_instance_vector_parameter_value(mi,"Tint",u.LinearColor(*tint,1))
        for param,value in {"Roughness":rough,"Metallic":metal,"Variation":.035,"Stain":.008,"Broad":.012,"Patterned":0}.items():
            edit.set_material_instance_scalar_parameter_value(mi,param,value)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
    for name,recipe in coatings["atlases"].items():
        task=u.AssetImportTask()
        task.filename=recipe["png"]; task.destination_name="T_K01_"+name+"_BC"
        task.destination_path=folder+"/Textures";task.automated=True
        tools.import_asset_tasks([task])
        tex=lib.load_asset(folder+"/Textures/"+task.destination_name)
        assert tex
        tex.set_editor_property("srgb",True)
        tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("compression_no_alpha",True)
        assert lib.save_loaded_asset(tex,False)
        mi=tools.create_asset("MI_K01_"+name,folder+"/Materials",u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        donor=lib.load_asset(recipe["donor"])
        assert donor and mi and edit.get_material_instance_texture_parameter_value(donor,"ORM").get_path_name().split(".")[0]==recipe["orm"]
        edit.set_material_instance_parent(mi,donor)
        edit.set_material_instance_texture_parameter_value(mi,"BaseColor",tex)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
for name,recipe in coatings["atlases"].items():
    mi=lib.load_asset(folder+"/Materials/MI_K01_"+name)
    assert edit.get_material_instance_texture_parameter_value(mi,"BaseColor").get_path_name().split(".")[0]==folder+"/Textures/T_K01_"+name+"_BC"
    assert edit.get_material_instance_texture_parameter_value(mi,"ORM").get_path_name().split(".")[0]==recipe["orm"]

report={}
for name,row in rows.items():
    if phase=="import":
        task=u.AssetImportTask()
        task.filename=row["fbx"]
        task.destination_path=folder+"/Meshes"
        task.destination_name=name
        task.automated=True
        task.save=False
        opts=u.FbxImportUI()
        opts.automated_import_should_detect_type=False
        opts.import_as_skeletal=opts.import_materials=opts.import_textures=False
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        data=opts.static_mesh_import_data
        data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
        data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
        data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options=opts
        task.factory=u.FbxFactory()
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths)==1,(name,task.imported_object_paths)
    mesh=lib.load_asset(folder+"/Meshes/"+name)
    assert mesh and mesh.get_num_sections(0)>0,name
    slots=[str(s.get_editor_property("imported_material_slot_name")) for s in mesh.static_materials]
    assert set(slots)==set(row["slotAssets"]),(name,slots,row["slotAssets"])
    if phase=="import":
        mesh.set_editor_property("allow_cpu_access",True)
        for idx,slot in enumerate(slots):
            mat=lib.load_asset(row["slotAssets"][slot])
            assert mat,(name,slot)
            mesh.set_material(idx,mat)
        assert lib.save_loaded_asset(mesh,False)
    counts={}
    for i in range(mesh.get_num_sections(0)):
        slot=slots[sub.get_lod_material_slot(mesh,0,i)]
        _,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        counts[slot]=counts.get(slot,0)+len(indices)//3
    for i,slot in enumerate(slots):
        assert mesh.get_material(i).get_path_name().split(".")[0]==row["slotAssets"][slot],(name,slot)
    assert sum(counts.values())==row["triangles"],(name,counts,row["triangles"])
    assert sub.get_simple_collision_count(mesh)==0
    bounds=mesh.get_bounds()
    center=[bounds.origin.x,bounds.origin.y,bounds.origin.z]
    ext=[bounds.box_extent.x,bounds.box_extent.y,bounds.box_extent.z]
    actual=[[c+sign*e for c,e in zip(center,ext)] for sign in (-1,1)]
    assert all(abs(a-b)<.2 for end,ref in zip(actual,row["boundsLocalCm"]) for a,b in zip(end,ref)),(name,actual,row["boundsLocalCm"])
    report[name]=dict(triangles=sum(counts.values()),sections=counts,slots=slots,bindings=row["slotAssets"],
                      boundsLocalCm=actual,uvChannels=sub.get_num_uv_channels(mesh,0),simpleCollision=0)
(out/(phase+".json")).write_text(json.dumps(report,indent=2),encoding="utf8")
