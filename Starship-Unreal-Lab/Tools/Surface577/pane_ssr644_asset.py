"""Opt one private K01 windshield material into Unreal's translucent SSR pass."""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF644_LAB'])
phase = os.environ['WF644_PHASE']
host = lab / 'Automation/Work/Release382Assets'
out = lab / 'Automation/Evidence/Canopy644'
assert Path(u.Paths.project_dir()).resolve() == host.resolve()
assert phase in ('stage','reopen') and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
sources = json.loads((out.parent/'Surface577/glass-roles-native/read.json').read_bytes())['sourceHashes']
for name, expected in sources.items():
    for root in (lab, host):
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == expected

lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
original = u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0193')
assert not original.parent.get_editor_property('screen_space_reflections')
def duplicate(name, asset):
    dest = '/Game/Wayfarer/Canopy644/'+name
    if lib.does_asset_exist(dest):
        return u.load_asset(dest)
    assert phase == 'stage'
    return lib.duplicate_asset(asset.get_path_name().split('.')[0], dest)

parent = duplicate('M_FrontPane', original.parent)
instance = duplicate('MI_FrontPane', original)
if phase == 'stage':
    parent.set_editor_property('screen_space_reflections', True)
    edit.recompile_material(parent)
    edit.set_material_instance_parent(instance,parent)
    edit.update_material_instance(instance)
    assert lib.save_loaded_asset(parent,False)
    assert lib.save_loaded_asset(instance,False)
assert instance.parent == parent and parent.get_editor_property('screen_space_reflections')
for prop in ('blend_mode','two_sided','translucency_lighting_mode','disable_depth_test'):
    assert parent.get_editor_property(prop) == original.parent.get_editor_property(prop)
for name in edit.get_texture_parameter_names(original):
    assert edit.get_material_instance_texture_parameter_value(original,name) == edit.get_material_instance_texture_parameter_value(instance,name)
for name in edit.get_scalar_parameter_names(original):
    assert edit.get_material_instance_scalar_parameter_value(original,name) == edit.get_material_instance_scalar_parameter_value(instance,name)
(out/(phase+'.json')).write_bytes(json.dumps(dict(original=original.get_path_name(),private=instance.get_path_name(),
    parent=parent.get_path_name(),screen_space_reflections=True,sources=sources),indent=2).encode())
