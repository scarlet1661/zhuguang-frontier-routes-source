"""Fixed isolated material adapters for the unchanged MAIN237 author input."""
from pathlib import Path
import os,json,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_FLIGHT237_FIXED')=='MAIN237'
assert json.loads((ROOT/'flight237-marker.json').read_text())['task']=='MAIN237'
EA=U.EditorAssetLibrary;ML=U.MaterialEditingLibrary;AT=U.AssetToolsHelpers.get_asset_tools();BASE='/Game/Flight237'
RELOAD=os.environ['WAYFARER_FLIGHT237_PHASE']=='material-reload'
R=dict(task='MAIN237-materials',checks=[],completed=False,gpu=False,installed=False)
def ck(name,v):R['checks'].append(dict(name=name,passed=bool(v)))
def node(m,c,**props):
    n=ML.create_material_expression(m,c)
    for k,v in props.items():n.set_editor_property(k,v)
    return n
def link(a,b,key,output=''):assert ML.connect_material_expressions(a,output,b,key)
def param(m,name,value):return node(m,U.MaterialExpressionScalarParameter,parameter_name=name,default_value=value)
def color(m,name,v):return node(m,U.MaterialExpressionVectorParameter,parameter_name=name,default_value=U.LinearColor(*v))
def custom(m,code,inputs,typ=U.CustomMaterialOutputType.CMOT_FLOAT3):
    pins=[]
    for k in inputs:
        p=U.CustomInput();p.set_editor_property('input_name',k);pins.append(p)
    n=node(m,U.MaterialExpressionCustom,code=code,output_type=typ,inputs=pins)
    for key,val in inputs.items():link(val,n,key,'RGBA' if key.startswith('Hud') else '')
    return n
