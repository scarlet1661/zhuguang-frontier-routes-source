"""Freeze the actual R18 review corrections, keeping curved seats, physical screens and all working parts."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import r19_console_coating
import r19_crown_landing
import r19_shoulder_seam
import r19_supported_hardware
from r19_seat_editable import bind_preview as pack_finishes


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


ev=here.parents[2]/"Automation/Evidence/K01HelmIntegration"
base=Path(bpy.data.filepath)
before=json.loads((ev/"craft-r18/assembly.json").read_bytes())
if base.resolve()!=Path(before["source"]).resolve() or sha(base)!=before["sha256"]:
    raise ValueError("Source is not the frozen R18 cabin")
original={p["object"]:p["module"] for p in json.loads((ev/"native-r18/source-map.json").read_bytes())["objects"]}
objects=set(bpy.data.objects.keys());materials=set(bpy.data.materials.keys())
rows=[]
for module in (r19_crown_landing,r19_supported_hardware,r19_console_coating,r19_shoulder_seam):
    for r in module.apply():
        rows.append(dict(object=r,module=original[r],action="edit") if isinstance(r,str) else r)
# Move the hatch's sheet stock to the actual desaturated cabin-enamel response.
# Its retaining trim, latch, seal and slide hooks keep their individual finishes.
skin=bpy.data.objects[r19_crown_landing.SKIN]
slot=skin.data.materials.find("Binnacle | field-grey stoved enamel")
if slot<0:raise ValueError("Unknown hatch surface")
skin.data.materials[slot]=bpy.data.materials["Sidewall | desaturated enamel"]
palette=ev/"craft-r19/author-finishes/whole-cabin-surfaces.json"
packing=pack_finishes(palette)
finishes=sorted(json.loads(palette.read_bytes()))
if len(finishes)!=4 or set(bpy.data.materials.keys())!=materials:raise ValueError("Unexpected surface change")
if len({r["object"] for r in rows})!=len(rows):raise ValueError("Repeated geometry edits")
if objects|{r["object"] for r in rows if r["action"]=="add"}!=set(bpy.data.objects.keys()):
    raise ValueError("Unlisted geometry")
if any(r["module"] not in set(original.values()) for r in rows):raise ValueError("Unregistered module")
target=ev/"fit/K01-flightdeck-craft-r19.blend"
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
doc=dict(source=str(target),sha256=sha(target),baseSource=str(base),baseSourceSHA256=before["sha256"],
         changes=rows,retireVisuals=before["retireVisuals"],finishMaterials=finishes,authorFinishBindings=packing)
(ev/"craft-r19/assembly.json").write_text(json.dumps(doc,indent=2)+"\n",encoding="utf8")
print("R19 frozen",len(rows),doc["sha256"])
