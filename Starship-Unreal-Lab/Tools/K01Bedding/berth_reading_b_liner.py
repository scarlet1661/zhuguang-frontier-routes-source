"""Folded continuous backing for the selected reading-column arrangement. Ship cm."""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo

OUT = geo.STUDY / "berth-reading-zone-b/backing"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    name = "part_01301"
    slot, = geo.rows[name]["slots"]
    panel = geo.Part(name)
    # Single sheet behind the column and cushion. At the top it folds back under
    # the fixed fabric rail. No projecting bottom lip beside the pillow.
    section = [(-308.38, 195.79), (-308.38, 195.52), (-306.57, 195.33),
               (-306.21, 195.05), (-306.08, 194.77), (-306.08, 66.30),
               (-306.18, 65.97), (-306.54, 65.64), (-308.38, 65.48),
               (-308.38, 65.27), (-306.43, 65.41), (-305.99, 65.80),
               (-305.84, 66.26), (-305.84, 194.82), (-306.04, 195.20),
               (-306.48, 195.57)]
    panel.loft([[(x, y, z) for y, z in section] for x in (88.82, 388.10)], slot, False, True)
    obj = panel.object()
    blend = OUT / "K01-B-berth-liner.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    geo.OUT = OUT
    assets = geo.export([obj])
    row = assets[name]
    row["bindings"] = {slot: "/Game/Wayfarer/Materials/Instances/MI_mat_0239"}
    row["sha256"] = geo.digest(OUT / "fbx" / (Path(row["asset"]).name + ".fbx"))
    (OUT / "geometry.json").write_text(json.dumps(dict(assets=assets, retiredIds=[], testOnly=True),
                                                   indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
