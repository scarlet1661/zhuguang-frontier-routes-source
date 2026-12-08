"""Import the upholstered seat into the temporary Unreal host with a tileable woven material."""
import json
import os
from pathlib import Path
import runpy

import unreal as u

lab=Path(os.environ["WF_DECK_LAB"])
out=Path(os.environ["WF_VISUAL_STUDY_DIR"])
assert Path(u.Paths.project_dir()).resolve()==(lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
folder="/Game/Wayfarer/PilotSeat756"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
phase=os.environ["WF_DECK_PHASE"]
maps={}
for suffix in ("BC","N"):
    name="T_K01_SeatWeave_"+suffix
    if phase=="import":
        assert not lib.does_asset_exist(folder+"/"+name)
        task=u.AssetImportTask()
        task.filename=str(out/"textures"/(name+".png"))
        task.destination_path=folder
        task.destination_name=name
        task.automated=True
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths)==1
        tex=lib.load_asset(folder+"/"+name)
        tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP if suffix=="N" else u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb",suffix=="BC")
        assert lib.save_loaded_asset(tex,False)
    maps[suffix]=lib.load_asset(folder+"/"+name)
    assert maps[suffix] and maps[suffix].srgb==(suffix=="BC")
    assert maps[suffix].address_x==u.TextureAddress.TA_WRAP and maps[suffix].address_y==u.TextureAddress.TA_WRAP
path=folder+"/M_K01_SeatWeave"
if phase=="import":
    assert not lib.does_asset_exist(path)
    m=tools.create_asset("M_K01_SeatWeave",folder,u.Material,u.MaterialFactoryNew())
    for suffix,prop in (("BC",u.MaterialProperty.MP_BASE_COLOR),("N",u.MaterialProperty.MP_NORMAL)):
        node=edit.create_material_expression(m,u.MaterialExpressionTextureSample)
        node.set_editor_property("texture",maps[suffix])
        node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_NORMAL if suffix=="N" else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        assert edit.connect_material_property(node,"RGB",prop)
    for value,prop in ((.83,u.MaterialProperty.MP_ROUGHNESS),(.27,u.MaterialProperty.MP_SPECULAR)):
        node=edit.create_material_expression(m,u.MaterialExpressionConstant)
        node.set_editor_property("r",value)
        assert edit.connect_material_property(node,"",prop)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)
assert lib.load_asset(path)
runpy.run_path(str(lab/"Tools/CargoDeck753/native.py"),run_name="__main__")
(out/("fabric-"+phase+".json")).write_text(json.dumps({k:v.get_path_name() for k,v in maps.items()},indent=2),encoding="utf8")
