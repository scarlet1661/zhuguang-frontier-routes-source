"""Assemble the neighbouring instrument housings from the reviewed red-kestrel source."""
import argparse
import importlib
from pathlib import Path
import sys
import bpy

parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
parser.add_argument("--family", choices=("working","line"), default="working")
parser.add_argument("--parts", nargs="+")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
sys.path.insert(0, str(Path(__file__).resolve().parent))
parts = args.parts or (["junctions","port","light"] if args.family=="working" else ["pedals","instruments","air","footwell"])
for part in parts:
    importlib.import_module("k01_"+args.family+"_"+part).build()
bpy.context.view_layer.update()
args.destination.parent.mkdir(exist_ok=True, parents=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(args.destination.resolve()), compress=True)
