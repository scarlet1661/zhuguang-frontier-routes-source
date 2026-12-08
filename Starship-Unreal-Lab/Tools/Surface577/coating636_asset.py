"""Add an exterior-only grazing opacity term to an isolated copy of the K01 front pane."""
import hashlib
import json
import os
from pathlib import Path

import unreal as u

lab = Path(os.environ['WF636_LAB'])
host = lab / 'Automation/Work/Release382Assets'
evidence = lab / 'Automation/Evidence'
phase = os.environ['WF636_PHASE']
assert phase in ('stage', 'reopen')
assert Path(u.Paths.project_dir()).resolve() == host.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
previous = json.loads((evidence / 'Surface577/glass-roles-native/read.json').read_bytes())
for filename, expected in previous['sourceHashes'].items():
    for root in (host, lab):
        assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == expected, filename

library = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
original = u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0193')
private = '/Game/Wayfarer/Canopy636/'
property_id = u.MaterialProperty.MP_OPACITY
code = """float3 outward = normalize(TransformLocalVectorToWorld(Parameters, float3(0.6459462, 0, 0.7633830)));
float facing = dot(outward, normalize(Look));
float coat = smoothstep(0.0, 0.12, facing) * pow(1.0 - saturate(facing), 3.0);
return saturate(Alpha + (1.0 - Alpha) * 0.75 * coat);"""

def private_asset(name, source):
    path = private + name
    if library.does_asset_exist(path):
        return u.load_asset(path)
    assert phase == 'stage', path
    return library.duplicate_asset(source.get_path_name().split('.')[0], path)

master = private_asset('M_FrontPane', original.parent)
node = edit.get_material_property_input_node(master, property_id)
if phase == 'stage' and isinstance(node, u.MaterialExpressionMultiply):
    coating = edit.create_material_expression(master, u.MaterialExpressionCustom)
    pins = []
    for name in ('Alpha', 'Look'):
        pin = u.CustomInput()
        pin.set_editor_property('input_name', name)
        pins.append(pin)
    coating.set_editor_property('inputs', pins)
    coating.set_editor_property('code', code)
    coating.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1)
    vector = edit.create_material_expression(master, u.MaterialExpressionCameraVectorWS)
    assert edit.connect_material_expressions(node, '', coating, 'Alpha')
    assert edit.connect_material_expressions(vector, '', coating, 'Look')
    assert edit.connect_material_property(coating, '', property_id)
    edit.recompile_material(master)
    assert library.save_loaded_asset(master, False)

mi = private_asset('MI_FrontPane', original)
if phase == 'stage' and mi.parent != master:
    edit.set_material_instance_parent(mi, master)
    edit.update_material_instance(mi)
    assert library.save_loaded_asset(mi, False)
assert mi.parent == master and original.parent != master
node = edit.get_material_property_input_node(master, property_id)
assert node.get_editor_property('code') == code
inputs = [x.get_class().get_name() for x in edit.get_inputs_for_material_expression(master, node)]
assert inputs == ['MaterialExpressionMultiply', 'MaterialExpressionCameraVectorWS'], inputs
for prop in (u.MaterialProperty.MP_BASE_COLOR, u.MaterialProperty.MP_ROUGHNESS):
    assert edit.get_material_property_input_node(master, prop).get_name() == edit.get_material_property_input_node(original.parent, prop).get_name()
for name in edit.get_texture_parameter_names(original):
    assert edit.get_material_instance_texture_parameter_value(original, name) == edit.get_material_instance_texture_parameter_value(mi, name)
report = dict(material=mi.get_path_name(), parent=master.get_path_name(), inputs=inputs,
              original=original.get_path_name(), code=code, sourceHashes=previous['sourceHashes'])
(evidence/'Canopy636'/(phase+'.json')).write_text(json.dumps(report, indent=2), encoding='utf8')
