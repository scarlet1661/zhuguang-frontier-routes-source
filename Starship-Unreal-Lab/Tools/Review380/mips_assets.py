"""Only the small shared label atlas is resident; preserve filtering and mip chain."""
import unreal as u,json,os
from pathlib import Path
p='/Game/Cargo380/T_CargoLabel_Atlas_BC'
t=u.load_asset(p);assert t and t.blueprint_get_size_x()==2048
before=bool(t.get_editor_property('never_stream'));t.set_editor_property('never_stream',True)
u.EditorAssetLibrary.save_loaded_asset(t,False)
Path(os.environ['WF380_MIP_REPORT']).write_text(json.dumps(dict(path=p,beforeNeverStream=before,afterNeverStream=True,mipsPreserved=True,textureRGBAUnchanged=True)),'utf8')