def mat(name,add=False):
    if RELOAD:return U.load_asset(BASE+'/Materials/'+name)
    m=U.load_asset(BASE+'/Materials/'+name) if EA.does_asset_exist(BASE+'/Materials/'+name) else AT.create_asset(name,BASE+'/Materials',U.Material,U.MaterialFactoryNew())
    ML.delete_all_material_expressions(m)
    m.set_editor_property('two_sided',add)
    m.set_editor_property('blend_mode',U.BlendMode.BLEND_ADDITIVE if add else U.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT if add else U.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property('disable_depth_test',False)
    return m
def save(m):
    if not RELOAD:ML.recompile_material(m);assert EA.save_loaded_asset(m,False)
    ck(m.get_name()+' retained depth test',not m.get_editor_property('disable_depth_test'))
    ck(m.get_name()+' correct class',isinstance(m,U.Material))
try:
    specs=[('Ring','Ring',.55,0),('Motes','Mote',1.2,1),('Sheath','SheathFlow',.6,2),('Streak','Streak',2.,3),('Exit','ExitBurst',.7,4),('Interrupt','InterruptBurst',2.,4),('FarSprite','BeaconHalo',1.,5)]
    available={a.rsplit('/',1)[-1].split('.')[0]:a for a in EA.list_assets(BASE+'/Textures',False,False)}
    for name,tex,em,mode in specs:
        name='M_MK_FarSprite' if mode==5 else 'M_FX_'+name;m=mat(name,True)
        if not RELOAD:
            texname=('T_MK_' if mode==5 else 'T_FX_')+tex
            # Enforce exact source identities; no anonymous fallback texture.
            texture=U.load_asset(available[texname]);assert texture
            obj=node(m,U.MaterialExpressionTextureObject,texture=texture,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
            uv=node(m,U.MaterialExpressionTextureCoordinate);vc=node(m,U.MaterialExpressionVertexColor)
            screen=node(m,U.MaterialExpressionScreenPosition)
            viewport=screen
            tint=color(m,'Tint',(1,.55,.15,1) if name.endswith('Interrupt') else (.75,.92,1,1) if name.endswith('Ring') else (.55,.85,1,1))
            fresnel=node(m,U.MaterialExpressionFresnel,exponent=2.,base_reflect_fraction=0.)
            inputs=dict(Tex=obj,UV=uv,VC=vc,Screen=viewport,Tint=tint,Fresnel=fresnel,Intensity=param(m,'Intensity',0),Clock=param(m,'Clock',0),Frame=param(m,'Frame',0),Cockpit=param(m,'Cockpit',0),Low=param(m,'Low',0))
            if mode<5:
                inputs['Depth']=node(m,U.MaterialExpressionSceneDepth)
                inputs.update({f'Hud{i}':color(m,f'Hud{i}',(-2,-2,-1,-1)) for i in range(8)})
            code=f'''float2 q=UV; float f=1;
if({mode}==2){{q=frac(UV*float2(3,2)+float2(0,Clock*.35));f*=VC.b*Fresnel;}}
if({mode}==1)f*=.6+.4*sin(6.2831853*(Clock*1.5+VC.r));
if({mode}==1||{mode}==3)f*=1-Low*step(.5,VC.g);
if({mode}==4){{float k=clamp(floor(Frame),0,15);q=(UV+float2(fmod(k,4),floor(k/4)))/4.;}}
float a=Texture2DSample(Tex,TexSampler,q).r;
'''
            if mode<5:
                # Opaque cabin/hull pixels stay clean even when the translucent
                # sheath is geometrically between the exterior camera and ship.
                code+='f*=step(10000000.,Depth);\n'
                for i in range(8):
                    code+=f'f*=1-step(Hud{i}.x,Screen.x)*step(Hud{i}.y,Screen.y)*step(Screen.x,Hud{i}.z)*step(Screen.y,Hud{i}.w);\n'
            code+=f'return Tint.rgb*a*f*Intensity*{em};'
            out=custom(m,code,inputs);assert ML.connect_material_property(out,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
            one=node(m,U.MaterialExpressionConstant,r=1);assert ML.connect_material_property(one,'',U.MaterialProperty.MP_OPACITY)
            if mode==3:
                local=node(m,U.MaterialExpressionPreSkinnedPosition)
                wpo=custom(m,'float c=P.x-(.5-UV.y)*600.;float t=frac((c+1543.-Clock*3600.)/3443.)*3443.-1543.;return float3(t-c,0,0);',dict(P=local,UV=uv,Clock=inputs['Clock']))
                assert ML.connect_material_property(wpo,'',U.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        save(m)
    for name in ('Body','Band','Reflector','Emissive'):
        m=mat('M_MK_'+name)
        if not RELOAD:
            tint=color(m,'Tint',(.06,.075,.08,1) if name=='Body' else (.5,.55,.6,1))
            # Body/reflectors have constant surface colour; side Tint affects band/lamp only.
            base=node(m,U.MaterialExpressionConstant3Vector,constant=U.LinearColor(.06,.075,.08,1) if name=='Body' else U.LinearColor(.5,.55,.6,1)) if name in ('Body','Reflector') else tint
            assert ML.connect_material_property(base,'',U.MaterialProperty.MP_BASE_COLOR)
            rough=node(m,U.MaterialExpressionConstant,r=.42 if name=='Reflector' else .65);assert ML.connect_material_property(rough,'',U.MaterialProperty.MP_ROUGHNESS)
            metal=node(m,U.MaterialExpressionConstant,r=.75 if name=='Reflector' else .2);assert ML.connect_material_property(metal,'',U.MaterialProperty.MP_METALLIC)
            if name=='Emissive':
                out=custom(m,'return Tint.rgb*Intensity;',dict(Tint=tint,Intensity=param(m,'Intensity',0)));assert ML.connect_material_property(out,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
        save(m)
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
R['passed']=R['completed'] and all(x['passed'] for x in R['checks'])
(ROOT/(os.environ['WAYFARER_FLIGHT237_PHASE']+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(R))
if not R['passed']:raise RuntimeError(R.get('error','checks failed'))
