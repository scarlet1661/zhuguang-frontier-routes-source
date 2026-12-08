"""Continue the shoulder rounding across the pressed lip up to its straight run."""
from pathlib import Path
import os
import json
import unreal as u

dest=Path(os.environ["WF_948_OUT"])
phase=os.environ["WF_948_PHASE"]
assert Path(u.Paths.project_dir()).resolve()==Path(os.environ["WF_948_HOST"]).resolve()
master,base_mi,side_mi=json.loads((dest/"recipe.json").read_bytes())["packages"]
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
mat=lib.load_asset(master)
normal=edit.get_material_property_input_node(mat,u.MaterialProperty.MP_NORMAL)
assert normal.get_editor_property("description")=="Rolled upper corner of numbered panel"
profile=next(n for n in edit.get_inputs_for_material_expression(mat,normal)
             if n.get_editor_property("description")=="Upper return bend station")

if phase=="create":
    current=profile.get_editor_property("code")
    assert "smoothstep(355.,418.,P.x)" in current
    # Start on the straight sheet. Roll gently into the falling forward edge
    # with a 36 cm tangent transition at the start of the quadratic profile.
    current=current.replace("max(P.x-395.,0.)",
        "max(P.x-413.,0.)+18.*pow(saturate((P.x-377.)/36.),2.)")
    current=current.replace("smoothstep(355.,418.,P.x)","smoothstep(161.,224.,P.x)")
    profile.set_editor_property("code",current)

    # The original pressed lip has reverse-facing bevel normals at its lower
    # edge. They belong to the same sheet here; exclude the nozzle surround
    # by restoring its original facing mask before reaching the nozzle.
    q=next(n for n in edit.get_inputs_for_material_expression(mat,profile)
           if n.get_editor_property("description")=="Hull rest position")
    args=list(normal.get_editor_property("inputs"))
    item=u.CustomInput()
    item.set_editor_property("input_name","P")
    normal.set_editor_property("inputs",[*args,item])
    assert edit.connect_material_expressions(q,"",normal,"P")
    code=normal.get_editor_property("code")
    assert code.count("smoothstep(.62,.84,T.z)")==1
    code=code.replace("smoothstep(.62,.84,T.z)",
                      "lerp(1.,smoothstep(.62,.84,T.z),smoothstep(449.,479.,P.x))")
    normal.set_editor_property("code",code)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
    for path in (base_mi,side_mi):
        mi=lib.load_asset(path)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)

assert "smoothstep(161.,224.,P.x)" in profile.get_editor_property("code")
assert "smoothstep(449.,479.,P.x)" in normal.get_editor_property("code")
assert lib.load_asset(side_mi).parent.parent==mat
(dest/(phase+".json")).write_text(json.dumps(dict(master=master,
    profile=profile.get_editor_property("code"),normal=normal.get_editor_property("code"))))
