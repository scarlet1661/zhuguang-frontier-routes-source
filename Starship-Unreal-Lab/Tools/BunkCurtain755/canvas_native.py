"""Create the two-sided matte woven cloth in the review host, then import the visual LOD."""
from pathlib import Path
import json
import os
import runpy

import unreal as u


lab=Path(os.environ["WF_DECK_LAB"])
out=Path(os.environ["WF_VISUAL_STUDY_DIR"])
creating=os.environ["WF_DECK_PHASE"]=="import"
assert Path(u.Paths.project_dir()).resolve()==(lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
folder="/Game/Wayfarer/BunkCurtain755"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
material_path=folder+"/M_K01_BerthCanvas"


def save(asset):
    assert lib.save_loaded_asset(asset,False),asset.get_path_name()


maps={}
for suffix in ("BC","N"):
    name="T_K01_BerthCanvas_"+suffix
    dest=folder+"/"+name
    is_normal=suffix=="N"
    if creating:
        task=u.AssetImportTask()
        task.filename=str(out/"textures"/(name+".png"))
        task.destination_path=folder
        task.destination_name=name
        task.automated=True
        task.replace_existing=False
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths)==1,name
        tex=lib.load_asset(dest)
        tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP if is_normal else u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb",not is_normal)
        tex.set_editor_property("address_x",u.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y",u.TextureAddress.TA_CLAMP)
        save(tex)
    maps[suffix]=lib.load_asset(dest)
    assert maps[suffix] and maps[suffix].srgb==(not is_normal)

if creating:
    assert not lib.does_asset_exist(material_path)
    m=tools.create_asset("M_K01_BerthCanvas",folder,u.Material,u.MaterialFactoryNew())
    m.set_editor_property("two_sided",True)
    for suffix,prop in (("BC",u.MaterialProperty.MP_BASE_COLOR),("N",u.MaterialProperty.MP_NORMAL)):
        node=edit.create_material_expression(m,u.MaterialExpressionTextureSample)
        node.set_editor_property("texture",maps[suffix])
        node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_NORMAL if suffix=="N" else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        assert edit.connect_material_property(node,"RGB",prop)
    for value,prop in ((.93,u.MaterialProperty.MP_ROUGHNESS),(.18,u.MaterialProperty.MP_SPECULAR)):
        node=edit.create_material_expression(m,u.MaterialExpressionConstant)
        node.set_editor_property("r",value)
        assert edit.connect_material_property(node,"",prop)
    edit.recompile_material(m)
    save(m)
m=lib.load_asset(material_path)
assert m and m.get_editor_property("two_sided")
runpy.run_path(str(lab/"Tools/CargoDeck753/native.py"),run_name="__main__")
material_record={"material":material_path,"twoSided":True,
                 "textures":{k:v.get_path_name() for k,v in maps.items()},
                 "sRGB":{k:v.srgb for k,v in maps.items()}}
(out/("material-"+os.environ["WF_DECK_PHASE"]+".json")).write_text(json.dumps(material_record,indent=2),encoding="utf8")
