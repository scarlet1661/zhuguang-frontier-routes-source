"""Read engine widget material flags; do not save any asset."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF551_LAB']);E=L/'Automation/Evidence/Route551'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
p='/Engine/EngineMaterials/Widget3DPassThrough_Masked_OneSided';m=u.load_asset(p);assert m
chain=[]
while isinstance(m,u.MaterialInstanceConstant):
    chain.append(m.get_path_name());m=m.get_editor_property('parent');assert m
chain.append(m.get_path_name())
properties={k:str(m.get_editor_property(k)) for k in ('has_pixel_animation','blend_mode','shading_model','two_sided')}
(E/'widget-material-native.json').write_bytes((json.dumps(dict(passed=True,path=p,parentChain=chain,properties=properties,assetSaved=False),indent=2)+'\n').encode())
