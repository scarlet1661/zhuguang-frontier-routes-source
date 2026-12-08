"""Author or reopen a baked reflection using the same box projection as the validated probe."""
import json
import os
from pathlib import Path
import unreal as u

lab = Path(os.environ['WF657_LAB'])
assert Path(u.Paths.project_dir()).resolve() == (lab/'Automation/Work/Release382Assets').resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
out = lab/'Automation/Evidence/Canopy657/station/static'
phase = os.environ['WF657_PHASE']
base = '/Game/Wayfarer/Canopy657/'
texpath = base+'T_HavenDockEnvironment'
matpath = base+'M_HavenDockGlass'
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary

if phase == 'stage' and not lib.does_asset_exist(texpath):
    task = u.AssetImportTask()
    task.set_editor_property('filename', str(out/'T_HavenDockEnvironment.dds'))
    task.set_editor_property('destination_path', base.rstrip('/'))
    task.set_editor_property('automated', True)
    task.set_editor_property('save', True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = u.load_asset(texpath)
assert isinstance(texture, u.TextureCube), texture
if phase == 'stage':
    texture.set_editor_property('srgb', False)
    texture.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_HDR_COMPRESSED)
    assert lib.save_loaded_asset(texture, False)
    if not lib.does_asset_exist(matpath):
        assert lib.duplicate_asset(base+'M_HavenLocalReflection', matpath)
material = u.load_asset(matpath)
sample = edit.get_material_property_input_node(material, u.MaterialProperty.MP_EMISSIVE_COLOR)
projection = edit.get_inputs_for_material_expression(material, sample)[0]
origin = next(n for n in edit.get_inputs_for_material_expression(material, projection)
              if isinstance(n, u.MaterialExpressionVectorParameter))
if phase == 'stage':
    sample.set_editor_property('texture', texture)
    sample.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    origin.set_editor_property('default_value', u.LinearColor(856.4342,-13.7479,200.6564,1))
    edit.recompile_material(material)
    assert lib.save_loaded_asset(material, False)
assert sample.get_editor_property('texture') == texture and not texture.get_editor_property('srgb')
assert sample.get_editor_property('sampler_type') == u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
assert texture.get_editor_property('compression_settings') == u.TextureCompressionSettings.TC_HDR_COMPRESSED
value = origin.get_editor_property('default_value')
assert abs(value.r-856.4342)<.001 and abs(value.g+13.7479)<.001 and abs(value.b-200.6564)<.001
(out/(phase+'.json')).write_text(json.dumps(dict(asset=matpath, cube=texpath,
    inputs=json.loads((out/'source.json').read_bytes())),indent=2),encoding='utf-8')
