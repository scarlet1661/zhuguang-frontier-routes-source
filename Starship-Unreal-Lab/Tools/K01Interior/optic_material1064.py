"""Build the private moulded diffuser finish; use the opal emitter behind it for transmission."""
import unreal as ue


def create(root,finish):
    assert finish in ('Prism1064','Reeded1065','Laminate1079')
    assets=ue.AssetToolsHelpers.get_asset_tools()
    library=ue.EditorAssetLibrary
    edit=ue.MaterialEditingLibrary
    material=assets.create_asset('M_'+finish,root,ue.Material,ue.MaterialFactoryNew())
    material.set_editor_property('blend_mode',ue.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property('translucency_lighting_mode',ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    def node(cls,x,y):
        return edit.create_material_expression(material,cls,x,y)
    def scalar(value,prop,y):
        n=node(ue.MaterialExpressionConstant,-300,y)
        n.set_editor_property('r',value)
        edit.connect_material_property(n,'',prop)
    smoked=finish=='Laminate1079'
    tint=node(ue.MaterialExpressionConstant3Vector,-300,-250)
    tint.set_editor_property('constant',ue.LinearColor(.049,.106,.114,1) if smoked else ue.LinearColor(.28,.26,.22,1))
    edit.connect_material_property(tint,'',ue.MaterialProperty.MP_BASE_COLOR)
    scalar(.096 if smoked else .31,ue.MaterialProperty.MP_ROUGHNESS,-60)
    scalar(.5 if smoked else .45,ue.MaterialProperty.MP_SPECULAR,60)
    uv=node(ue.MaterialExpressionTextureCoordinate,-700,220)
    mask=node(ue.MaterialExpressionCustom,-400,190)
    entry=ue.CustomInput()
    entry.set_editor_property('input_name','LensUV')
    mask.set_editor_property('inputs',[entry])
    mask.set_editor_property('output_type',ue.CustomMaterialOutputType.CMOT_FLOAT1)
    mask.set_editor_property('description','Laminated cover, edge absorption' if smoked else 'Opal backing seen through the moulded rim')
    if smoked:
        profile='''float r=2.*length(LensUV-.5);
float rim=smoothstep(.86,1.,r);
float dust=smoothstep(.76,.98,r)*(1.-smoothstep(.10,.50,LensUV.y));
return .245+.58*rim*rim+.034*dust;'''
    elif finish=='Prism1064':
        profile="""float r=saturate(2.*length(LensUV-.5));
float shoulder=smoothstep(.24,1.,r);
return .13+.58*shoulder*shoulder+.13*smoothstep(.90,1.,r);"""
    else:
        profile="""float edge=abs(2.*LensUV.y-1.);
float ends=smoothstep(.85,.997,abs(2.*LensUV.x-1.));
float reed=.5+.5*cos(LensUV.y*37.6991);
float filtered=1.-smoothstep(.015,.08,fwidth(LensUV.y));
return saturate(.17+.50*edge*edge+.21*ends+.075*reed*filtered);"""
    mask.set_editor_property('code',profile)
    assert edit.connect_material_expressions(uv,'',mask,'LensUV')
    assert edit.connect_material_property(mask,'',ue.MaterialProperty.MP_OPACITY)
    edit.recompile_material(material)
    assert library.save_loaded_asset(material,False)
    mi=assets.create_asset('MI_'+finish,root,ue.MaterialInstanceConstant,ue.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,material)
    edit.update_material_instance(mi)
    assert library.save_loaded_asset(mi,False)
