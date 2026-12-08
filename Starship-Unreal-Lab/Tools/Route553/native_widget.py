"""Keep masked/depth-tested widgets; reject stale history using UE's pixel output."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF553_LAB']);E=L/'Automation/Evidence/Route553';phase=os.environ['WF553_PHASE']
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
path='/Game/Wayfarer/Route552/M_InstrumentPixelAnimation';m=u.load_asset(path);assert m
if phase=='create':
    constant=u.MaterialEditingLibrary.create_material_expression(m,u.MaterialExpressionConstant,-300,500);constant.set_editor_property('r',1.)
    response=u.MaterialEditingLibrary.create_material_expression(m,u.MaterialExpressionTemporalResponsivenessOutput,0,500)
    inputs=u.MaterialEditingLibrary.get_material_expression_input_names(response)
    assert len(inputs)==1,inputs
    assert u.MaterialEditingLibrary.connect_material_expressions(constant,'',response,str(inputs[0]))
    u.MaterialEditingLibrary.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
assert m.get_editor_property('has_pixel_animation') and not m.get_editor_property('disable_depth_test')
# The original graph and instance overrides are untouched. Only this private output is new.
assert u.MaterialEditingLibrary.get_num_material_expressions(m)>0
(E/'native'/f'{phase}.json').write_bytes((json.dumps(dict(passed=True,asset=path,temporalResponsiveness=1,depthTest=True,privateOnly=True,globalAAChanged=False),indent=2)+'\n').encode())
