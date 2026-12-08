"""Check the revised head-end return against the installed bunk deck and mattress."""
import json
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

study=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy"
out=study/"berth-reading-zone-b/left/r2"
bpy.ops.wm.open_mainfile(filepath=str(out/"K01-Berth-B-Reading-Column.blend"))
assembly=bpy.data.objects["part_00156"]

def surface(obj):
    verts=[v.co.copy() for v in obj.data.vertices]
    return BVHTree.FromPolygons(verts,[p.vertices[:] for p in obj.data.polygons])

foot=surface(assembly)
ends=[v.co.copy() for v in assembly.data.vertices if v.co.z<83.]
report={}
for name,folder in (("part_00146","underbunk-fronts/sliding-e"),("part_00147","turned-back-b/mattress-and-deck-r1")):
    src,=(study/folder).glob("*.blend")
    with bpy.data.libraries.load(str(src),link=False) as (_,dst):
        dst.objects=[name]
    other=surface(dst.objects[0])
    overlap=foot.overlap(other)
    closest=min(other.find_nearest(p)[3] for p in ends)
    report[name]=dict(intersectingFaces=len(overlap),closestSampleCm=closest)
(out/"foot-fit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("Lower return fit:",report,flush=True)
assert all(v["intersectingFaces"]==0 for v in report.values()),report
