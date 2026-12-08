"""Assemble the complete R9 master from the verified R8 editable hull."""
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r9_flightstation

source=Path(bpy.data.filepath)
if source.name!="K01-flightdeck-craft-r8.blend":
    raise ValueError("Open the frozen R8 master")
args=sys.argv[sys.argv.index("--")+1:]
r9_flightstation.build()
if args and args[0]=="--front-only":
    print("R9 front fitted",r9_flightstation.measurements)
else:
    import r9_after_cabin
    r9_after_cabin.build()
    bpy.context.view_layer.update()
    groups={c.name:[o.name for o in c.objects] for c in bpy.data.collections if c.name.startswith("R9 |")}
    if len(groups)<5 or any(not group for group in groups.values()):
        raise ValueError(groups.keys())
    out=Path(args[0]).resolve()
    if source==out:
        raise ValueError("Preserve the current baseline")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    folder=out.parent.parent/"craft-r9"
    folder.mkdir(exist_ok=True)
    (folder/"assembly.json").write_text(json.dumps({"base":str(source),"source":str(out),
        "groups":groups,"measurementsCm":r9_flightstation.measurements},indent=1),encoding="utf-8")
