"""Native material admission in the isolated CPU host; no author texture changes."""
import json, os
from pathlib import Path
import unreal as u

LAB=Path(__file__).resolve().parents[2]
HOST=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
assert Path(u.Paths.project_dir()).resolve()==HOST.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
PH=os.environ['WF428_SURFACE_PHASE'];assert PH in ('create','reload')
OUT=LAB/'Automation/Evidence/Planet428/surface-material'
EA=u.EditorAssetLibrary;ME=u.MaterialEditingLibrary
path='/Game/Planet428/Materials/M_PlanetSurface'
base='/Game/World261/R9aa674b2/Textures/T_W01_'
textures={'Albedo':base+'agri_world_albedo','Clouds':base+'agri_world_clouds','Night':base+'agri_world_night'}

def expr(m,cls,**properties):
    obj=ME.create_material_expression(m,cls)
    for k,v in properties.items():obj.set_editor_property(k,v)
    return obj

if PH=='create':
    assert not EA.does_asset_exist(path),'Immutable candidate already exists'
    m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_PlanetSurface','/Game/Planet428/Materials',u.Material,u.MaterialFactoryNew())
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('two_sided',False)
    nodes={k:expr(m,u.MaterialExpressionTextureObjectParameter,parameter_name=k,texture=u.load_asset(v),
                 sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR if k=='Albedo' else u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE) for k,v in textures.items()}
    nodes['UV']=expr(m,u.MaterialExpressionTextureCoordinate,coordinate_index=0)
    nodes['SunBody']=expr(m,u.MaterialExpressionVectorParameter,parameter_name='SunBody',default_value=u.LinearColor(0,1,0,1))
    for name,value in (('Agri',1.),('CloudGain',1.)):
        nodes[name]=expr(m,u.MaterialExpressionScalarParameter,parameter_name=name,default_value=value)
    inputs=[]
    for key in nodes:
        i=u.CustomInput();i.set_editor_property('input_name',key);inputs.append(i)
    code=expr(m,u.MaterialExpressionCustom,inputs=inputs,code=(Path(__file__).parent/'Surface.hlsl').read_text('utf8'),
              description='MAIN428 real planetary depth; existing frozen global maps',output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    for key,obj in nodes.items():assert ME.connect_material_expressions(obj,'RGB' if key=='SunBody' else '',code,key)
    assert ME.connect_material_property(code,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    ME.recompile_material(m);assert EA.save_loaded_asset(m,False)
m=u.load_asset(path)
assert isinstance(m,u.Material) and m.get_editor_property('blend_mode')==u.BlendMode.BLEND_OPAQUE
assert not m.get_editor_property('two_sided') and not m.get_editor_property('disable_depth_test')
for k,v in textures.items():
    t=u.load_asset(v);assert isinstance(t,u.Texture2D)
    assert t.get_editor_property('srgb')==(k=='Albedo')
assert u.load_asset(base+'mining_moon_albedo')
OUT.mkdir(exist_ok=True,parents=True)
(OUT/(PH+'.json')).write_text(json.dumps(dict(passed=True,material=path,textures=textures,
    opaque=True,twoSided=False,depthTest=True,gpuVerified=False,installed=False),ensure_ascii=False,indent=2),'utf8')
