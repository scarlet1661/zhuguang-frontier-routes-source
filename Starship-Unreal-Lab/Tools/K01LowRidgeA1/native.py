"""Run original 828 LOD0 reimporter against the isolated A1 FBX."""
import os
import runpy
import sys
from pathlib import Path

lab=Path(os.environ["WF_EXTERIOR_LAB"])
scripts=lab/"Tools/Exterior748"
sys.path.insert(0,str(scripts))
import shell828_assets
root=lab/"Automation/Evidence/K01LowRidgeA1"
out=Path(os.environ.get("WF_A1_CLIENT",str(root/"client")))
assert out.parent.resolve()==root.resolve() and out.name in ("client","client-r2","client-r3","client-r3b","client-r3c","client-r3d")
shell828_assets.OUT=out
assert list(shell828_assets.NAMES)==["part_02484"]
runpy.run_path(str(scripts/"shell828_native.py"))
