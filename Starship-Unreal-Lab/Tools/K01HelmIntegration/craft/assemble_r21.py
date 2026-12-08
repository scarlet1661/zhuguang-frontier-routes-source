"""Freeze the wall or heel-deck correction on its verified immediate predecessor."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


ev = here.parents[2] / "Automation/Evidence/K01HelmIntegration"
rev = int(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else 21
if rev not in (21,22):
    raise ValueError("Unrecognised repair stage")
previous = json.loads((ev / f"craft-r{rev-1}/assembly.json").read_bytes())
base = Path(bpy.data.filepath)
if base.resolve() != Path(previous["source"]).resolve() or sha(base) != previous["sha256"]:
    raise ValueError("Source differs from photographed predecessor")
module = {r["object"]:r["module"] for r in json.loads((ev / f"native-r{rev-1}/source-map.json").read_bytes())["objects"]}
inventory = set(bpy.data.objects.keys())
materials = set(bpy.data.materials.keys())
if rev == 21:
    import r21_cabinet_repair
    import r21_tray_finish
    changes = r21_cabinet_repair.apply() + r21_tray_finish.apply()
else:
    import r22_pedal_deck
    changes = r22_pedal_deck.apply()
rows = [dict(object=r,module=module[r],action="edit") if isinstance(r,str) else r for r in changes]
if not rows or len(rows) != len({r["object"] for r in rows}):
    raise ValueError("Missing or repeated wall part")
if set(bpy.data.materials.keys()) != materials or set(bpy.data.objects.keys()) != inventory | {
        r["object"] for r in rows if r["action"] == "add"}:
    raise ValueError("Unexpected new asset")
bpy.context.view_layer.update()
target = ev / f"fit/K01-flightdeck-craft-r{rev}.blend"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
doc = dict(source=str(target), sha256=sha(target), baseSource=str(base), baseSourceSHA256=previous["sha256"],
           changes=rows, retireVisuals=previous["retireVisuals"], finishMaterials=[],
           authorFinishBindings=previous["authorFinishBindings"])
out = ev / f"craft-r{rev}/assembly.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(doc, indent=2)+"\n",encoding="utf8")
print(f"R{rev} frozen",len(rows),doc["sha256"])
