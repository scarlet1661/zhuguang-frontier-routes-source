"""Current installed K01 material readback; no asset save, edit or shader compile."""
import json
import os
from pathlib import Path
import unreal as u

L = Path(os.environ['WF577_LAB'])
H = L / 'Automation/Work/Release382Assets'
OUT = L / 'Automation/Evidence/Surface577/hull-native/read.json'
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not OUT.exists()
edit = u.MaterialEditingLibrary
master = u.load_asset('/Game/Exterior408/Materials/M_K01_Surface')
instance = u.load_asset('/Game/Exterior417/Materials/MI_K01StarboardHullFore')
assert isinstance(master, u.Material) and isinstance(instance, u.MaterialInstanceConstant)
assert instance.parent == master
inputs = {}
for name in ('BASE_COLOR', 'NORMAL', 'ROUGHNESS', 'METALLIC', 'AMBIENT_OCCLUSION', 'EMISSIVE_COLOR'):
    node = edit.get_material_property_input_node(master, getattr(u.MaterialProperty, 'MP_' + name))
    inputs[name] = None if node is None else dict(name=node.get_name(), type=node.get_class().get_name())
textures = {}
for parameter in ('BaseColor', 'ORM'):
    texture = edit.get_material_instance_texture_parameter_value(instance, parameter)
    assert isinstance(texture, u.Texture2D)
    textures[parameter] = dict(path=texture.get_path_name(), width=texture.blueprint_get_size_x(),
        height=texture.blueprint_get_size_y(), srgb=texture.get_editor_property('srgb'),
        compression=str(texture.get_editor_property('compression_settings')),
        lodBias=texture.get_editor_property('lod_bias'), neverStream=texture.get_editor_property('never_stream'))
result = dict(task='MAIN577', readOnly=True, nativeExecuted=True, installedAssetsReadFromIsolatedCopies=True,
    parent=master.get_path_name(), instance=instance.get_path_name(),
    inputs=inputs, textures=textures,
    scales={p: edit.get_material_instance_scalar_parameter_value(instance, p) for p in ('MetallicScale', 'RoughnessScale')},
    tangentSpaceNormal=master.get_editor_property('tangent_space_normal'),
    opaque=str(master.get_editor_property('blend_mode')),
    conclusion='Inspect inputs.NORMAL: a missing input means geometric normals only, not a broken texture binding.',
    gpuVerified=False, materialChanged=False)
OUT.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode())
