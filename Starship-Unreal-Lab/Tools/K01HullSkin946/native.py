"""Unify the lighting across the two cheek surfaces, retaining the metal return."""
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
lib,edit,prop = ue.EditorAssetLibrary,ue.MaterialEditingLibrary,ue.MaterialProperty
if phase=="create":
    task = ue.AssetImportTask()
    task.filename = str(dest/(mask_name+".png"))
    task.destination_path = root
    task.destination_name = mask_name
    task.automated = task.replace_existing = True
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
mask = lib.load_asset(root+"/"+mask_name)
assert not mask.srgb and mask.compression_settings==ue.TextureCompressionSettings.TC_MASKS
mat = lib.load_asset(root+"/M_K01_ShoulderSkin")


def graph(output):
    pending = [edit.get_material_property_input_node(mat,output)]
    found = {}
    while pending:
        n = pending.pop()
        if n and n.get_path_name() not in found:
            found[n.get_path_name()] = n
            pending.extend(edit.get_inputs_for_material_expression(mat,n))
    return list(found.values())


def custom(label,code,inputs):
    n = edit.create_material_expression(mat,ue.MaterialExpressionCustom)
    n.set_editor_property("description",label)
    n.set_editor_property("code",code)
    n.set_editor_property("output_type",ue.CustomMaterialOutputType.CMOT_FLOAT3)
    args = []
    for name in inputs:
        arg = ue.CustomInput()
        arg.set_editor_property("input_name",name)
        args.append(arg)
    n.set_editor_property("inputs",args)
    for name,src in inputs.items():
        assert edit.connect_material_expressions(src,"",n,name)
    return n


nodes = graph(prop.MP_BASE_COLOR)
descriptions = {n.get_editor_property("description"):n for n in nodes if isinstance(n,ue.MaterialExpressionCustom)}
relief = descriptions["Pressed lap joint and exposed rim"]
q = descriptions["Rest stations of formed shoulder"]
role = next(n for n in nodes if isinstance(n,ue.MaterialExpressionScalarParameter)
            and str(n.get_editor_property("parameter_name"))=="SkinTop")
window = ("smoothstep(-951.,-922.,Q.x)*(1.-smoothstep(-860.,-833.,Q.x))"
          "*smoothstep(105.,145.,Q.z)*(1.-smoothstep(226.,250.,Q.z))"
          "*smoothstep(595.,622.,abs(Q.y))")
label = "Louvre cheek tangent continuity"
if phase=="create":
    code = relief.get_editor_property("code")
    before = recipe["before"]
    for token in before.values():
        assert code.count(token)==1
    prefix = ("float cornerTop="+before["height"]+"; "
              "float cornerSlope=122.+(Q.x+912.)*(74./76.)+19.*length(float2(1.,74./76.)); "
              "float blend=max(12.-abs(cornerTop-cornerSlope),0.); "
              "float cornerHeight=min(cornerTop,cornerSlope)-blend*blend/48.; "
              "float gauge=length(float2(1.,(74./76.)*saturate(.5+(cornerTop-cornerSlope)/24.))); ")
    code = code.replace("Q.z-"+before["height"],"(Q.z-cornerHeight)/gauge")
    code = code.replace("float d=",prefix+"float d=").replace(before["reach"],recipe["after"]["reach"])
    code = code.replace("g*=reach*(1.-smoothstep(8.,12.,abs(d)));",
                        "g*=lerp(reach*(1.-smoothstep(8.,12.,abs(d))),1.,"+window+");")
    relief.set_editor_property("code",code)
    current = edit.get_material_property_input_node(mat,prop.MP_NORMAL)
    assert current.get_editor_property("description")=="Pressed skin over stock paint normal"
    field = custom("Louvre cheek rest normal",
                   "return normalize(float3(lerp(-.10,.335,smoothstep(-941.,-839.,Q.x)),sign(Q.y),.025));",
                   {"Q":q})
    tangent = edit.create_material_expression(mat,ue.MaterialExpressionTransform)
    tangent.set_editor_property("transform_source_type",ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    tangent.set_editor_property("transform_type",ue.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    assert edit.connect_material_expressions(field,"",tangent,"")
    surface = custom(label,"float w=(1.-step(.5,Top))*("+window+")*smoothstep(.95,.987,Target.z); "
                     "return normalize(Base+w*(Target-float3(0.,0.,1.)));",
                     {"Base":current,"Target":tangent,"Q":q,"Top":role})
    assert edit.connect_material_property(surface,"",prop.MP_NORMAL)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False) and lib.save_loaded_asset(mask,False)
surface = edit.get_material_property_input_node(mat,prop.MP_NORMAL)
assert surface.get_editor_property("description")==label
code = relief.get_editor_property("code")
assert "(Q.z-cornerHeight)/gauge" in code and recipe["after"]["reach"] in code
(dest/(phase+".json")).write_text(json.dumps(dict(relief=code,normal=surface.get_editor_property("code"),
    material=mat.get_path_name(),mask=mask.get_path_name())))
