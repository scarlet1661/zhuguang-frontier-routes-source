"""Create and reopen the dedicated pump alloy before verifying the shoulder mesh."""
from pathlib import Path
import json
import os
import runpy
import unreal as ue

out=Path(os.environ['WF_948_OUT'])
host=Path(os.environ['WF_948_HOST'])
assert Path(ue.Paths.project_dir()).resolve()==host.resolve()
recipe=json.loads((out/'recipe.json').read_bytes())
phase=os.environ['WF_948_PHASE']
finish=recipe['pumpFinish']
asset,=recipe['createPackages']
assert asset=='/Game/K01Shoulder992/MI_PumpSatin'
edit=ue.MaterialEditingLibrary
lib=ue.EditorAssetLibrary
parent=lib.load_asset(finish['parent'])
assert parent
if phase=='create':
    folder,name=asset.rsplit('/',1)
    mi=ue.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,ue.MaterialInstanceConstant,
                                                           ue.MaterialInstanceConstantFactoryNew())
    assert mi
    edit.set_material_instance_parent(mi,parent)
    edit.set_material_instance_vector_parameter_value(mi,'Tint',ue.LinearColor(*finish['tint'],1))
    for param,value in finish['scalars'].items():
        edit.set_material_instance_scalar_parameter_value(mi,param,value)
    edit.update_material_instance(mi)
    assert lib.save_loaded_asset(mi,False)
mi=lib.load_asset(asset)
assert mi and mi.parent==parent
c=edit.get_material_instance_vector_parameter_value(mi,'Tint')
assert max(abs(a-b) for a,b in zip((c.r,c.g,c.b),finish['tint']))<1e-5
assert all(abs(edit.get_material_instance_scalar_parameter_value(mi,k)-v)<1e-5
           for k,v in finish['scalars'].items())
importer=out.parents[2]/'K01Belly968/native_import.py'
import hashlib
assert hashlib.sha256(importer.read_bytes()).hexdigest()==recipe['importerHash']
runpy.run_path(str(importer),run_name='__main__')
