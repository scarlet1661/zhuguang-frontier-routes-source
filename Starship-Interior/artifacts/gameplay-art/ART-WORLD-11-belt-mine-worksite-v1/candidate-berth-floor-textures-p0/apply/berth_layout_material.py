"""TEXT ONLY (Claude, MAIN711, not executed): stage / reopen the belt-mine berth layout textures in the isolated editor host.
Follows Tools/RockStation613/apron681_material.py. MI_W14_Berth keeps its path and name and its Tint 0.5; only its parent changes to
M_W14_BerthLayout (the M_W14_Berth graph with TexCoord tiling 1 x 1 and the two new clamp textures). M_W14_Berth is left untouched,
so rollback = set MI_W14_Berth's parent back to M_W14_Berth (or restore the installed MI_W14_Berth.uasset)."""
import json
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF_BERTH_LAB'])
src = Path(os.environ['WF_BERTH_TEXTURES'])          # .../candidate-berth-floor-textures-p0/textures
out = Path(os.environ['WF_BERTH_OUT'])
assert Path(u.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
edit, lib, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
root = '/Game/World428/PadSurface577'
instance = u.load_asset(root + '/MI_W14_Berth'); assert instance
stage = os.environ['WF_BERTH_PHASE'] == 'stage'
specs = [('BC', True, u.TextureCompressionSettings.TC_DEFAULT, u.MaterialSamplerType.SAMPLERTYPE_COLOR),
         ('ORM', False, u.TextureCompressionSettings.TC_MASKS, u.MaterialSamplerType.SAMPLERTYPE_MASKS)]
if stage:
    assert instance.parent.get_name() == 'M_W14_Berth'
    name = 'M_W14_BerthLayout'
    mat = u.load_asset(root + '/' + name) if lib.does_asset_exist(root + '/' + name) else tools.create_asset(name, root, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    coord = edit.create_material_expression(mat, u.MaterialExpressionTextureCoordinate)
    coord.set_editor_property('u_tiling', 1.0); coord.set_editor_property('v_tiling', 1.0)      # one sample over the 140 x 120 m cube top
    tint = edit.create_material_expression(mat, u.MaterialExpressionVectorParameter)
    tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', u.LinearColor(.5, .5, .5, 1))
    product = edit.create_material_expression(mat, u.MaterialExpressionMultiply)
else:
    mat = instance.parent
assert mat.get_path_name().split('.')[0] == root + '/M_W14_BerthLayout'
nodes = {}
for suffix, srgb, compression, sampler in specs:
    tname = 'T_W14_BerthLayout_' + suffix
    if stage:
        task = u.AssetImportTask(); task.filename = str(src / (tname + '.png')); task.destination_path = root
        task.automated = task.replace_existing = True; tools.import_asset_tasks([task])
    texture = u.load_asset(root + '/' + tname)
    if stage:
        texture.set_editor_property('srgb', srgb); texture.set_editor_property('compression_settings', compression)
        texture.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); texture.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
        assert lib.save_loaded_asset(texture, False)
        node = edit.create_material_expression(mat, u.MaterialExpressionTextureSample)
        node.set_editor_property('texture', texture); node.set_editor_property('sampler_type', sampler)
        assert edit.connect_material_expressions(coord, '', node, 'UVs'); nodes[suffix] = node
    assert texture.srgb == srgb and texture.compression_settings == compression
if stage:
    assert edit.connect_material_expressions(nodes['BC'], 'RGB', product, 'A'); assert edit.connect_material_expressions(tint, '', product, 'B')
    assert edit.connect_material_property(product, '', u.MaterialProperty.MP_BASE_COLOR)
    for pin, prop in (('R', 'MP_AMBIENT_OCCLUSION'), ('G', 'MP_ROUGHNESS'), ('B', 'MP_METALLIC')):
        assert edit.connect_material_property(nodes['ORM'], pin, getattr(u.MaterialProperty, prop))
    edit.recompile_material(mat); assert lib.save_loaded_asset(mat, False)
    edit.set_material_instance_parent(instance, mat); edit.update_material_instance(instance); assert lib.save_loaded_asset(instance, False)
assert instance.parent == mat
t = edit.get_material_instance_vector_parameter_value(instance, 'Tint'); assert abs(t.r - .5) < 1e-6 and t.r == t.g == t.b
(out / (os.environ['WF_BERTH_PHASE'] + '.json')).write_text(json.dumps({'parent': mat.get_path_name(), 'tiling': [1.0, 1.0], 'address': 'clamp', 'isolated': True}, indent=2), encoding='utf8')
