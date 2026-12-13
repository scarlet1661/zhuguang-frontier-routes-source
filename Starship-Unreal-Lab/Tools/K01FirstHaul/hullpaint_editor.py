"""Create only the coating for the four already-mounted, pivot-local meshes."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ['K01_CARRIER']) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'Isolation984').read_text()=='984'
folder='/Game/FirstHaulCarrier'
lib=U.EditorAssetLibrary
me=U.MaterialEditingLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
def texture(name,compression):
    task=U.AssetImportTask()
    task.filename=str(root/(name+'.png'))
    task.destination_path=folder
    task.automated=True
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+'/'+name)
    assert isinstance(tex,U.Texture2D)
    for k,v in dict(srgb=False,compression_no_alpha=name=='T_Enamel',never_stream=True,
                    compression_settings=compression,mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                    address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_WRAP).items():
        tex.set_editor_property(k,v)
    assert lib.save_loaded_asset(tex,False)
    return tex
def struct(t,**pairs):
    r=t()
    for k,v in pairs.items():r.set_editor_property(k,v)
    return r
def vec(k,a,y):
    return expr(U.MaterialExpressionVectorParameter,-900,y,parameter_name=k,default_value=U.LinearColor(*a,1))
def expr(t,x,y,**pairs):
    r=me.create_material_expression(m,t,x,y)
    for k,v in pairs.items():r.set_editor_property(k,v)
    return r
m=tools.create_asset('M_Carrier',folder,U.Material,U.MaterialFactoryNew())
assert m
m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property('two_sided',False)
nodes=dict(Loc=expr(U.MaterialExpressionLocalPosition,-900,-502),Pivot=vec('DrawingOrigin',(0,0,0),-346),
           Base=vec('Prime',(.831,.82,.776),-162),
           Sheen=expr(U.MaterialExpressionScalarParameter,-900,15,parameter_name='Sheen',default_value=.55))
for idx,(pin,name) in enumerate((('Pigment','T_Carrier'),('Die','T_Stamp'),('Peel','T_Enamel'))):
    comp=U.TextureCompressionSettings.TC_MASKS if idx==2 else U.TextureCompressionSettings.TC_BC7
    samp=U.MaterialSamplerType.SAMPLERTYPE_MASKS if idx==2 else U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    nodes[pin]=expr(U.MaterialExpressionTextureObject,-900,169+idx*249,texture=texture(name,comp),sampler_type=samp)
tp=U.CustomMaterialOutputType
coat=expr(U.MaterialExpressionCustom,-401,-120,
          code=(root/'die.hlsl').read_text('utf8'),description='K-01  /  pressed skin and glass bead finish',
          output_type=tp.CMOT_FLOAT3,inputs=[struct(U.CustomInput,input_name=k) for k in nodes],
          additional_outputs=[struct(U.CustomOutput,output_name=k,output_type=tp.CMOT_FLOAT3 if k=='Mill' else tp.CMOT_FLOAT1) for k in ('Gloss','Substrate','Mill')])
for k,a in nodes.items():
    assert me.connect_material_expressions(a,'RGB' if k in ('Pivot','Base') else '',coat,k),k
for i,p in (('',U.MaterialProperty.MP_BASE_COLOR),('Gloss',U.MaterialProperty.MP_ROUGHNESS),('Substrate',U.MaterialProperty.MP_METALLIC)):
    assert me.connect_material_property(coat,i,p)
transform=expr(U.MaterialExpressionTransform,22,194,
               transform_source_type=U.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
               transform_type=U.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
assert me.connect_material_expressions(coat,'Mill',transform,'')
ton=expr(U.MaterialExpressionCustom,329,226,code='return normalize(float3(clamp(Delta.xy,-.55,.55),1.));',
         description='Preserve authored bevel and panel normals',output_type=tp.CMOT_FLOAT3,inputs=[struct(U.CustomInput,input_name='Delta')])
assert me.connect_material_expressions(transform,'',ton,'Delta')
assert me.connect_material_property(ton,'',U.MaterialProperty.MP_NORMAL)
me.recompile_material(m)
assert lib.save_loaded_asset(m,False)
(root/'carrier.ok').write_text('M_Carrier')
