"""Stage the belt-mine pad material in the isolated editor host."""
import json
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF_APRON_LAB'])
out = lab / 'Automation/Evidence/Apron681'
assert Path(u.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
edit = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
root = '/Game/World428/Apron681'
instance = u.load_asset('/Game/World428/PadSurface577/MI_W14_Berth')
assert instance
stage = os.environ['WF_APRON_PHASE'] == 'stage'
specs = [
    ('BC', True, u.TextureCompressionSettings.TC_DEFAULT, u.MaterialSamplerType.SAMPLERTYPE_COLOR),
    ('ORM', False, u.TextureCompressionSettings.TC_MASKS, u.MaterialSamplerType.SAMPLERTYPE_MASKS),
    ('N', False, u.TextureCompressionSettings.TC_NORMALMAP, u.MaterialSamplerType.SAMPLERTYPE_NORMAL),
]
channels = {'BC': [('RGB', 'MP_BASE_COLOR')], 'ORM': [('R', 'MP_AMBIENT_OCCLUSION'), ('G', 'MP_ROUGHNESS'), ('B', 'MP_METALLIC')], 'N': [('RGB', 'MP_NORMAL')]}
if stage:
    assert instance.parent.get_name() == 'M_W14_Berth'
    lib.make_directory(root)
    name = 'M_W11_Apron'
    mat = u.load_asset(root + '/' + name) if lib.does_asset_exist(root + '/' + name) else tools.create_asset(name, root, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
else:
    mat = instance.parent
assert mat.get_path_name().split('.')[0] == root + '/M_W11_Apron'

for suffix, srgb, compression, sampler in specs:
    name = 'T_W11_Apron_' + suffix
    path = root + '/' + name
    if stage:
        task = u.AssetImportTask()
        task.filename = str(out/'art'/(name + '.png'))
        task.destination_path = root
        task.automated = task.replace_existing = True
        tools.import_asset_tasks([task])
    texture = u.load_asset(path)
    if stage:
        texture.set_editor_property('srgb', srgb)
        texture.set_editor_property('compression_settings', compression)
        texture.set_editor_property('address_x', u.TextureAddress.TA_CLAMP)
        texture.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
        assert lib.save_loaded_asset(texture, False)
        node = edit.create_material_expression(mat, u.MaterialExpressionTextureSample)
        node.set_editor_property('texture', texture)
        node.set_editor_property('sampler_type', sampler)
        for pin, prop in channels[suffix]:
            assert edit.connect_material_property(node, pin, getattr(u.MaterialProperty, prop))
    assert texture.srgb == srgb and texture.compression_settings == compression
    for _, prop in channels[suffix]:
        assert edit.get_material_property_input_node(mat, getattr(u.MaterialProperty, prop)).texture == texture
if stage:
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat, False)
    edit.set_material_instance_parent(instance, mat)
    edit.update_material_instance(instance)
    assert lib.save_loaded_asset(instance, False)
assert instance.parent == mat
(out / (os.environ['WF_APRON_PHASE'] + '.json')).write_text(json.dumps({'parent': mat.get_path_name(), 'channels': channels, 'isolated': True}, indent=2), encoding='utf8')
