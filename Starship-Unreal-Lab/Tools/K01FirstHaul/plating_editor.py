"""Build the original station coating for the isolated player and capture clients."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ['FIRST_HAUL_PLATING']) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'IsolatedPlating').read_text()=='988'
folder='/Game/FirstHaulPlating'
lib=U.EditorAssetLibrary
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
    for k,v in dict(srgb=False,compression_no_alpha=True,never_stream=True,compression_settings=compression,
                    mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                    address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_WRAP).items():
        tex.set_editor_property(k,v)
    assert lib.save_loaded_asset(tex,False)
    return tex
sheet=texture('T_Rolled',U.TextureCompressionSettings.TC_MASKS)
peel=texture('T_Peel',U.TextureCompressionSettings.TC_NORMALMAP)
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_Structural',folder,U.Material,U.MaterialFactoryNew())
assert mat
mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
mat.set_editor_property('two_sided',False)
def node(kind,x,y,**opts):
    v=me.create_material_expression(mat,kind,x,y)
    for k,p in opts.items():v.set_editor_property(k,p)
    return v
def link(src,dst,pin,out=''):
    assert me.connect_material_expressions(src,out,dst,pin),(src,dst,pin,out)
def wire(v,p):
    assert me.connect_material_property(v,'',p)
def inc(name):
    value=U.CustomInput()
    value.set_editor_property('input_name',name)
    return value
def scalar(name,value,y):
    return node(U.MaterialExpressionScalarParameter,-1270,y,parameter_name=name,default_value=value)
def rgb(name,clr,y):
    return node(U.MaterialExpressionVectorParameter,-1270,y,parameter_name=name,default_value=U.LinearColor(*clr,1))
uv=node(U.MaterialExpressionTextureCoordinate,-1650,-310)
pt=node(U.MaterialExpressionTextureCoordinate,-1270,-156,coordinate_index=1)
extent=node(U.MaterialExpressionTextureCoordinate,-1270,-45,coordinate_index=2)
grain=node(U.MaterialExpressionTextureObjectParameter,-1270,95,parameter_name='Mill',
           texture=sheet,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
tint=rgb('Tint',(.2,.2,.2),327)
metal=scalar('Metallic',.27,555)
rough=scalar('Roughness',.59,720)
glow=rgb('Emission',(0,0,0),913)
params={'UV0m':uv,'CentreCm':pt,'LimitsCm':extent,'FilmStock':grain,'Coat':tint,'BaseRough':rough}
code="""
  // UV0 spans 1.3 metres. Keep the mill direction on a real local plate.
  float2 pos = UV0m*1.30;
  float3 mill = Texture2DSample(FilmStock,FilmStockSampler,pos*float2(.54,.548)).rgb - 0.5;
  float3 worn = Texture2DSample(FilmStock,FilmStockSampler,pos*.127+float2(.317,.621)).rgb - 0.5;
  float3 bath = Texture2DSample(FilmStock,FilmStockSampler,pos.yx*.038).rgb - 0.5;
  float2 left = max(0.0,LimitsCm-abs(CentreCm));
  float endCm = min(left.x,left.y);
  float minHalf = min(LimitsCm.x,LimitsCm.y);
  float stepCm = max(.45,max(fwidth(CentreCm.x),fwidth(CentreCm.y)));
  float reveal = 1.0-smoothstep(.10,1.9+stepCm*.42,endCm);
  float dirt = (1.0-smoothstep(0.,clamp(minHalf*.16,1.,18.),endCm))*smoothstep(1.,10.,minHalf);
  float edgeBite = saturate(1.07 - .079*stepCm)*reveal*smoothstep(.04,.36,worn.b+mill.b);
  float millStain = mill.g*.22+worn.g*.18;
  float patina= .957 + .248*bath.r+.236*worn.r+.16*mill.r+millStain*.42;
  float3 iron = float3(.287,.292,.271);
  float3 base = Coat.rgb*max(.42,patina-.26*dirt+.08*edgeBite);
  base += float3(.026,.015,.004)*saturate((bath.b+worn.b-.12)*2.)*dirt;
  float3 result = lerp(base,iron,edgeBite*.42);
  float finish = BaseRough+.18*mill.g+.22*worn.b+.15*bath.b+.076*dirt-.105*edgeBite;
  return float4(result,clamp(finish,.21,.94));
"""
used=params
coat=node(U.MaterialExpressionCustom,-825,10,code=code,output_type=U.CustomMaterialOutputType.CMOT_FLOAT4,
          inputs=[inc(k) for k in used])
for k,x in used.items():link(x,coat,k)
for color,plug,y in ((True,U.MaterialProperty.MP_BASE_COLOR,-151),(False,U.MaterialProperty.MP_ROUGHNESS,172)):
    m=node(U.MaterialExpressionComponentMask,-364,y,r=color,g=color,b=color,a=not color)
    link(coat,m,'');wire(m,plug)
uvn=node(U.MaterialExpressionTextureCoordinate,-880,492,coordinate_index=0,u_tiling=.711,v_tiling=.711)
normal=node(U.MaterialExpressionTextureSample,-431,420,texture=peel,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
link(uvn,normal,'UVs')
assert me.connect_material_property(normal,'RGB',U.MaterialProperty.MP_NORMAL)
wire(metal,U.MaterialProperty.MP_METALLIC)
wire(glow,U.MaterialProperty.MP_EMISSIVE_COLOR)
me.recompile_material(mat)
assert lib.save_loaded_asset(mat,False)
(root/'plating.ok').write_text(mat.get_name())
