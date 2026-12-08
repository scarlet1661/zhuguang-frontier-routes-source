"""Bind the cockpit's authored physical finishes and read every parameter back in Unreal."""
import json
import os
from pathlib import Path

import unreal as u

out=Path(os.environ["K01_NATIVE_OUT"])
plan=json.loads((out/"whole-cabin-surfaces.json").read_bytes())
assets=u.EditorAssetLibrary
materials=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
result={}
for name,record in plan.items():
    target="/Game/K01HelmNative/Materials/"+record["instance"]
    mi=assets.load_asset(target)
    if not isinstance(mi,u.MaterialInstanceConstant):
        raise ValueError(target)
    for param,meta in record["maps"].items():
        current=materials.get_material_instance_texture_parameter_value(mi,param)
        if current.get_name() not in (meta["before"],meta["after"]):
            raise ValueError((name,param,current.get_name(),meta))
        path="/Game/K01HelmNative/Textures/"+meta["after"]
        tex=assets.load_asset(path) if assets.does_asset_exist(path) else None
        if tex is None:
            task=u.AssetImportTask()
            task.filename=meta["file"]
            task.destination_path="/Game/K01HelmNative/Textures"
            task.automated=True
            task.save=False
            tools.import_asset_tasks([task])
            tex=assets.load_asset(path)
            tex.set_editor_property("srgb",param=="BaseColor")
            if param=="Normal":
                tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP)
            elif param=="ORM":
                tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_MASKS)
            assets.set_metadata_tag(tex,"K01SourceSHA256",meta["sha256"])
            tex.modify()
            assets.save_loaded_asset(tex,False)
        if assets.get_metadata_tag(tex,"K01SourceSHA256")!=meta["sha256"]:
            raise ValueError((name,param,"unexpected texture source"))
        materials.set_material_instance_texture_parameter_value(mi,param,tex)
    materials.update_material_instance(mi)
    assets.save_loaded_asset(mi,False)
    bound={key:materials.get_material_instance_texture_parameter_value(mi,key).get_name()
           for key in record["maps"]}
    if bound!={key:v["after"] for key,v in record["maps"].items()}:
        raise ValueError((target,bound))
    result[name]=bound
(out/"whole-cabin-finish-readback.json").write_text(json.dumps(result,indent=1),encoding="utf-8")
