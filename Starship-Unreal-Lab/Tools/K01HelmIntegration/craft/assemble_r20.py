"""Build the final assembly from the frozen, reviewed R19 cockpit."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import r20_console_cabinet
import r20_dispatch_card
import r20_foot_editable


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


ev = here.parents[2] / "Automation/Evidence/K01HelmIntegration"
base = Path(bpy.data.filepath)
before = json.loads((ev / "craft-r19/assembly.json").read_bytes())
if base.resolve() != Path(before["source"]).resolve() or digest(base) != before["sha256"]:
    raise ValueError("Input differs from the photographed R19 source")
module = {r["object"]: r["module"] for r in json.loads((ev / "native-r19/source-map.json").read_bytes())["objects"]}
objects = set(bpy.data.objects.keys())
materials = set(bpy.data.materials.keys())
rows = []
for item in r20_console_cabinet.apply():
    rows.append(dict(object=item, module=module[item], action="edit") if isinstance(item, str) else item)
palette = json.loads((ev / "craft-r20/author-finishes/whole-cabin-surfaces.json").read_bytes())
paper = r20_dispatch_card.PAPER
packing = {paper: r20_dispatch_card.bind_print(palette[paper])}
packing.update(r20_foot_editable.bind({name: rec for name, rec in palette.items() if name != paper}))
if set(packing) != set(palette) or materials != set(bpy.data.materials.keys()):
    raise ValueError("Unexpected finish or missing packed preview")
if len({r["object"] for r in rows}) != len(rows):
    raise ValueError("Duplicate asset changes")
if any(r["module"] not in set(module.values()) for r in rows):
    raise ValueError("Unregistered module")
if objects | {r["object"] for r in rows if r["action"] == "add"} != set(bpy.data.objects.keys()):
    raise ValueError("Object inventory does not match declared changes")
bpy.context.view_layer.update()
target = ev / "fit/K01-flightdeck-craft-r20.blend"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
doc = dict(source=str(target), sha256=digest(target), baseSource=str(base), baseSourceSHA256=before["sha256"],
           changes=rows, retireVisuals=before["retireVisuals"], finishMaterials=sorted(palette),
           authorFinishBindings=packing)
(ev / "craft-r20/assembly.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf8")
print("R20 frozen", len(rows), doc["sha256"])
