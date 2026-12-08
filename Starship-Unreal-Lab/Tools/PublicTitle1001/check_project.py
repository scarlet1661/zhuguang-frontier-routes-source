"""Run through Unreal's Python commandlet to verify the renamed Epic library project."""
import json
from pathlib import Path
import unreal

root=Path(__file__).resolve().parents[2]
project=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())).resolve()
assert project==root/'逐光：边境航线.uproject',project
assert unreal.EditorAssetLibrary.does_asset_exist('/Game/Wayfarer/Maps/WayfarerPlay')
assert project.with_suffix('.png').is_file()
out=root/'Automation/Evidence/PublicTitle1001/epic'
out.mkdir(exist_ok=True,parents=True)
(out/'engine-project.json').write_text(json.dumps(dict(
    openedProject=str(project),cover=str(project.with_suffix('.png')),playMap=True,
    engine=unreal.SystemLibrary.get_engine_version()),ensure_ascii=False,indent=2),encoding='utf-8')
