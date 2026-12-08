import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF562_LAB']);H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
phase=os.environ['WF562_PHASE'];assert phase in ('create','reload')
mi=u.load_asset('/Game/Station434/Finish559/MI_W09_Floor');assert mi
edit=u.MaterialEditingLibrary
if phase=='create':
    edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(4,4,4,1))
    edit.update_material_instance(mi);assert u.EditorAssetLibrary.save_loaded_asset(mi,False)
c=edit.get_material_instance_vector_parameter_value(mi,'Tint');assert (c.r,c.g,c.b,c.a)==(4,4,4,1)
assert mi.parent.get_path_name().startswith('/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior.')
for p,n in [('BaseColor','BC'),('Normal','N'),('ORM','ORM')]:
    assert edit.get_material_instance_texture_parameter_value(mi,p).get_name()=='T_W05_Floor_'+n
(L/'Automation/Evidence/Station562/floor-calibration'/f'{phase}.json').write_bytes(json.dumps(dict(passed=True,phase=phase,tint=[4,4,4,1],onlyPrivateMI=True)).encode())
