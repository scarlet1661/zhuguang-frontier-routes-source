"""Cook with the private host only. Do not import any meshes or base assets."""
import os
from pathlib import Path
import unreal as U

root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ['FIRST_HAUL_PLANTS']) and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert (root/'Surveying').read_text()=='973'
folder='/Game/FirstHaulCatchments'
lib=U.EditorAssetLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
me=U.MaterialEditingLibrary
mp=U.MaterialProperty
ms=U.MaterialSamplerType

def tile(name,normal=False,linear=False):
    task=U.AssetImportTask()
    task.filename=str(root/(name+'.png'));task.destination_path=folder;task.automated=True
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+'/'+name)
    assert isinstance(tex,U.Texture2D)
    kind=U.TextureCompressionSettings
    border=U.TextureAddress.TA_WRAP if name=='T_Vapour' else U.TextureAddress.TA_CLAMP
    for key,value in dict(compression_settings=kind.TC_NORMALMAP if normal else (kind.TC_MASKS if linear else kind.TC_DEFAULT),
                          srgb=not linear and not normal,compression_no_alpha=True,
                          mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                          never_stream=True,address_x=border,address_y=border).items():
        tex.set_editor_property(key,value)
    assert lib.save_loaded_asset(tex,False)
    return tex
def make(key,paint,deck=False,leaf=False):
    mat=tools.create_asset(key,folder,U.Material,U.MaterialFactoryNew())
    assert mat
    mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if leaf else U.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('two_sided',leaf)
    def node(kind,x,y,**props):
        v=me.create_material_expression(mat,kind,x,y)
        for k,p in props.items():v.set_editor_property(k,p)
        return v
    def link(src,dst,pin='',out=''):
        assert me.connect_material_expressions(src,out,dst,pin),(src,dst,pin,out)
    def wire(src,slot,out=''):
        assert me.connect_material_property(src,out,slot)
    def rgb(k,color,y):
        return node(U.MaterialExpressionVectorParameter,-1050,y,parameter_name=k,default_value=U.LinearColor(*color,1))
    color=node(U.MaterialExpressionTextureSample,-1088,0,texture=tile(paint,linear=leaf),
               sampler_type=ms.SAMPLERTYPE_MASKS if leaf else ms.SAMPLERTYPE_COLOR)
    if deck:
        ps=U.MaterialPositionTransformSource
        loc=node(U.MaterialExpressionTransformPosition,-1700,0,transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD,transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
        link(node(U.MaterialExpressionWorldPosition,-1950,0),loc)
        param=U.CustomInput();param.set_editor_property('input_name','Here')
        uv=node(U.MaterialExpressionCustom,-1440,0,code='return Here.xy/float2(14100.,12100.)+0.5;',inputs=[param],
                output_type=U.CustomMaterialOutputType.CMOT_FLOAT2)
        link(loc,uv,'Here');link(uv,color,'UVs')
    if leaf:
        base=node(U.MaterialExpressionMultiply,-566,0)
        link(color,base,'A','RGB');link(rgb('Tint',(.16,.238,.082),341),base,'B')
        wire(base,mp.MP_BASE_COLOR)
        trans=node(U.MaterialExpressionMultiply,-336,258,const_b=.642)
        link(base,trans,'A');wire(trans,mp.MP_SUBSURFACE_COLOR)
        wire(rgb('Emission',(0.,0.,0.),535),mp.MP_EMISSIVE_COLOR)
        norm=node(U.MaterialExpressionTextureSample,-537,614,texture=tile('T_Rib',normal=True),sampler_type=ms.SAMPLERTYPE_NORMAL)
        wire(norm,mp.MP_NORMAL,'RGB')
    elif deck:
        wire(color,mp.MP_BASE_COLOR,'RGB')
    else:
        # Extinction and the diffuse sky contribution both depend on true view
        # depth. Keep the mine dry. The air of the river valley lifts midtones.
        dry=key=='M_Quarry'
        inp=U.CustomInput();inp.set_editor_property('input_name','Dist')
        weight=node(U.MaterialExpressionCustom,-781,270,
            code='return min(0.68,1.-exp(-max(0.,Dist-24000.)/'+('1760000.' if dry else '628000.')+'));',
            inputs=[inp],output_type=U.CustomMaterialOutputType.CMOT_FLOAT1)
        link(node(U.MaterialExpressionPixelDepth,-1070,326),weight,'Dist')
        sky=rgb('Inscatter',(.116,.092,.076) if dry else (.142,.198,.259),662)
        haze=node(U.MaterialExpressionMultiply,-287,437)
        link(sky,haze,'A');link(weight,haze,'B')
        wire(haze,mp.MP_EMISSIVE_COLOR)
        base=node(U.MaterialExpressionMultiply,-298,62)
        keep=node(U.MaterialExpressionOneMinus,-593,284)
        link(weight,keep);link(keep,base,'B');link(color,base,'A','RGB')
        wire(base,mp.MP_BASE_COLOR)
    wire(node(U.MaterialExpressionConstant,-328,-129,r=.466 if leaf else .78 if deck else .867),mp.MP_ROUGHNESS)
    wire(node(U.MaterialExpressionConstant,-335,-217,r=.279 if leaf else .29),mp.MP_SPECULAR)
    me.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
make('M_Farmland','T_Alluvium')
make('M_Quarry','T_Escarpment')
make('M_MineApron','T_Shiji',True)
make('M_RiverApron','T_Qinghe',True)
make('M_Produce','T_Lamina',False,True)

def air():
    # The position of the existing planet-relative component defines the ray.
    mat=tools.create_asset('M_Convective',folder,U.Material,U.MaterialFactoryNew())
    assert mat
    for k,v in dict(two_sided=True,blend_mode=U.BlendMode.BLEND_TRANSLUCENT,
                    shading_model=U.MaterialShadingModel.MSM_UNLIT,
                    use_translucency_vertex_fog=False).items():
        mat.set_editor_property(k,v)
    def node(kind,x,y,**values):
        out=me.create_material_expression(mat,kind,x,y)
        for k,v in values.items():out.set_editor_property(k,v)
        return out
    def param(kind,**values):
        out=kind()
        for k,v in values.items():out.set_editor_property(k,v)
        return out
    tex=tile('T_Banks',linear=True)
    expr={'Banks':node(U.MaterialExpressionTextureObject,-926,0,texture=tex,sampler_type=ms.SAMPLERTYPE_MASKS)}
    expr['Vapour']=node(U.MaterialExpressionTextureObject,-932,-336,texture=tile('T_Vapour',linear=True),sampler_type=ms.SAMPLERTYPE_MASKS)
    ps=U.MaterialPositionTransformSource
    for y,k,kind in [(305,'AirPosition',U.MaterialExpressionWorldPosition),(611,'AirEye',U.MaterialExpressionCameraPositionWS)]:
        pos=node(kind,-1652,y)
        local=node(U.MaterialExpressionTransformPosition,-1151,y,transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD,transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
        assert me.connect_material_expressions(pos,'',local,'')
        expr[k]=local
    tag=U.CustomMaterialOutputType
    ray=node(U.MaterialExpressionCustom,-448,0,code=(root/'ValleyAir.hlsl').read_text('utf-8'),
        inputs=[param(U.CustomInput,input_name=k)for k in expr],
        additional_outputs=[param(U.CustomOutput,output_name='AirOpacity',output_type=tag.CMOT_FLOAT1)],
        output_type=tag.CMOT_FLOAT3)
    for k,n in expr.items():assert me.connect_material_expressions(n,'',ray,k)
    assert me.connect_material_property(ray,'',mp.MP_EMISSIVE_COLOR)
    assert me.connect_material_property(ray,'AirOpacity',mp.MP_OPACITY)
    me.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
air()
