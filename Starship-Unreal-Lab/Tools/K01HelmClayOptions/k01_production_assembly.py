"""Build the isolated production finish from the already-approved freight layout."""
import argparse
import importlib
from pathlib import Path
import sys
import bpy

parser=argparse.ArgumentParser()
parser.add_argument("destination",type=Path)
parser.add_argument("--modules",nargs="+",default=["cowl","selector","optics"])
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
args.destination.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(Path(__file__).resolve().parent))
for key in args.modules:
    module=importlib.import_module("k01_production_"+key)
    module.build()
if "optics" in args.modules:
    art = args.destination.resolve() / "components" / "flight.png"
    panel = bpy.data.objects["K01 flight | LCD on recessed bonded layer"]
    artwork = next(node for node in panel.active_material.node_tree.nodes if node.type == "TEX_IMAGE")
    artwork.image = bpy.data.images.load(str(art), check_existing=True)
    artwork.image.pack()
bpy.context.view_layer.update()
bpy.context.scene.camera=bpy.data.objects["K01 normal seated view"]
bpy.context.preferences.filepaths.save_version=0
path=args.destination.resolve()/"K01-production-helm.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
