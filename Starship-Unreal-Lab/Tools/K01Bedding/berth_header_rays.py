"""Check the paths from the low lens past the books to the real ceiling. Run in Blender."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import berth_fold_clearance as rays

OUT = rays.STUDY / "berth-header-plain-a"
BASE = rays.STUDY / "berth-shelf-fold-a"


def overlay(mesh, folder, rows):
    for src in sorted(folder.glob("*.fbx")):
        mesh.update(rays.raw_fbx(src, rows))


def main():
    plugin = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(plugin.parent))
    source = rays.read(rays.ROOT/"SourceData/import-manifest.json")
    rows = {row["id"]: row for row in source["parts"] + source["labels"]}
    mesh, _ = rays.select_geometry(True)
    overlay(mesh, BASE/"fixture-correction/fbx",rows)
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    forecast = args[:1] == ["forecast"]
    if forecast:
        for retired in ("part_02638","part_02639","part_02640","part_01410",
                        "part_02647","part_02648","text_part_02642"):
            mesh.pop(retired,None)
        lens = list(map(float,args[1:4]))
    else:
        geometry = rays.read(OUT/"geometry.json")
        for retired in geometry["retiredIds"]:
            mesh.pop(retired,None)
        overlay(mesh,OUT/"fbx",rows)
        lens = geometry["newLensCm"]
    chart = rays.read(rays.OPTICS/"optics.json")
    plate = rays.read(rays.OPTICS/"projection-focus/plate.json")
    targets = rays.optical_targets(chart, plate)
    scene = rays.Scene(mesh)
    light, _ = rays.coverage(scene, np.asarray(lens), targets)
    result = dict(lensCm=lens, projector=light)
    if not forecast:
        pillow, _ = rays.coverage(scene, rays.PILLOW_EYE, targets)
        result["pillow"] = pillow
        (OUT/"lens-clearance.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result), flush=True)


if __name__=="__main__":
    main()
