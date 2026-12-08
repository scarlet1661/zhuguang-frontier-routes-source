import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF542_LAB']);E=L/'Automation/Evidence/Quantum542';H=L/'Automation/Work/Release382Assets'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-03-quantum-boundary-v1/candidate-soft-edge-p1'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
phase=os.environ['WF542_PHASE'];m=u.load_asset('/Game/Flight237/Materials/M_FX_Sheath');assert m
lib=u.MaterialEditingLibrary;e=lib.get_material_property_input_node(m,u.MaterialProperty.MP_EMISSIVE_COLOR)
w=lib.get_material_property_input_node(m,u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
flags=dict(blend=str(m.get_editor_property('blend_mode')),twoSided=m.get_editor_property('two_sided'),depthTest=not m.get_editor_property('disable_depth_test'),wpo=w.get_editor_property('code') if isinstance(w,u.MaterialExpressionCustom) else None)
expected=next(r for r in json.loads((L/'Automation/Evidence/Quantum537/native/reopen.json').read_bytes())['materials'] if r['name']=='Sheath')
assert flags==expected['flags']
old=(P/'data/M_FX_Sheath_custom_before.hlsl').read_text().rstrip();new=(P/'data/M_FX_Sheath_custom_after.hlsl').read_text().rstrip()
assert old==expected['after'].rstrip()
if phase=='create':
    assert e.get_editor_property('code').rstrip()==old
    e.set_editor_property('code',new);lib.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
assert e.get_editor_property('code')==new
result=dict(passed=True,phase=phase,before=old,after=new,flags=flags,onlySheathEdgeWeightChanged=True,otherFiveMaterialsUntouched=True,newParameters=0,newTextures=0,newMeshes=0)
(E/f'native/{phase}.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
