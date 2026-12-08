# ART-FUT-DETAIL-01 console-shell-v1 (Claude): read-only listing of the delivered .blend (texture links resolve, collections, materials).
# Usage: blender --background --factory-startup <ConsoleShell_v1.blend> --python list_blend_contents.py   (does not save)
import bpy, os
for im in bpy.data.images:
    if im.source == 'FILE': print("IMG", im.name, im.filepath, os.path.exists(bpy.path.abspath(im.filepath)))
for c in bpy.data.collections: print("COLL", c.name, sorted(o.name for o in c.objects))
print("MATS", sorted(m.name for m in bpy.data.materials))
