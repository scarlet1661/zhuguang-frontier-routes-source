"""Fixed MAIN578 two-scale rock graph, for the isolated native importer only.

UV/normal port follows normal_convention.py. This module does not import assets,
run the editor, save packages, or accept arbitrary graph recipes.
"""
import math


def build(material, recipe, textures):
    import unreal as u
    from pathlib import Path
    import os
    host=Path(os.environ['WF561_LAB'])/'Automation/Work/Release382Assets'
    assert Path(u.Paths.project_dir()).resolve()==host.resolve()
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    assert material.get_path_name().startswith('/Game/World428/RockMaterial578/Materials/')
    assert recipe['schema']=='r8-material-recipe/1'
    pr=recipe['parameters']
    required={'DetailTiling','SecondTiling','SecondRotationDeg','SecondOffset','SecondWeight',
              'ToneAmount','CrackDarken','MacroNormal','DetailNormal','DetailNormalCrack',
              'SecondNormal','CrackRough'}
    assert set(pr)==required, 'Frozen recipe changed: review before building'
    assert set(textures)=={'Macro','DetailBC','DetailN','DetailORM'}
    edit=u.MaterialEditingLibrary
    material.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
    material.set_editor_property('two_sided',False)
    material.set_editor_property('tangent_space_normal',True)
    nodes=[]
    def node(cls,**properties):
        n=edit.create_material_expression(material,cls)
        assert n
        for k,v in properties.items():n.set_editor_property(k,v)
        nodes.append(n)
        return (n,'')
    def output(n,pin):return (n[0],pin)
    def link(source,target,pin):
        assert edit.connect_material_expressions(source[0],source[1],target[0],pin),(source[1],pin)
    def scalar(value):return node(u.MaterialExpressionConstant,r=float(value))
    def parameter(name):return node(u.MaterialExpressionScalarParameter,parameter_name=name,default_value=float(pr[name]))
    def binary(cls,a,b):
        n=node(cls);link(a,n,'A');link(b,n,'B');return n
    def add(a,b):return binary(u.MaterialExpressionAdd,a,b)
    def sub(a,b):return binary(u.MaterialExpressionSubtract,a,b)
    def mul(a,b):return binary(u.MaterialExpressionMultiply,a,b)
    def append(a,b):return binary(u.MaterialExpressionAppendVector,a,b)
    def mask(a,channel):
        n=node(u.MaterialExpressionComponentMask,r='R' in channel,g='G' in channel,b='B' in channel,a='A' in channel)
        link(a,n,'');return n
    def lerp(a,b,t):
        n=node(u.MaterialExpressionLinearInterpolate);link(a,n,'A');link(b,n,'B');link(t,n,'Alpha');return n
    def rotate(a,angle):
        c,s=scalar(math.cos(math.radians(angle))),scalar(math.sin(math.radians(angle)))
        x,y=mask(a,'R'),mask(a,'G')
        return append(sub(mul(c,x),mul(s,y)),add(mul(s,x),mul(c,y)))
    def to_other_uv(a):return append(mask(a,'R'),sub(one,mask(a,'G')))
    def sample(name,uv,sampler):
        n=node(u.MaterialExpressionTextureSampleParameter2D,parameter_name=name,
               texture=textures[name],sampler_type=sampler)
        link(uv,n,'UVs');return n

    zero,one,two=scalar(0),scalar(1),scalar(2)
    params={k:parameter(k) for k in sorted(required-{'SecondOffset','SecondRotationDeg'})}
    uv=node(u.MaterialExpressionTextureCoordinate,coordinate_index=0)
    source_uv=to_other_uv(uv)
    uv_primary=to_other_uv(mul(source_uv,params['DetailTiling']))
    offset=node(u.MaterialExpressionConstant2Vector,r=float(pr['SecondOffset'][0]),g=float(pr['SecondOffset'][1]))
    uv_secondary=to_other_uv(add(rotate(mul(source_uv,params['SecondTiling']),pr['SecondRotationDeg']),offset))
    macro=sample('Macro',uv,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    color_p=sample('DetailBC',uv_primary,u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    color_s=sample('DetailBC',uv_secondary,u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    normal_p=sample('DetailN',uv_primary,u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    normal_s=sample('DetailN',uv_secondary,u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    orm_p=sample('DetailORM',uv_primary,u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    orm_s=sample('DetailORM',uv_secondary,u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    crack=output(macro,'A')
    tone=add(one,mul(params['ToneAmount'],sub(mul(two,output(macro,'B')),one)))
    darken=sub(one,mul(params['CrackDarken'],crack))
    bc=mul(lerp(output(color_p,'RGB'),output(color_s,'RGB'),params['SecondWeight']),mul(tone,darken))

    # Macro is encoded linear RG; Normal samples are already signed by UE.
    macro_xy=mul(sub(mul(mask(output(macro,'RGB'),'RG'),two),one),params['MacroNormal'])
    primary_xy=mul(mask(output(normal_p,'RGB'),'RG'),add(params['DetailNormal'],mul(params['DetailNormalCrack'],crack)))
    secondary_xy=mul(rotate(mask(output(normal_s,'RGB'),'RG'),pr['SecondRotationDeg']),params['SecondNormal'])
    n=node(u.MaterialExpressionNormalize)
    link(append(add(macro_xy,add(primary_xy,secondary_xy)),one),n,'')
    rough=add(lerp(output(orm_p,'G'),output(orm_s,'G'),params['SecondWeight']),mul(params['CrackRough'],crack))
    rough=binary(u.MaterialExpressionMin,binary(u.MaterialExpressionMax,rough,scalar(.6)),scalar(.98))
    endpoints={u.MaterialProperty.MP_BASE_COLOR:bc,u.MaterialProperty.MP_NORMAL:n,
               u.MaterialProperty.MP_ROUGHNESS:rough,u.MaterialProperty.MP_METALLIC:zero,
               u.MaterialProperty.MP_AMBIENT_OCCLUSION:output(orm_p,'R')}
    for prop,src in endpoints.items():assert edit.connect_material_property(src[0],src[1],prop)
    assert len([x for x in nodes if isinstance(x,u.MaterialExpressionTextureSample)])==7
    edit.recompile_material(material)
    return dict(graphCreated=True,nodes=len(nodes),textureSamples=7,textureObjects=4,
                coordinatePort='sourceUV=(u,1-v); secondary UV +theta in source space; secondary normal +theta in UE space',
                imported=False,reopened=False,gpuVerified=False)
