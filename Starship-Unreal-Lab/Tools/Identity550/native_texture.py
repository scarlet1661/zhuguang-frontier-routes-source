"""Reimport only the private K01 BC texture in the isolated asset host."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF550_LAB']);E=L/'Automation/Evidence/Identity550';phase=os.environ['WF550_PHASE']
assert phase in ('create','reload') and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
path='/Game/Exterior417/Textures/T_K01StarboardHullFore_BC'
def read():
    tex=u.load_asset(path);assert tex
    props={n:str(tex.get_editor_property(n)) for n in ('srgb','compression_settings','compression_no_alpha','mip_gen_settings','lod_group','lod_bias','max_texture_size','address_x','address_y','virtual_texture_streaming')}
    return tex,dict(properties=props,size=[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()])
if phase=='create':
    tex,before=read();assert tex.srgb and tex.compression_settings==u.TextureCompressionSettings.TC_DEFAULT and before['size']==[1024,1024]
    (E/'native/before-settings.json').write_bytes(json.dumps(before).encode())
    source=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-identity-p0/textures/T_K01StarboardHullFore_BC.png'
    task=u.AssetImportTask();task.filename=str(source);task.destination_path=path.rsplit('/',1)[0];task.destination_name=path.rsplit('/',1)[1]
    task.automated=True;task.replace_existing=True;task.replace_existing_settings=False
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);tex=u.load_asset(path);assert u.EditorAssetLibrary.save_loaded_asset(tex,False)
tex,after=read();before=json.loads((E/'native/before-settings.json').read_bytes());assert after==before,(before,after)
(E/'native'/f'{phase}.json').write_bytes((json.dumps(dict(passed=True,phase=phase,asset=path,settingsPreserved=after,geometryChanged=False,materialChanged=False))+'\n').encode())
