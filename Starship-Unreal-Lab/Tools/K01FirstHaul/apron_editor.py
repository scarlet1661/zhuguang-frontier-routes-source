"""Build the original station coating for the isolated player and capture clients."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ['FIRST_HAUL_APRON']) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'Isolation985').read_text()=='985'
folder='/Game/FirstHaulApron'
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
    for k,v in dict(srgb=False,compression_no_alpha=name!="T_FlightDeck",never_stream=True,compression_settings=compression,
                    mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                    address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_WRAP).items():
        tex.set_editor_property(k,v)
    assert lib.save_loaded_asset(tex,False)
    return tex
fields=texture('T_FlightDeck',U.TextureCompressionSettings.TC_BC7)
sheet=texture('T_Scale',U.TextureCompressionSettings.TC_MASKS)
peel=texture('T_Cast',U.TextureCompressionSettings.TC_NORMALMAP)
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_Apron',folder,U.Material,U.MaterialFactoryNew())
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
pt=node(U.MaterialExpressionLocalPosition,-1784,-234)
ax=rgb('Along',(1,0,0),-8)
ay=rgb('Across',(0,1,0),146)
off=rgb('From',(0,0,0),296)
accent=rgb('Ochre',(.95,.436,.063),456)
def calc(links,code,x,y,otype):
    result=node(U.MaterialExpressionCustom,x,y,code=code,output_type=otype,
                inputs=[inc(k) for k in links])
    for k,v in links.items():link(v,result,k)
    return result
coord=calc(dict(Pos=pt,Xcm=ax,Ycm=ay,Offset=off),"""
    float2 m=float2(dot(Xcm.xyz,Pos.xyz),dot(Ycm.xyz,Pos.xyz))+Offset.xy;
    return m*float2(1./9600.,1./4800.)+.5;
""",-902,-36,U.CustomMaterialOutputType.CMOT_FLOAT2)
def image(asset,colour,y):
    return node(U.MaterialExpressionTextureObject,-672,y,texture=asset,sampler_type=colour)
plate=image(fields,U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,211)
hot=image(sheet,U.MaterialSamplerType.SAMPLERTYPE_MASKS,463)
coat=calc(dict(Hall=coord,DeckMap=plate,DetailMap=hot,Lead=accent),"""
    float4 face=Texture2DSample(DeckMap,DeckMapSampler,Hall);
    float2 p=(Hall-.5)*float2(96.,48.);
    float3 m=Texture2DSample(DetailMap,DetailMapSampler,p/2.42).rgb-.449;
    float3 w=Texture2DSample(DetailMap,DetailMapSampler,p.yx*.087+float2(.06,.68)).rgb-.448;
    float albedo=pow(max(face.r,.054),2.21);
    float shine=face.g+.149*m.g+.15*w.g+.045*m.b;
    float bare=1.-smoothstep(.36,.485,face.a);
    float3 cold=lerp(float3(.812,.958,1.012),float3(.93,.958,.927),smoothstep(.36,.77,face.r));
    float3 base=cold*albedo;
    float3 pigment=Lead.rgb*(.202+.818*albedo);
    base=lerp(base,pigment,face.b);
    base*=max(.33,1.+.28*m.r+.289*w.r+.091*m.b-.232*bare);
    return float4(base,clamp(shine+.073*bare,.285,.815));
""",-180,24,U.CustomMaterialOutputType.CMOT_FLOAT4)
for col,prop,y in ((True,U.MaterialProperty.MP_BASE_COLOR,-207),(False,U.MaterialProperty.MP_ROUGHNESS,12)):
    mask=node(U.MaterialExpressionComponentMask,128,y,r=col,g=col,b=col,a=not col)
    link(coat,mask,'');wire(mask,prop)
relief=node(U.MaterialExpressionTextureSample,64,399,texture=peel,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
link(coord,relief,'UVs')
assert me.connect_material_property(relief,'RGB',U.MaterialProperty.MP_NORMAL)
wire(scalar('Metallic',.269,736),U.MaterialProperty.MP_METALLIC)
me.recompile_material(mat)
assert lib.save_loaded_asset(mat,False)
(root/'apron.ok').write_text(mat.get_name())
