"""Run in the isolated commandlet. Remove only render output of two retired K-01 fittings."""
import json
import os
from pathlib import Path
import runpy
import sys

import unreal as u

lab = Path(os.environ["WF_DECK_LAB"]).resolve()
out = Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()
assert Path(u.Paths.project_dir()).resolve() == lab / "Automation/Work/Release382Assets"
assert out.is_relative_to(lab / "Automation/Evidence")
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
phase = os.environ["WF_DECK_PHASE"]
assert phase in ("import", "reopen")
# Keep the proven cabinet mesh path in the same editor process as the visual removals.
runpy.run_path(str(lab / "Tools/CargoDeck753/native.py"), run_name="__main__")
spec = json.loads((out / "retired-galley-signs.json").read_bytes())
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
material_path = spec["privateMaterial"]
mask_prop = u.MaterialProperty.MP_OPACITY_MASK
if phase == "import":
    assert not lib.does_asset_exist(material_path), material_path
    folder, name = material_path.rsplit("/", 1)
    mask = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    assert mask
    mask.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)
    mask.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    alpha = edit.create_material_expression(mask, u.MaterialExpressionConstant)
    alpha.set_editor_property("r", 0.0)
    assert edit.connect_material_property(alpha, "", mask_prop)
    edit.recompile_material(mask)
    assert lib.save_loaded_asset(mask, False)
else:
    mask = lib.load_asset(material_path)
assert mask and mask.get_editor_property("blend_mode") == u.BlendMode.BLEND_MASKED
assert mask.get_editor_property("opacity_mask_clip_value") > 0
expr = edit.get_material_property_input_node(mask, mask_prop)
assert isinstance(expr, u.MaterialExpressionConstant) and expr.get_editor_property("r") == 0

report = {}
for key, asset in spec["retiredMeshes"].items():
    mesh = lib.load_asset(asset)
    assert isinstance(mesh, u.StaticMesh), asset
    slot_names = [str(s.material_slot_name) for s in mesh.static_materials]
    assert len(slot_names) >= 1
    if phase == "import":
        for index in range(len(slot_names)):
            mesh.set_material(index, mask)
        assert lib.save_loaded_asset(mesh, False)
    assert all(mesh.get_material(i) == mask for i in range(len(slot_names)))
    assert [str(s.material_slot_name) for s in mesh.static_materials] == slot_names
    report[key] = {"mesh": asset, "originalSlotNames": slot_names, "allSlots": material_path,
                   "lodSectionCounts": [mesh.get_num_sections(i) for i in range(mesh.get_num_lods())]}
(out / ("removal-" + phase + ".json")).write_text(json.dumps(report, indent=2), encoding="utf-8")