"""Correct one private texture's numerical encoding; no mesh/material mutation."""
import json, os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF545_LAB']);E=L/'Automation/Evidence/Meadow545'
phase=os.environ['WF545_PHASE'];lib=u.EditorAssetLibrary
assert phase in ('create','reload') and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
path='/Game/Wayfarer/Meadow540/Textures/T_W07_FreightCore_BC'
if phase=='create':
    task=u.AssetImportTask();task.filename=str(E/'input/T_W07_FreightCore_BC.png')
    task.destination_path=path.rsplit('/',1)[0];task.destination_name=path.rsplit('/',1)[1]
    task.automated=True;task.replace_existing=True;task.replace_existing_settings=False
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=u.load_asset(path);assert tex
    tex.set_editor_property('srgb',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property('compression_no_alpha',True)
    assert lib.save_loaded_asset(tex,False)
tex=u.load_asset(path);assert tex and tex.srgb and tex.compression_no_alpha
assert tex.compression_settings==u.TextureCompressionSettings.TC_DEFAULT
assert tex.blueprint_get_size_x()==1024 and tex.blueprint_get_size_y()==1024
(E/'native'/f'{phase}.json').write_bytes((json.dumps(dict(passed=True,phase=phase,asset=path,sRGB=True,compression='BC1',size=[1024,1024],meshChanged=False,materialChanged=False))+'\n').encode())
