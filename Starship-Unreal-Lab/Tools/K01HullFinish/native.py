"""Reimport only the three active packed masks, with their original sampler settings."""
from pathlib import Path
import hashlib
import json
import os
import unreal as ue

out=Path(os.environ['WF_948_OUT'])
assert Path(ue.Paths.project_dir()).resolve()==Path(os.environ['WF_948_HOST']).resolve()
phase=os.environ['WF_948_PHASE']
recipe=json.loads((out/'recipe.json').read_bytes())
record={}
attrs=['srgb','compression_settings','compression_no_alpha','never_stream','address_x','address_y','mip_gen_settings','lod_group']
for asset,row in recipe['maps'].items():
    tex=ue.EditorAssetLibrary.load_asset(asset)
    config={key:tex.get_editor_property(key) for key in attrs}
    assert not config['srgb'] and config['compression_settings']==ue.TextureCompressionSettings.TC_MASKS
    if phase=='create':
        assert hashlib.sha256(Path(row['file']).read_bytes()).hexdigest()==row['sha256']
        task=ue.AssetImportTask()
        task.filename=row['file']
        task.destination_path,task.destination_name=asset.rsplit('/',1)
        task.automated=True
        task.replace_existing=True
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex=ue.EditorAssetLibrary.load_asset(asset)
        assert len(task.imported_object_paths)==1 and task.imported_object_paths[0]==tex.get_path_name()
        for key,value in config.items():
            tex.set_editor_property(key,value)
        assert ue.EditorAssetLibrary.save_loaded_asset(tex,False)
    assert (tex.blueprint_get_size_x(),tex.blueprint_get_size_y())==(2048,2048)
    record[asset]={key:str(tex.get_editor_property(key)) for key in attrs}
(out/(phase+'.json')).write_text(json.dumps(record,indent=2))
