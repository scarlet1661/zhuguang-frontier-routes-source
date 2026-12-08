"""Match both the painted seam and the distant analytic material relief."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ["WF_SEAM_DEST"])
assert Path(ue.Paths.project_dir()).resolve() == Path(os.environ["WF_SEAM_HOST"]).resolve()
phase = os.environ["WF_SEAM_PHASE"]
recipe = json.loads((dest/"recipe.json").read_bytes())
folder = "/Game/K01HullSkin941"
lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
mask_name = "T_K01_ShoulderSkin_Masks"
if phase == "create":
    task = ue.AssetImportTask()
    task.filename = str(dest/(mask_name+".png"))
    task.destination_path = folder
    task.destination_name = mask_name
    task.automated = task.replace_existing = True
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
mask = lib.load_asset(folder+"/"+mask_name)
assert not mask.srgb and mask.compression_settings==ue.TextureCompressionSettings.TC_MASKS
assert mask.never_stream and mask.blueprint_get_size_x()==2048
mat = lib.load_asset(folder+"/M_K01_ShoulderSkin")
pending = [edit.get_material_property_input_node(mat,ue.MaterialProperty.MP_BASE_COLOR)]
seen = set()
while pending:
    node = pending.pop()
    if node.get_path_name() in seen:
        continue
    seen.add(node.get_path_name())
    if isinstance(node,ue.MaterialExpressionCustom) and node.get_editor_property("description")=="Pressed lap joint and exposed rim":
        break
    pending.extend(edit.get_inputs_for_material_expression(mat,node))
else:
    raise ValueError("Missing shoulder seam expression")
code = node.get_editor_property("code")
old_reach = "smoothstep(-938.,-921.,Q.x)*(1.-smoothstep(-219.,-201.,Q.x))"
if phase=="create":
    assert code.count("Q.z-203.5")==1 and code.count(old_reach)==1
    code = code.replace("Q.z-203.5","Q.z-"+recipe["height"]).replace(old_reach,recipe["reach"])
    # The cheek shares a narrow coplanar patch with the shoulder. Its sentinel
    # value selects only the seam imprint on otherwise stock cheek paint.
    code = code.replace("float aa=", "if(Top<-.5) g*=reach*(1.-smoothstep(8.,12.,abs(d))); float aa=")
    node.set_editor_property("code",code)
    edit.recompile_material(mat)
    for asset in (mask,mat):
        assert lib.save_loaded_asset(asset,False)
assert recipe["height"] in code and recipe["reach"] in code and old_reach not in code
def asset_path(asset):
    return asset.get_path_name().split(".")[0]

if phase=="create":
    pending = [edit.get_material_property_input_node(mat,ue.MaterialProperty.MP_NORMAL)]
    seen = set()
    while pending:
        n = pending.pop()
        if n.get_path_name() in seen:
            continue
        seen.add(n.get_path_name())
        if isinstance(n,ue.MaterialExpressionCustom) and n.get_editor_property("description")=="Formed sheet slope in ship axes":
            n.set_editor_property("code","if(Top<-.5)return float3(0.,0.,0.); "+n.get_editor_property("code"))
            break
        pending.extend(edit.get_inputs_for_material_expression(mat,n))
    else:
        raise ValueError("Missing rolled-lip normal")
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
slots_out = {}
for part,row in recipe["cheeks"].items():
    mesh = lib.load_asset(row["asset"])
    slots = [str(slot.material_slot_name) for slot in mesh.static_materials]
    assert slots==row["slots"]
    index = slots.index("K01_SageFrame")
    bridge = folder+"/MI_"+part+"_Seam"
    if phase=="create":
        source = row["slotAssets"]["K01_SageFrame"]
        assert asset_path(mesh.get_material(index))==source
        mi = lib.duplicate_asset(source,bridge)
        edit.set_material_instance_parent(mi,mat)
        edit.set_material_instance_vector_parameter_value(mi,"SkinShipPivotCm",ue.LinearColor(*row["pivotCm"],1))
        edit.set_material_instance_scalar_parameter_value(mi,"SkinTop",-1.)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
        mesh.set_material(index,mi)
        assert lib.save_loaded_asset(mesh,False)
    expected = dict(row["slotAssets"],K01_SageFrame=bridge)
    assert {s:asset_path(mesh.get_material(i)) for i,s in enumerate(slots)}==expected
    mi = mesh.get_material(index)
    assert edit.get_material_instance_scalar_parameter_value(mi,"SkinTop")==-1.
    assert asset_path(mi.parent)==asset_path(mat)
    slots_out[part] = expected
(dest/(phase+".json")).write_text(json.dumps(dict(material=mat.get_path_name(),mask=mask.get_path_name(),relief=code,cheeks=slots_out)))
