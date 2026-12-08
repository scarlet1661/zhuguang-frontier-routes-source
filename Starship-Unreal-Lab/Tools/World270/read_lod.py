"""NullRHI readback of the accepted station meshes in the MAIN269 material host."""
import json
import os
from pathlib import Path
import unreal

root=Path(unreal.Paths.project_dir()).resolve()
assert os.environ["WAYFARER_WORLD270_READ"]=="1"
assert json.loads((root/"world269-marker.json").read_text())["task"]=="MAIN269"
units=json.loads((root/"Input/plan.json").read_text(encoding="utf-8"))["units"]
editor=unreal.get_default_object(unreal.StaticMeshEditorSubsystem)
rows=[]
for unit in units:
    mesh=unreal.load_asset("/Game/World269Ready/Meshes/"+unit["unit"])
    assert mesh and editor.get_lod_count(mesh)==3
    rows.append({"name":unit["unit"],"screens":list(editor.get_lod_screen_sizes(mesh)),
                 "radiusCm":mesh.get_bounds().sphere_radius})
(root/"screen-read270.json").write_text(json.dumps(rows,indent=2),"utf-8")
