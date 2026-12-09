"""Report the exact finishes on the stowed crew headset and its neighbour wall."""
import bpy
from pathlib import Path

NAMES = ("Crew headset | moulded ear housing", "Crew headset | curved padded headband",
         "Crew headset | hollow ear seal", "Crew headset | stowed bracket",
         "Crew headset | bracket screw")
for name in NAMES:
    obj = bpy.data.objects.get(name)
    if obj is None:
        continue
    used = {}
    for poly in obj.data.polygons:
        if poly.material_index < len(obj.data.materials):
            mat = obj.data.materials[poly.material_index]
            used[mat.name if mat else None] = used.get(mat.name if mat else None, 0) + 1
    print(name, used)
