"""Preserve the R14 release candidate; apply the final photographed rubber-end correction."""
import bpy
import hashlib
import importlib
import json
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
evidence=here.parents[2]/"Automation/Evidence/K01HelmIntegration"
prior=json.loads((evidence/"craft-r14/assembly.json").read_bytes())

def digest(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

base=Path(bpy.data.filepath)
if base.resolve()!=Path(prior["source"]).resolve() or digest(base)!=prior["sha256"]:
    raise ValueError("Open the frozen R14 source")
modules={r["object"]:r["module"] for r in json.loads((evidence/"native-r14/source-map.json").read_bytes())["objects"]}
scripts=["r15_boot_terminal"]
if "--brow-cap" in sys.argv:scripts.append("r15_brow_cap")
edits=[]
for name in scripts:
    for obj in importlib.import_module(name).apply():
        edits.append(dict(module=modules[obj],object=obj,action="edit"))
if not edits or len(edits)>3:raise ValueError(edits)
target=evidence/"fit/K01-flightdeck-craft-r15.blend"
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
dst=evidence/"craft-r15";dst.mkdir(exist_ok=True)
receipt=dict(source=str(target),sha256=digest(target),baseSource=str(base),baseSourceSHA256=prior["sha256"],changes=edits)
(dst/"assembly.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
print(receipt)

