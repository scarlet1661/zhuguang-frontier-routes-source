"""Merge the photographed R13 cockpit repairs into the editable ship, preserving unrelated parts."""
import bpy
import hashlib
import importlib
import json
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
evidence = folder.parents[2]/"Automation/Evidence/K01HelmIntegration"
src = Path(bpy.data.filepath)
before = json.loads((evidence/"craft-r13/assembly.json").read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


if src.resolve()!=Path(before["source"]).resolve() or digest(src)!=before["sha256"]:
    raise ValueError("The cockpit must be assembled from the audited R13 source")
module_map={o["object"]:o["module"] for o in json.loads((evidence/"native-r13/source-map.json").read_bytes())["objects"]}
old_objects=set(bpy.data.objects.keys())
old_materials=set(bpy.data.materials.keys())
changes=[]
records={}
for component in ("r14_brow_fit","r14_console_return","r14_liners","r14_legacy_pins","r14_gasper"):
    updated=importlib.import_module(component).apply()
    if isinstance(updated,tuple):
        updated,records[component]=updated
    for row in updated:
        if isinstance(row,str):
            row={"object":row,"module":module_map[row],"action":"edit"}
        changes.append(row)

if len(set(r["object"] for r in changes))!=len(changes):
    raise ValueError("Repeated object edit")
for row in changes:
    if row["action"]!="add" and module_map.get(row["object"])!=row["module"]:
        raise ValueError(("Wrong original module",row))
    if row["action"]!="remove":
        o=bpy.data.objects[row["object"]]
        if o.hide_render or not o.visible_camera:
            raise ValueError(("Source object is not visible",o.name))
if old_materials!=set(bpy.data.materials.keys()):
    raise ValueError("Repairs should reuse existing finishes")
add={r["object"] for r in changes if r["action"]=="add"}
remove={r["object"] for r in changes if r["action"]=="remove"}
if set(bpy.data.objects.keys())!=(old_objects-remove)|add:
    raise ValueError("Unlisted objects created or removed")
out=evidence/"craft-r14"
out.mkdir(exist_ok=True)
final=evidence/"fit/K01-flightdeck-craft-r14.blend"
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(final),compress=True)
receipt={"source":str(final),"sha256":digest(final),"baseSource":str(src),"baseSourceSHA256":before["sha256"],
         "changes":changes,"sourceChecks":records}
(out/"assembly.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")
print(final,len(changes),receipt["sha256"])

