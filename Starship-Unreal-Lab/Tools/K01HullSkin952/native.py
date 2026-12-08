"""Match the private paint graph to the physically planar numbered sheet."""
import json
import os
import runpy
from pathlib import Path
import unreal as u

dest=Path(os.environ["WF_948_OUT"])
phase=os.environ["WF_948_PHASE"]
assert Path(u.Paths.project_dir()).resolve()==Path(os.environ["WF_948_HOST"]).resolve()
spec=json.loads((dest/"recipe.json").read_bytes())
_,master,base_mi,side_mi=spec["packages"]
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
mat=lib.load_asset(master)
normal=edit.get_material_property_input_node(mat,u.MaterialProperty.MP_NORMAL)
formed=next(n for n in edit.get_inputs_for_material_expression(mat,normal)
            if isinstance(n,u.MaterialExpressionCustom) and
            n.get_editor_property("description")=="Sheet over original normal")
base=edit.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
rough=edit.get_material_property_input_node(mat,u.MaterialProperty.MP_ROUGHNESS)
assert normal.get_editor_property("description")=="Rolled upper corner of numbered panel"
assert base.get_editor_property("description")=="Coating and worn contact finish"
assert rough.get_editor_property("description")=="Rolled paint and contact polish"
# Livery and small-scale finish still come from their original texture inputs.
# Remove the centimetre-scale convex lobe previously painted across the number.
codes=[(normal,"return N;"),(formed,"return N;"),
       (base,"return Base*(1.+U.z*(S.b-128./255.)*.08);"),
       (rough,"return clamp(R+U.z*((S.b-128./255.)*.28-.14*smoothstep(1.7,3.8,C.r/max(C.b,.012))),.04,1.);")]
if phase=="create":
    for n,code in codes:
        n.set_editor_property("code",code)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
    for path in (base_mi,side_mi):
        mi=lib.load_asset(path)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
assert all(n.get_editor_property("code")==code for n,code in codes)
assert lib.load_asset(side_mi).parent.parent==mat
runpy.run_path(str(Path(__file__).resolve().parents[1]/"K01HullSkin950/native.py"))
