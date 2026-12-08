"""Check the actual evaluated cable/brace surfaces and the two-ended sill support."""
import json
from pathlib import Path
import sys
import bpy
from mathutils.bvhtree import BVHTree

graph=bpy.context.evaluated_depsgraph_get()
parts=bpy.data.collections["K01 | instrument and pressure-shell junctions"].objects
results={}
for label in ("port","starboard"):
    prefix="Instrument joint | "+label+" "
    def get(name):
        return parts[prefix+name]
    def bvh(ob):
        ev=ob.evaluated_get(graph)
        mesh=ev.to_mesh()
        try:
            vertices=[ev.matrix_world @ v.co for v in mesh.vertices]
            return BVHTree.FromPolygons(vertices,[list(f.vertices) for f in mesh.polygons])
        finally:
            ev.to_mesh_clear()
    bracket=bvh(get("drawn outrigger with pierced return"))
    tray=bvh(get("formed wiring tray"))
    support=bvh(get("splayed demister support"))
    cleat=bvh(get("turned pickup for demister lip"))
    plug=bvh(get("removable connector land"))
    intersections={}
    for ob in parts:
        if ob.name.startswith((prefix+"curved instrument service lead",prefix+"shielded data service loop")):
            intersections[ob.name]=len(bvh(ob).overlap(bracket))
    results[label]={"cableVsLoadBearingWeb":intersections,"sillSupportToBackingTray":len(support.overlap(tray)),
                    "sillSupportToPickup":len(support.overlap(cleat)),"connectorLandAgainstBackpan":len(plug.overlap(tray))}
out=Path(sys.argv[sys.argv.index("--")+1])
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(results,indent=2),encoding="utf8")
print(results,flush=True)
for side, fit in results.items():
    if any(fit["cableVsLoadBearingWeb"].values()):
        raise ValueError(side+" instrument cable intersects the pierced support")
    if not all(fit[key] for key in ("connectorLandAgainstBackpan","sillSupportToPickup","sillSupportToBackingTray")):
        raise ValueError(side+" has a floating end in the upper instrument mounting")
