"""Assemble R8 from the installed R7 finish, with all prior components still editable."""
import bpy
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import r8_cockpit_returns
import r8_seat_entry

out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
base = Path(bpy.data.filepath)
if base.name != "K01-flightdeck-craft-r7-finish.blend" or base == out:
    raise ValueError("Start from the accepted installed R7 source and write a new file")
r8_cockpit_returns.build()
r8_seat_entry.build()
bpy.context.view_layer.update()
groups = {c.name:[o.name for o in c.objects] for c in bpy.data.collections if c.name.startswith("R8 |")}
if len(groups)<5 or not all(groups.values()):
    raise ValueError("Whole-cabin assembly incomplete")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report=out.parent.parent/"craft-r8"/"assembly.json"
report.parent.mkdir(exist_ok=True,parents=True)
report.write_text(json.dumps({"base":str(base),"source":str(out),"groups":groups,"beddingSamples":r8_cockpit_returns.measurements},indent=2),encoding="utf8")
print([(k,len(v)) for k,v in groups.items()],flush=True)
