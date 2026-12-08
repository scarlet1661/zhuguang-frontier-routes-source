"""Create the isolated Haven windshield reflection layer; the base glass remains bound."""
import json
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF657_LAB'])
out = lab/'Automation/Evidence/Canopy657'
host = lab/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve() == host.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
phase = os.environ['WF657_PHASE']
folder = '/Game/Wayfarer/Canopy657'
name = 'M_HavenLocalReflection'
path = folder+'/'+name
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary


def custom(material, code, pins, output):
    n = edit.create_material_expression(material,u.MaterialExpressionCustom)
    inputs = []
    for key in pins:
        pin = u.CustomInput()
        pin.set_editor_property('input_name',key)
        inputs.append(pin)
    n.set_editor_property('inputs',inputs)
    n.set_editor_property('code',code)
    n.set_editor_property('output_type',output)
    for key,node in pins.items():
        assert edit.connect_material_expressions(node,'',n,key)
    return n


if phase == 'stage' and not lib.does_asset_exist(path):
    material = u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    material.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property('two_sided',True)
    look = edit.create_material_expression(material,u.MaterialExpressionCameraVectorWS)
    world = edit.create_material_expression(material,u.MaterialExpressionWorldPosition)
    eye = edit.create_material_expression(material,u.MaterialExpressionVectorParameter)
    eye.set_editor_property('parameter_name','CaptureOrigin')
    tint = custom(material,'''float3 n = normalize(TransformLocalVectorToWorld(Parameters, float3(.6459462,0,.7633830)));
float c = dot(n,normalize(Look));
return smoothstep(0,.08,c)*(.04+.96*pow(1-saturate(c),5));''',{'Look':look},u.CustomMaterialOutputType.CMOT_FLOAT1)
    direction = custom(material,'''float3 n = normalize(TransformLocalVectorToWorld(Parameters, float3(.6459462,0,.7633830)));
float3 ray = reflect(-normalize(Look),n);
float3 bound = lerp(float3(-4800,-2380,-170),float3(4800,2380,1790),step(0,ray));
float3 travel = (bound-Pos)/((step(0,ray)*2-1)*max(abs(ray),.00001));
return Pos+ray*min(travel.x,min(travel.y,travel.z))-Origin.rgb;''',
        {'Look':look,'Pos':world,'Origin':eye},u.CustomMaterialOutputType.CMOT_FLOAT3)
    cube = edit.create_material_expression(material,u.MaterialExpressionTextureSampleParameterCube)
    cube.set_editor_property('parameter_name','LocalCube')
    cube.set_editor_property('texture',u.load_asset('/Engine/MapTemplates/Sky/DaylightAmbientCubemap'))
    cube.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    assert edit.connect_material_expressions(direction,'',cube,'UVs')
    assert edit.connect_material_property(tint,'',u.MaterialProperty.MP_OPACITY)
    assert edit.connect_material_property(cube,'RGB',u.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.recompile_material(material)
    assert lib.save_loaded_asset(material,False)
else:
    material=u.load_asset(path)
assert material and material.get_editor_property('blend_mode') == u.BlendMode.BLEND_TRANSLUCENT
cube=edit.get_material_property_input_node(material,u.MaterialProperty.MP_EMISSIVE_COLOR)
if phase=='stage' and cube.get_editor_property('sampler_type')!=u.MaterialSamplerType.SAMPLERTYPE_COLOR:
    cube.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    edit.recompile_material(material)
    assert lib.save_loaded_asset(material,False)
assert cube.get_editor_property('sampler_type')==u.MaterialSamplerType.SAMPLERTYPE_COLOR
assert set(map(str,edit.get_texture_parameter_names(material)))=={'LocalCube'}
assert set(map(str,edit.get_vector_parameter_names(material)))=={'CaptureOrigin'}
nodes=[edit.get_material_property_input_node(material,k).get_class().get_name() for k in (u.MaterialProperty.MP_EMISSIVE_COLOR,u.MaterialProperty.MP_OPACITY)]
assert nodes==['MaterialExpressionTextureSampleParameterCube','MaterialExpressionCustom']
(out/(phase+'.json')).write_bytes(json.dumps(dict(asset=path,inputs=nodes),indent=2).encode())
