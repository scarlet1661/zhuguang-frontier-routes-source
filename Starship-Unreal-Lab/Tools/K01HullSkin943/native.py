"""Import the two private, linear packed maps at the virtual paths used by MAIN942."""
import json
import os
from pathlib import Path
import unreal as ue

dest=Path(os.environ["WF_943_DEST"])
assert Path(ue.Paths.project_dir()).resolve()==Path(os.environ["WF_943_HOST"]).resolve()
phase=os.environ["WF_943_PHASE"]
info={}
folder="/Game/K01HullSkin941"
for name in ("T_K01_ShoulderSkin_Masks","T_K01_PressedSkin_Slope"):
    if phase=="create":
        task=ue.AssetImportTask()
        task.filename=str(dest/(name+".png"))
        task.destination_path=folder
        task.destination_name=name
        task.automated=True
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths)==1
    tex=ue.EditorAssetLibrary.load_asset(folder+"/"+name)
    if phase=="create":
        tex.srgb=False
        tex.compression_settings=ue.TextureCompressionSettings.TC_MASKS
        tex.compression_no_alpha=True
        tex.never_stream=True
        tex.address_x=tex.address_y=ue.TextureAddress.TA_CLAMP
        assert ue.EditorAssetLibrary.save_loaded_asset(tex,False)
    assert not tex.srgb and tex.compression_settings==ue.TextureCompressionSettings.TC_MASKS
    assert tex.never_stream and tex.address_x==tex.address_y==ue.TextureAddress.TA_CLAMP
    info[name]=[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()]
    assert info[name]==[2048,2048]
(dest/(phase+".json")).write_text(json.dumps(info,indent=2))
