"""Create/reopen only the fixed isolated MAIN276 background material. CPU only."""
from pathlib import Path
import os,json,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_WORLD276_FIXED')=='MAIN276'
assert json.loads((ROOT/'world276-marker.json').read_text())['task']=='MAIN276'
PLAN=json.loads((ROOT/'SourceData/world276-plan.json').read_text('utf-8'))
EA=U.EditorAssetLibrary;ME=U.MaterialEditingLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
PH='reload' if os.environ.get('WAYFARER_WORLD276_RELOAD')=='1' else 'create'
R=dict(task='MAIN276',phase=PH,checks=[],gpu=False,installed=False,passed=False)
def ck(n,b):R['checks'].append(dict(name=n,passed=bool(b)))
def expr(m,c,**props):
    e=ME.create_material_expression(m,c)
    for k,v in props.items():e.set_editor_property(k,v)
    return e
def struct(c,**props):
    e=c()
    for k,v in props.items():e.set_editor_property(k,v)
    return e
try:
    path='/Game/World276/Materials/M_WorldReference'
    if PH=='create':
        assert not EA.does_asset_exist(path),'Never overwrite a previous material attempt'
        m=AT.create_asset('M_WorldReference','/Game/World276/Materials',U.Material,U.MaterialFactoryNew())
        m.set_editor_property('blend_mode',U.BlendMode.BLEND_MASKED)
        m.set_editor_property('two_sided',True)
        m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
        m.set_editor_property('opacity_mask_clip_value',.5)
        nodes={};vectors=set()
        for key,name in PLAN['textures'].items():
            t=U.load_asset(name);assert isinstance(t,U.Texture2D)
            nodes[key]=expr(m,U.MaterialExpressionTextureObjectParameter,parameter_name=key,texture=t,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR if key in ('Agri','Moon','Giant') else U.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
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
        custom=expr(m,U.MaterialExpressionCustom,code=(ROOT/'SourceData/Reference276.hlsl').read_text(),description='MAIN276 camera-relative analytic celestial reference',output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,
                    inputs=[struct(U.CustomInput,input_name=k) for k in nodes],additional_outputs=[struct(U.CustomOutput,output_name='Mask',output_type=U.CustomMaterialOutputType.CMOT_FLOAT1)])
        for key,e in nodes.items():assert ME.connect_material_expressions(e,'RGB' if key in vectors else '',custom,key),key
        assert ME.connect_material_property(custom,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
        assert ME.connect_material_property(custom,'Mask',U.MaterialProperty.MP_OPACITY_MASK)
        ME.recompile_material(m);assert EA.save_loaded_asset(m,False)
    m=U.load_asset(path);ck('persisted material loads',isinstance(m,U.Material))
    ck('depth-tested masked material',m.get_editor_property('blend_mode')==U.BlendMode.BLEND_MASKED and not m.get_editor_property('disable_depth_test'))
    ck('mask threshold',m.get_editor_property('opacity_mask_clip_value')==.5)
    ck('two-sided proxy plane',m.get_editor_property('two_sided'))
    for key,path in PLAN['textures'].items():
        t=U.load_asset(path);ck(key+' loads frozen native map',isinstance(t,U.Texture2D))
        ck(key+' colour space',t.get_editor_property('srgb')==(key in ('Agri','Moon','Giant')))
        ck(key+' wrap longitude clamp latitude',t.get_editor_property('address_x')==U.TextureAddress.TA_WRAP and t.get_editor_property('address_y')==U.TextureAddress.TA_CLAMP)
    R['passed']=all(x['passed'] for x in R['checks'])
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:(ROOT/('world276-'+PH+'.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
if not R['passed']:raise RuntimeError(R.get('error','Native material check failed'))
