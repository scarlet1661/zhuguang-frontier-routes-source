"""Patch only the existing cruise-card vertex shader in the isolated editor."""
import json
import os
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
assert root == Path(os.environ['TEMP']) / 'WayfarerRuntimeBuild/20261029-200714-340daa6c'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
out = Path(os.environ['WF292_REPORT'])
phase = os.environ['WF292_PHASE']
ml = u.MaterialEditingLibrary
mat = u.load_asset('/Game/Flight237/Materials/M_FX_Streak')
wpo = ml.get_material_property_input_node(mat, u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
base_code = 'float c=P.x-(.5-UV.y)*600.;float t=frac((c+1543.-Clock*3600.)/3443.)*3443.-1543.;'
# Keep v=0 (the head) and the wrap centre fixed. At v=1 lift the tail
# toward the head by the unused part of this individual 600 cm card.
new_code = base_code + 'return float3(t-c+600.*UV.y*(1.-clamp(StreakLength,.08,1.)),0,0);'
if phase == 'write':
    assert wpo.get_editor_property('code') == base_code + 'return float3(t-c,0,0);'
    pins = list(wpo.get_editor_property('inputs'))
    assert [str(pin.get_editor_property('input_name')) for pin in pins] == ['P', 'UV', 'Clock']
    pin = u.CustomInput()
    pin.set_editor_property('input_name', 'StreakLength')
    wpo.set_editor_property('inputs', pins + [pin])
    wpo.set_editor_property('code', new_code)
    scalar = ml.create_material_expression(mat, u.MaterialExpressionScalarParameter)
    scalar.set_editor_property('parameter_name', 'StreakLength')
    scalar.set_editor_property('default_value', 1.)
    assert ml.connect_material_expressions(scalar, '', wpo, 'StreakLength')
    ml.recompile_material(mat)
    assert u.EditorAssetLibrary.save_loaded_asset(mat, False)
assert wpo.get_editor_property('code') == new_code
inputs = ml.get_inputs_for_material_expression(mat, wpo)
assert len(inputs) == 4
assert isinstance(inputs[0], u.MaterialExpressionPreSkinnedPosition) and isinstance(inputs[1], u.MaterialExpressionTextureCoordinate)
assert [str(node.get_editor_property('parameter_name')) for node in inputs[2:]] == ['Clock', 'StreakLength']
assert inputs[-1].get_editor_property('default_value') == 1 and not mat.get_editor_property('disable_depth_test')
assert mat.get_editor_property('blend_mode') == u.BlendMode.BLEND_ADDITIVE
out.write_text(json.dumps(dict(phase=phase, connected=True, headOffsetCm=0, fullCm=600, minimumCm=48,
                              wpo=new_code, originalScroll=True, additive=True, depthTest=True),indent=2),'utf-8')
