"""Make a private opaque K-01 display parent, with a temporal mask in LCD space."""
from pathlib import Path
import os
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ["FIRST_HAUL_GLASS"]) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'IsolatedGlass').read_text()=='993'
folder='/Game/FirstHaulGlass'
lib=U.EditorAssetLibrary
me=U.MaterialEditingLibrary
mat=U.AssetToolsHelpers.get_asset_tools().create_asset('M_BridgeDigits',folder,U.Material,U.MaterialFactoryNew())
assert mat
for key,value in dict(two_sided=True,disable_depth_test=False,has_pixel_animation=True,
        shading_model=U.MaterialShadingModel.MSM_UNLIT,blend_mode=U.BlendMode.BLEND_OPAQUE).items():
    mat.set_editor_property(key,value)
def node(kind,x,y,**args):
    expr=me.create_material_expression(mat,kind,x,y)
    for key,value in args.items():expr.set_editor_property(key,value)
    return expr
black=lib.load_asset('/Engine/EngineResources/Black')
assert black
tex=node(U.MaterialExpressionTextureSampleParameter2D,-700,-150,parameter_name='ScreenTexture',texture=black,
    sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR if black.get_editor_property('srgb') else U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
# Match the original live LCD feed. No change to the glass, brightness, or face UV.
gain=node(U.MaterialExpressionScalarParameter,-700,100,parameter_name='ScreenActive',default_value=1.)
emit=node(U.MaterialExpressionMultiply,-360,-30)
assert me.connect_material_expressions(tex,'RGB',emit,'A')
assert me.connect_material_expressions(gain,'',emit,'B')
assert me.connect_material_property(emit,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
uv=node(U.MaterialExpressionTextureCoordinate,-740,350)
pin=U.CustomInput()
pin.set_editor_property('input_name','GlassUV')
mask=node(U.MaterialExpressionCustom,-490,350,inputs=[pin],output_type=U.CustomMaterialOutputType.CMOT_FLOAT1,
    code='return (1.0 - smoothstep(0.110, 0.120, GlassUV.y)) * smoothstep(0.235, 0.250, GlassUV.x);')
assert me.connect_material_expressions(uv,'',mask,'GlassUV')
out=node(U.MaterialExpressionTemporalResponsivenessOutput,-170,350)
pin,=me.get_material_expression_input_names(out)
assert me.connect_material_expressions(mask,'',out,str(pin))
me.recompile_material(mat)
assert me.get_num_material_expressions(mat)==6 and mat.get_editor_property('has_pixel_animation')
assert lib.save_loaded_asset(mat,False)
(root/'glass.ok').write_text('M_BridgeDigits')
