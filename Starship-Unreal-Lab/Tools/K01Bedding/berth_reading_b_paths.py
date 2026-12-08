"""Check the new book-shelf optics against cumulative K-01 geometry and the unchanged ceiling."""
import json
import re
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import berth_fold_clearance as rays
from berth_header_rays import overlay

OUT = rays.STUDY / "berth-reading-zone-b"


def main():
    sys.path.insert(0, str(next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")).parent))
    manifest = rays.read(rays.ROOT / "SourceData/import-manifest.json")
    rows = {r["id"]: r for r in manifest["parts"] + manifest["labels"]}
    mesh, _ = rays.select_geometry(True)
    # Static-label source FBXs include mission headings retired by InstallFreightArt.
    private = rays.ROOT / "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private"
    freight = (private / "WayfarerFreightArt.h").read_text("utf8").split("Retired(){", 1)[1]
    hidden = re.findall(r'TEXT\("(text_part_\d+)"\)', freight.split("return V;", 1)[0])
    for key in hidden:
        mesh.pop(key, None)
    for group in ("berth-shelf-fold-a/fixture-correction", "berth-header-plain-a",
                  "berth-header-fabric-continuous", "berth-reading-zone-b"):
        folder = rays.STUDY / group
        model = rays.read(folder / "geometry.json")
        for key in model.get("retiredIds", []):
            mesh.pop(key, None)
        overlay(mesh, folder / "fbx", rows)
    scene = rays.Scene(mesh)
    targets = rays.optical_targets(rays.read(rays.OPTICS / "optics.json"),
                                   rays.read(rays.OPTICS / "projection-focus/plate.json"))
    origin = np.array(model["newLensCm"])
    projector, _ = rays.coverage(scene, origin, targets)
    pillow, _ = rays.coverage(scene, rays.PILLOW_EYE, targets)
    trace = dict(lensCm=origin.tolist(), runtimeRetiredLabels=hidden, projector=projector, pillow=pillow)
    (OUT / "ray-clearance.json").write_text(json.dumps(trace, indent=2), encoding="utf8")
    print(trace)
    assert all(item["visible"] == item["total"] for item in (projector, pillow))


if __name__ == "__main__":
    main()
