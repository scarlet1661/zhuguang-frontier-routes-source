"""Erase the distant lid stroke as well as its near-field stamp in the MAIN944 material."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ["WF_SEAM_DEST"])
phase = os.environ["WF_SEAM_PHASE"]
assert Path(ue.Paths.project_dir()).resolve()==Path(os.environ["WF_SEAM_HOST"]).resolve()
recipe = json.loads((dest/"recipe.json").read_bytes())
root = "/Game/K01HullSkin941"
mask_name = "T_K01_ShoulderSkin_Masks"
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
if phase=="create":
    task = ue.AssetImportTask()
    task.filename = str(dest/(mask_name+".png"))
    task.destination_path = root
    task.destination_name = mask_name
    task.automated = task.replace_existing = True
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
mask = assets.load_asset(root+"/"+mask_name)
assert not mask.srgb and mask.compression_settings==ue.TextureCompressionSettings.TC_MASKS
assert mask.never_stream and mask.blueprint_get_size_x()==2048 and mask.blueprint_get_size_y()==2048

mat = assets.load_asset(root+"/M_K01_ShoulderSkin")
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
    raise ValueError("Missing seam expression")

code = node.get_editor_property("code")
if phase=="create":
    for name in ("height","reach"):
        before, after = recipe["before"][name], recipe["after"][name]
        assert code.count(before)==1
        code = code.replace(before,after)
    node.set_editor_property("code",code)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False) and assets.save_loaded_asset(mask,False)
for name in ("height","reach"):
    assert recipe["before"][name] not in code and recipe["after"][name] in code
(dest/(phase+".json")).write_text(json.dumps(dict(mask=mask.get_path_name(),material=mat.get_path_name(),relief=code)))
