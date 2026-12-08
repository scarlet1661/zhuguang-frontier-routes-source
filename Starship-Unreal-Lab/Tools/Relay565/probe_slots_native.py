import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF561_LAB']);assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
m=u.load_asset('/Game/World428/Finish565/Meshes/SM_W04_Relay_RecoveryCradle');assert m
rows=[dict(imported=str(s.get_editor_property('imported_material_slot_name')),slot=str(s.get_editor_property('material_slot_name')),material=str(s.get_editor_property('material_interface').get_path_name())) for s in m.static_materials]
secs=[]
for i in range(m.get_num_sections(0)):
    v,ix,n,uv,t=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,i)
    secs.append(dict(section=i,triangles=len(ix)//3,vertices=[[p.x,p.y,p.z] for p in v],indices=list(ix)))
(L/'Automation/Evidence/Relay565/slot-diagnosis/slots.json').write_bytes(json.dumps(dict(slots=rows,sections=secs)).encode())
