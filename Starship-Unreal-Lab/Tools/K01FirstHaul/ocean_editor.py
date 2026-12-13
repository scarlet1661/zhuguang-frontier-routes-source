"""Construct the orbital discriminator in a private null-renderer host."""
from pathlib import Path
import unreal as U
import os
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ['FH_ORBIT_AIR']==str(ROOT) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
EA=U.EditorAssetLibrary;ME=U.MaterialEditingLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
def expr(m,c,**props):
    e=ME.create_material_expression(m,c)
    for k,v in props.items():e.set_editor_property(k,v)
    return e
def struct(c,**props):
    e=c()
    for k,v in props.items():e.set_editor_property(k,v)
    return e

folder='/Game/FirstHaulOcean'
def image(key,srgb,gray):
    job=U.AssetImportTask()
    job.filename=str(ROOT/(key+'.png'))
    job.destination_path=folder
    job.automated=True
    AT.import_asset_tasks([job])
    assert len(job.imported_object_paths)==1
    texture=EA.load_asset(folder+'/'+key)
    settings=U.TextureCompressionSettings
    texture.set_editor_property('compression_settings',settings.TC_GRAYSCALE if gray else settings.TC_DEFAULT if srgb else settings.TC_BC7)
    for k,v in dict(srgb=srgb,compression_no_alpha=True,never_stream=True,
                    filter=U.TextureFilter.TF_TRILINEAR,mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                    address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_CLAMP).items():
        texture.set_editor_property(k,v)
    assert EA.save_loaded_asset(texture,False)
    return texture
T=image('T_Shelf',True,False)
N=image('T_Frost',False,True)
F=image('T_Advection',False,False)
m=AT.create_asset('M_Orbit',folder,U.Material,U.MaterialFactoryNew())
m.set_editor_property('blend_mode',U.BlendMode.BLEND_MASKED)
m.set_editor_property('two_sided',True)
m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('opacity_mask_clip_value',.5)
nodes={};vectors=set()
for key in ('Agri','Moon','Giant','Night'):
    col=key!='Night'
    nodes[key]=expr(m,U.MaterialExpressionTextureObjectParameter,parameter_name=key,texture=T if col else N,
                    sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR if col else U.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
nodes['Fronts']=expr(m,U.MaterialExpressionTextureObject,texture=F,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
for i in range(4):
    defaults={'Direction'+str(i):[1,0,0]}
    if i<3:
        defaults.update({'Axis'+str(i)+str(j):v for j,v in enumerate(([1,0,0],[0,1,0],[0,0,1]))})
        defaults['Sun'+str(i)]=[1,0,0]
    for key,v in defaults.items():nodes[key]=expr(m,U.MaterialExpressionVectorParameter,parameter_name=key,default_value=U.LinearColor(*v,1));vectors.add(key)
    for key,value in [('Gap',.99),('Radius',.1),('Distance',1.)]:
        n=key+str(i);nodes[n]=expr(m,U.MaterialExpressionScalarParameter,parameter_name=n,default_value=value)
nodes['Position']=expr(m,U.MaterialExpressionWorldPosition)
nodes['Camera']=expr(m,U.MaterialExpressionCameraPositionWS)
custom=expr(m,U.MaterialExpressionCustom,code=(ROOT/'Reference.hlsl').read_text(encoding='utf8'),description='FirstHaul W01 cloud fronts and water reflectance',output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,
            inputs=[struct(U.CustomInput,input_name=k) for k in nodes],additional_outputs=[struct(U.CustomOutput,output_name='Mask',output_type=U.CustomMaterialOutputType.CMOT_FLOAT1)])
for key,e in nodes.items():assert ME.connect_material_expressions(e,'RGB' if key in vectors else '',custom,key),key
assert ME.connect_material_property(custom,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
assert ME.connect_material_property(custom,'Mask',U.MaterialProperty.MP_OPACITY_MASK)
ME.recompile_material(m);assert EA.save_loaded_asset(m,False)

(ROOT/'imported.ok').write_text('Orbit',encoding='utf8')
