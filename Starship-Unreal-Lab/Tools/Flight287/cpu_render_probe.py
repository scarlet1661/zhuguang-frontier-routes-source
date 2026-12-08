"""Synthetic CPU render for exercising the shared Blender background entry."""
import bpy, os, sys
from pathlib import Path
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=32
scene.cycles.use_denoising=False
scene.render.resolution_x=512
scene.render.resolution_y=384
scene.render.resolution_percentage=100
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
expected=Path(__file__).resolve().parents[2]/'Automation/Evidence/BlenderBudget289'
assert target.parent==expected and target.name in ('first.png','second.png')
assert os.getenv('OPENBLAS_NUM_THREADS')=='4'
scene.render.filepath=str(target)
bpy.ops.render.render(write_still=True)
