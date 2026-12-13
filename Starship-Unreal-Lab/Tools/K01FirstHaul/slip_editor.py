"""First-haul loose paper. The original R34 rack, mesh and UV coordinates remain untouched."""
from pathlib import Path
import os
import unreal as U
root=Path(os.environ['FIRST_HAUL_SLIP'])
assert root.is_absolute() and (root/'IsolatedSlip').read_text()=='994'
assert '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert Path(U.Paths.convert_relative_path_to_full(U.Paths.project_dir())).resolve()==root.resolve()
lib=U.EditorAssetLibrary
task=U.AssetImportTask()
task.filename=str(root/'T_DeckClear.png')
task.destination_path='/Game/FirstHaulSlip'
task.automated=True
U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert len(task.imported_object_paths)==1
tex=lib.load_asset(task.destination_path+'/T_DeckClear')
assert isinstance(tex,U.Texture2D)
for k,v in dict(srgb=True,compression_no_alpha=True,never_stream=True,
                compression_settings=U.TextureCompressionSettings.TC_DEFAULT,
                mip_gen_settings=U.TextureMipGenSettings.TMGS_SHARPEN1,
                address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP).items():
    tex.set_editor_property(k,v)
assert lib.save_loaded_asset(tex,False)
(root/'slip.ok').write_text(str(tex.get_name()))
