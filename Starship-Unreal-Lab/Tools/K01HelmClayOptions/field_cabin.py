"""Build the field-detail revision on the already calibrated K-01 service cabin."""
import argparse
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import field_station
import field_optics
import field_seat

parser=argparse.ArgumentParser()
parser.add_argument("--out",type=Path,required=True)
parser.add_argument("--baked",action="store_true")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
folder=args.out.resolve().parent
field_station.build(folder)
field_optics.build()
field_seat.build()
bpy.context.scene["crew_reading_lights_at_berth"]=.075
if args.baked:
    import field_gemini
    field_gemini.build()
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()),compress=True)
