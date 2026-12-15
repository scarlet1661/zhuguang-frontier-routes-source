# Evaluated inside the isolated plating editor commandlet.
goods={}
for name,(key,repeat,color,sheen,mix) in stock.items():
    if key not in goods:
        goods[key]=(texture('T_Way'+key+'Mask',U.TextureCompressionSettings.TC_MASKS),
                    texture('T_Way'+key+'Relief',U.TextureCompressionSettings.TC_NORMALMAP))
    plate,relief=goods[key]
    mat=tools.create_asset('M_Way'+name,folder,U.Material,U.MaterialFactoryNew())
    assert mat
    mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv=node(U.MaterialExpressionTextureCoordinate,-1640,0,coordinate_index=0,u_tiling=repeat,v_tiling=repeat)
    mask=node(U.MaterialExpressionTextureSample,-1070,-500,texture=plate,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    depth=node(U.MaterialExpressionTextureSample,-770,501,texture=relief,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(uv,mask,'UVs')
    link(uv,depth,'UVs')
    for i,(channel,value,port) in enumerate((
        ('R',rgb('Tint',color,-421),U.MaterialProperty.MP_BASE_COLOR),
        ('G',scalar('Roughness',sheen,-67),U.MaterialProperty.MP_ROUGHNESS),
        ('B',scalar('Metallic',mix,301),U.MaterialProperty.MP_METALLIC))):
        op=node(U.MaterialExpressionMultiply,-361,i*236-340)
        link(mask,op,'A',channel)
        link(value,op,'B')
        wire(op,port)
    assert me.connect_material_property(depth,'RGB',U.MaterialProperty.MP_NORMAL)
    me.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
