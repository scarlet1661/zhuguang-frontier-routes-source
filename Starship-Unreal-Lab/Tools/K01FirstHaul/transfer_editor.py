"""Build the chart case and under-glaze panel in the isolated Unreal import host."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ['FIRST_HAUL_PRINT']) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'IsolatedTransfer').read_text()=='986'
folder='/Game/FirstHaulPrint'
lib=U.EditorAssetLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
def texture(name,ui=True):
    task=U.AssetImportTask()
    task.filename=str(root/(name+'.png'))
    task.destination_path=folder
    task.automated=True
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+'/'+name)
    assert isinstance(tex,U.Texture2D)
    for k,v in dict(srgb=True,compression_no_alpha=name!='T_Crown',never_stream=True,
                    compression_settings=U.TextureCompressionSettings.TC_EDITOR_ICON if ui else U.TextureCompressionSettings.TC_BC7,
                    mip_gen_settings=U.TextureMipGenSettings.TMGS_NO_MIPMAPS if ui else U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                    address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP).items():
        tex.set_editor_property(k,v)
    if ui:tex.set_editor_property('filter',U.TextureFilter.TF_BILINEAR)
    assert lib.save_loaded_asset(tex,False)
    return tex
for plate in ['Crown','Eclipse','Haven','Relay','Meadow','Agri','Mines','Outer']:
    texture('T_'+plate)
mural=texture('T_Mural',False)
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_Haven',folder,U.Material,U.MaterialFactoryNew())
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
here=node(U.MaterialExpressionLocalPosition,-1470,-90)
transfer=node(U.MaterialExpressionTextureObject,-1470,112,texture=mural,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
params=dict(Pos=here,InkMap=transfer)
code="""
  // Rim, edge break and shadow belong to the existing deep-drawn metal skin.
  // Project on its flat field only. Origin is the forward bulkhead's datum.
  float2 cm=float2(Pos.y-253.,151.-Pos.z);
  float2 size=float2(41.45,48.34);
  float2 p=abs(cm)-size+2.92;
  float edge=length(max(p,0.))+min(max(p.x,p.y),0.)-2.92;
  float2 uv=cm/(size*2.)+.50;
  float aa=clamp(fwidth(edge)*.565,.016,1.48);
  float fill=1.-smoothstep(-aa,aa,edge);
  float rail=(1.-smoothstep(.086-aa,.086+aa,abs(edge-.60)));
  float3 iv=float3(.589,.565,.478);
  float3 deco=Texture2DSample(InkMap,InkMapSampler,uv).rgb;
  float body=abs(Pos.x-406.935)<.38 ? 1. : 0.;
  float3 coat=lerp(iv, float3(.406,.286,.137),rail*body);
  float3 base=lerp(coat, deco*.888+iv*.020,fill*body);
  float finish=.452-.098*fill*body+.016*sin(cm.x*5.85+.10*cm.y)*sin(cm.y*6.41-.22*cm.x);
  return float4(base,finish);
"""
used=params
coat=node(U.MaterialExpressionCustom,-825,10,code=code,output_type=U.CustomMaterialOutputType.CMOT_FLOAT4,
          inputs=[inc(k) for k in used])
for k,x in used.items():link(x,coat,k)
for color,plug,y in ((True,U.MaterialProperty.MP_BASE_COLOR,-151),(False,U.MaterialProperty.MP_ROUGHNESS,172)):
    m=node(U.MaterialExpressionComponentMask,-364,y,r=color,g=color,b=color,a=not color)
    link(coat,m,'');wire(m,plug)
me.recompile_material(mat)
assert lib.save_loaded_asset(mat,False)
(root/'transfer.ok').write_text(mat.get_name())
