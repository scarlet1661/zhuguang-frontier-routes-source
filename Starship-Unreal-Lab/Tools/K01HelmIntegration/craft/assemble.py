"""Layer the R7 service parts on the editable, already glass-fitted K01 source."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import glare_detail
import seat_back_detail
import wing_detail

target=Path(sys.argv[sys.argv.index("--")+1]).resolve()
if target == Path(bpy.data.filepath).resolve():
    raise ValueError("The fitted R6 source must stay available")
if any(c.name.startswith("R7 |") for c in bpy.data.collections):
    raise ValueError("Expected the fitted pre-R7 source")
glare_detail.build()
wing_detail.build()
seat_back_detail.build()
target.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
for c in bpy.data.collections:
    if c.name.startswith("R7 |"):
        print(c.name,len(c.objects),flush=True)
