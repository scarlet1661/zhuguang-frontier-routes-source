"""Build the two sky objects in a disposable editor host; never touch project Content."""
from pathlib import Path
import os
import unreal as U
host=Path(U.Paths.project_dir()).resolve()
assert (host/'OnlyW01.catalogue').is_file() and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert os.environ['FIRST_HAUL_SKY']==str(host)
lib=U.EditorAssetLibrary
me=U.MaterialEditingLibrary
folder='/Game/FirstHaulSky'
def texture(name):
    task=U.AssetImportTask()
    task.filename=str(host/(name+'.png'))
    task.destination_path=folder
    task.automated=True
    U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+'/'+name)
    for k,v in dict(srgb=False,compression_no_alpha=False,never_stream=True,
                    compression_settings=U.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,
                    filter=U.TextureFilter.TF_BILINEAR,mip_gen_settings=U.TextureMipGenSettings.TMGS_NO_MIPMAPS,
                    address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_CLAMP).items():
        tex.set_editor_property(k,v)
    assert lib.save_loaded_asset(tex,False)
    return tex
tex=texture('T_W01_Angular')
mat=U.AssetToolsHelpers.get_asset_tools().create_asset('M_W01_Angular',folder,U.Material,U.MaterialFactoryNew())
for k,v in dict(blend_mode=U.BlendMode.BLEND_ADDITIVE,shading_model=U.MaterialShadingModel.MSM_UNLIT,
                two_sided=True,disable_depth_test=False).items():mat.set_editor_property(k,v)
def node(t,**properties):
    expr=me.create_material_expression(mat,t)
    for k,v in properties.items():expr.set_editor_property(k,v)
    return expr
args=dict(Atlas=node(U.MaterialExpressionTextureObject,texture=tex,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
          Position=node(U.MaterialExpressionWorldPosition),Eye=node(U.MaterialExpressionCameraPositionWS),
          Gain=node(U.MaterialExpressionScalarParameter,parameter_name='Gain',default_value=1.))
for i,name in enumerate(('SystemX','SystemY','SystemZ')):
    args[name]=node(U.MaterialExpressionVectorParameter,parameter_name=name,
                    default_value=U.LinearColor(*(float(i==j) for j in range(3)),1.))
if (host/'T_W01_Veil.png').exists():
    args['Veil']=node(U.MaterialExpressionTextureObject,texture=texture('T_W01_Veil'),
                      sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
pins=[]
for name in args:
    pin=U.CustomInput()
    pin.set_editor_property('input_name',name)
    pins.append(pin)
sample=node(U.MaterialExpressionCustom,code=(host/'field.hlsl').read_text(encoding='utf-8'),inputs=pins,
            output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,description='System-space W01 point spread')
for k,v in args.items():
    assert me.connect_material_expressions(v,'RGB' if k.startswith('System') else '',sample,k)
assert me.connect_material_property(sample,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
assert me.connect_material_property(node(U.MaterialExpressionConstant,r=1.),'',U.MaterialProperty.MP_OPACITY)
me.recompile_material(mat)
assert lib.save_loaded_asset(mat,False)
(host/'imported.ok').write_text('W01',encoding='utf8')
