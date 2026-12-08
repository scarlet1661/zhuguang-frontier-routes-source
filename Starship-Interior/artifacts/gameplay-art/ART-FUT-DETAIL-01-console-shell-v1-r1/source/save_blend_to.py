# ART-FUT-DETAIL-01 console-shell-v1-r1 (Claude): save the opened .blend to a new path with relative paths remapped for that place
# (the r1 file links the unchanged v1 textures by relative path). Background, no render.
# Usage: blender --background --factory-startup <work .blend> --python save_blend_to.py -- <target .blend>
import bpy, sys, os
target = sys.argv[sys.argv.index("--") + 1:][0]; os.makedirs(os.path.dirname(target), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=target, relative_remap=True, compress=True)
for im in bpy.data.images:
    if im.source == 'FILE': print("IMG", im.name, im.filepath, os.path.exists(bpy.path.abspath(im.filepath)))
print("SAVED_AS", target)
