"""Run only in the isolated editor with NullRHI."""
import json, os, traceback
from pathlib import Path
import unreal as U

root=Path(U.Paths.project_dir()).resolve()
assert os.environ.get("WAYFARER_STARS_FIXED")=="MAIN279" and root.name=="20261029-200714-340daa6c"
assert "-nullrhi" in U.SystemLibrary.get_command_line().lower()
folder="/Game/World279/Materials"
asset=folder+"/M_InertialStars"
atlas="/Game/World261/R9aa674b2/Textures/T_W01_StarField_equirect"
phase=os.environ["WAYFARER_STARS_PHASE"]
library=U.MaterialEditingLibrary
result={"passed":False,"mode":phase}
def node(cls, **properties):
    item=library.create_material_expression(mat,cls)
    for key,value in properties.items():item.set_editor_property(key,value)
    return item
try:
    texture=U.load_asset(atlas)
    assert isinstance(texture,U.Texture2D) and texture.get_editor_property("srgb")
    assert texture.get_editor_property("address_x")==U.TextureAddress.TA_WRAP
    assert texture.get_editor_property("address_y")==U.TextureAddress.TA_CLAMP
    if phase=="create":
        assert not U.EditorAssetLibrary.does_asset_exist(asset)
        mat=U.AssetToolsHelpers.get_asset_tools().create_asset("M_InertialStars",folder,U.Material,U.MaterialFactoryNew())
        mat.set_editor_property("blend_mode",U.BlendMode.BLEND_ADDITIVE)
        mat.set_editor_property("two_sided",True)
        mat.set_editor_property("shading_model",U.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("disable_depth_test",False)
        pin={"Atlas":node(U.MaterialExpressionTextureObject,texture=texture,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR),
             "Position":node(U.MaterialExpressionWorldPosition),"Eye":node(U.MaterialExpressionCameraPositionWS),
             "Gain":node(U.MaterialExpressionScalarParameter,parameter_name="Gain",default_value=.5)}
        for i,key in enumerate(("SystemX","SystemY","SystemZ")):
            pin[key]=node(U.MaterialExpressionVectorParameter,parameter_name=key,default_value=U.LinearColor(*(float(i==j) for j in range(3)),1.))
        inputs=[]
        for key in pin:
            port=U.CustomInput();port.set_editor_property("input_name",key);inputs.append(port)
        shader=node(U.MaterialExpressionCustom,inputs=inputs,code=(root/"Input279/Stars.hlsl").read_text("utf-8"),
                    output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,description="Directional stellar atlas")
        for key,source in pin.items():
            assert library.connect_material_expressions(source,"RGB" if key.startswith("System") else "",shader,key)
        assert library.connect_material_property(shader,"",U.MaterialProperty.MP_EMISSIVE_COLOR)
        assert library.connect_material_property(node(U.MaterialExpressionConstant,r=1.),"",U.MaterialProperty.MP_OPACITY)
        library.recompile_material(mat)
        assert U.EditorAssetLibrary.save_loaded_asset(mat,False)
    mat=U.load_asset(asset)
    assert mat.get_editor_property("blend_mode")==U.BlendMode.BLEND_ADDITIVE and not mat.get_editor_property("disable_depth_test")
    assert mat.get_editor_property("two_sided") and mat.get_editor_property("shading_model")==U.MaterialShadingModel.MSM_UNLIT
    shader=library.get_material_property_input_node(mat,U.MaterialProperty.MP_EMISSIVE_COLOR)
    assert isinstance(shader,U.MaterialExpressionCustom)
    inputs=library.get_inputs_for_material_expression(mat,shader)
    assert [p.get_editor_property("texture") for p in inputs if isinstance(p,U.MaterialExpressionTextureObject)]==[texture]
    assert shader.get_editor_property("code")== (root/"Input279/Stars.hlsl").read_text("utf-8")
    result.update(passed=True,asset=asset,atlas=atlas,additive=True,depthTest=True,textureConnectedToEmissive=True)
except Exception:
    result["error"]=traceback.format_exc()
finally:
    (root/"Input279"/(phase+".json")).write_text(json.dumps(result,indent=2),"utf8")
if not result["passed"]:raise RuntimeError(result["error"])
