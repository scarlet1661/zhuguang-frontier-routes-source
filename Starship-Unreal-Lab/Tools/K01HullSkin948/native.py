"""Roll the upper return of the numbered side panel through one continuous normal field."""
import json
import os
from pathlib import Path

import unreal as u

dest = Path(os.environ["WF_948_OUT"])
phase = os.environ["WF_948_PHASE"]
assert Path(u.Paths.project_dir()).resolve() == Path(os.environ["WF_948_HOST"]).resolve()
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
prop = u.MaterialProperty.MP_NORMAL
master, base_mi, side_mi = json.loads((dest / "recipe.json").read_bytes())["packages"]
mat = lib.load_asset(master)
label = "Rolled upper corner of numbered panel"

def custom(description, code, **sources):
    n = edit.create_material_expression(mat, u.MaterialExpressionCustom)
    n.set_editor_property("description", description)
    n.set_editor_property("code", code)
    n.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT3)
    args = []
    for name in sources:
        item = u.CustomInput()
        item.set_editor_property("input_name", name)
        args.append(item)
    n.set_editor_property("inputs", args)
    for name, src in sources.items():
        assert edit.connect_material_expressions(src, "", n, name)
    return n

if phase == "create":
    orig = edit.get_material_property_input_node(mat, prop)
    assert orig.get_editor_property("description") == "Sheet over original normal"
    pending, seen = [orig], set()
    while pending:
        p = pending.pop()
        if p in seen:
            continue
        seen.add(p)
        if isinstance(p, u.MaterialExpressionCustom) and p.get_editor_property("description") == "Hull rest position":
            break
        pending.extend(edit.get_inputs_for_material_expression(mat, p))
    else:
        raise ValueError("Numbered-side rest coordinates missing")
    # Profile follows the shoulder's falling crease in centimetres, in the rest pose.
    profile = custom("Upper return bend station", """
float x=max(P.x-395.,0.);
float mid=286.-.14*x-.00054*x*x;
float dz=P.z-mid;
float forward=smoothstep(370.,545.,P.x);
float width=lerp(8.,17.,forward);
float span=smoothstep(355.,418.,P.x)*(1.-smoothstep(566.,601.,P.x));
float band=1.-smoothstep(width+1.,width+12.,abs(dz));
return float3(smoothstep(-width,width,dz),forward,span*band*smoothstep(290.,318.,P.y));
""", P=p)
    field = custom("Rest-space rolled paint normal", """
float3 side=normalize(float3(lerp(.065,.155,S.y),1.,.015));
float3 top=normalize(float3(lerp(.15,.30,S.y),lerp(.645,.59,S.y),.765));
return normalize(lerp(side,top,S.x));
""", S=profile)
    tangent = edit.create_material_expression(mat, u.MaterialExpressionTransform)
    tangent.set_editor_property("transform_source_type", u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    tangent.set_editor_property("transform_type", u.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    assert edit.connect_material_expressions(field, "", tangent, "")
    output = custom(label, """
float weight=S.z*smoothstep(.62,.84,T.z);
return normalize(N+weight*(normalize(T)-float3(0.,0.,1.)));
""", S=profile, T=tangent, N=orig)
    assert edit.connect_material_property(output, "", prop)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat, False)
    for asset in (base_mi, side_mi):
        mi = lib.load_asset(asset)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi, False)

mi = lib.load_asset(side_mi)
assert mi.parent.get_path_name().split(".")[0] == base_mi
assert mi.parent.parent == mat
assert edit.get_material_property_input_node(mat, prop).get_editor_property("description") == label
(dest / (phase+".json")).write_text(json.dumps(dict(material=master, normal=label, instance=side_mi)))
