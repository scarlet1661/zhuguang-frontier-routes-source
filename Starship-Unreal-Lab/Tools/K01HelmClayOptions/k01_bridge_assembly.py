"""Assemble the isolated civilian freight helm on the frozen pilot-seat master."""
from pathlib import Path
import json
import sys
import bpy

tools = Path(__file__).resolve().parent
sys.path.insert(0, str(tools))
from k01_bridge_frame import build as frame
from k01_bridge_displays import build as displays
from k01_bridge_controls import build as controls

destination = Path(sys.argv[sys.argv.index("--")+1]).resolve()
destination.mkdir(parents=True, exist_ok=True)
baseline = Path(bpy.data.filepath)
groups = (frame(), displays(), controls())
for group in groups:
    group["inspectionBatch"] = "K01 freight bridge"
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.context.scene.camera = bpy.data.objects["K01 normal seated view"]
report = {"source": baseline.name, "unit": "ship cm",
          "eye": list(bpy.context.scene.camera.matrix_world.translation),
          "groups": {g.name: len(g.objects) for g in groups},
          "nativeOnly": True, "staticDisplayArtwork": True}
(destination/"assembly.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(destination/"K01-freight-bridge.blend"),compress=True)
