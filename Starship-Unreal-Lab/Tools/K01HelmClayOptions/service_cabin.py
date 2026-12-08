"""Build a new editable cockpit revision on the frozen complete cabin."""
import argparse
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import cabin_outfit
import working_surfaces

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--trim-check",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    cabin_outfit.build()
    working_surfaces.build()
    if not args.trim_check:
        import service_console
        service_console.build()
    scene=bpy.context.scene
    scene.camera=bpy.data.objects["Pilot | original eye looking down"]
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    args.out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()),compress=True)

if __name__=="__main__":
    main()
