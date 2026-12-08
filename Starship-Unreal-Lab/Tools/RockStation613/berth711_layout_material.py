"""Clone the installed belt berth graph for the full-pad texture pair in the editor host."""
import json
import os
from pathlib import Path

import unreal as u

lab = Path(os.environ['WF711_LAB'])
assert Path(u.Paths.project_dir()).resolve() == lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
stage = os.environ['WF711_PHASE']
assert stage in ('create', 'reopen')
root = '/Game/World428/PadSurface577/'
source = root + 'M_W14_Berth'
dest = root + 'M_W14_BerthLayout'
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
if stage == 'create':
    assert not lib.does_asset_exist(dest)
    mat = lib.duplicate_asset(source, dest)
else:
    mat = lib.load_asset(dest)
assert mat and mat.get_path_name().split('.')[0] == dest

# Preserve the installed color multiply, mask channels, and material settings verbatim.
base = edit.get_material_property_input_node(mat, u.MaterialProperty.MP_BASE_COLOR)
assert isinstance(base, u.MaterialExpressionMultiply)
inputs = edit.get_inputs_for_material_expression(mat, base)
color, = [n for n in inputs if isinstance(n, u.MaterialExpressionTextureSample)]
tint, = [n for n in inputs if isinstance(n, u.MaterialExpressionVectorParameter)]
tint_name = str(tint.get_editor_property('parameter_name'))
assert tint_name == 'Tint'
mask = edit.get_material_property_input_node(mat, u.MaterialProperty.MP_ROUGHNESS)
assert mask == edit.get_material_property_input_node(mat, u.MaterialProperty.MP_METALLIC)
assert mask == edit.get_material_property_input_node(mat, u.MaterialProperty.MP_AMBIENT_OCCLUSION)
uv, = [n for n in edit.get_inputs_for_material_expression(mat, color) if n is not None]
assert [uv] == [n for n in edit.get_inputs_for_material_expression(mat, mask) if n is not None]
assert isinstance(uv, u.MaterialExpressionTextureCoordinate)
assert uv.get_editor_property('coordinate_index') == 0
if stage == 'create':
    assert abs(uv.get_editor_property('u_tiling') - 140/24) < 1e-5 and abs(uv.get_editor_property('v_tiling')-5) < 1e-5
    uv.set_editor_property('u_tiling', 1.0)
    uv.set_editor_property('v_tiling', 1.0)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat, False)
tiling = [uv.get_editor_property(key) for key in ('u_tiling','v_tiling')]
assert tiling == [1, 1]
mi = lib.load_asset(root+'MI_W14_Berth')
assert mi.parent.get_path_name().split('.')[0] == source
result = dict(material=dest, uvChannel=uv.get_editor_property('coordinate_index'), tiling=tiling,
              instanceParent=source, colorSource=color.get_editor_property('texture').get_path_name(),
              maskSource=mask.get_editor_property('texture').get_path_name(), tint=tint_name,
              layoutTexturesBound=False, isolated=True)
folder = lab/'Automation/Evidence/Berth711/material'
(folder/(stage+'.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
