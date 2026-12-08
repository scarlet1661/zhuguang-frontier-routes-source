"""Build once from the R17 editable source and enumerate the precise native edits."""
import hashlib
import importlib
import json
import sys
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from r18_roof_hatch import RETIRED


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


lab = HERE.parents[2]
evidence = lab/"Automation/Evidence/K01HelmIntegration"
before = json.loads((evidence/"craft-r17/assembly.json").read_bytes())
base = Path(bpy.data.filepath)
if base.resolve()!=Path(before["source"]).resolve() or digest(base)!=before["sha256"]:
    raise ValueError("Open the verified R17 author scene")
old_parts = json.loads((evidence/"native-r17/source-map.json").read_bytes())["objects"]
module_for = {part["object"]:part["module"] for part in old_parts}
old_groups = set(module_for.values())
baseline = set(bpy.data.objects.keys())
materials = set(bpy.data.materials.keys())
actors = json.loads((lab/"SourceData/runtime-bindings.json").read_bytes())["actors"]
retired = [a for a in actors if a["actor"] in RETIRED]
if len(retired)!=len(RETIRED) or any(a["kind"]!="visual" or a["collisionEnabled"] or a["blocksPawn"]
                                     or a["mechanism"] for a in retired):
    raise ValueError("The replaced roof fittings must be ordinary display components")
changes=[]
for module in ("r18_console_worktops","r18_seat_finish","r18_roof_hatch"):
    for item in importlib.import_module(module).apply():
        row = {"object":item,"module":module_for[item],"action":"edit"} if isinstance(item,str) else item
        if row["module"] not in old_groups or row["action"] not in {"edit","add"}:
            raise ValueError(("Unknown module/action",row))
        if row["action"]=="edit" and module_for.get(row["object"])!=row["module"]:
            raise ValueError(("Changed module",row))
        obj=bpy.data.objects[row["object"]]
        if obj.hide_render or not obj.visible_camera:
            raise ValueError(("Invisible authoring edit",row))
        changes.append(row)
added={r["object"] for r in changes if r["action"]=="add"}
if len(set(r["object"] for r in changes))!=len(changes) or set(bpy.data.objects.keys())!=baseline|added:
    raise ValueError("Unexpected, missing or overlapping geometry")
if materials!=set(bpy.data.materials.keys()):
    raise ValueError("New finish lacking an approved native binding")
source=evidence/"fit/K01-flightdeck-craft-r18.blend"
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
record=dict(source=str(source),sha256=digest(source),baseSource=str(base),baseSourceSHA256=before["sha256"],
            changes=changes,retireVisuals=RETIRED)
out=evidence/"craft-r18/assembly.json"
out.write_text(json.dumps(record,indent=2)+"\n",encoding="utf8")
print(f"R18 frozen: {len(changes)} display objects, {len(retired)} superseded roof visuals, {record['sha256']}")
