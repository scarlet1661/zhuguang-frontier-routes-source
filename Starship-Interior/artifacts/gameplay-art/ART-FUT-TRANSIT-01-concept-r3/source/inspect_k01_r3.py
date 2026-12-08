# ART-FUT-TRANSIT-01 r3 (Claude): READ-ONLY inspection of the K-01 source .blend for the clearance revision - scene units, axis notes,
# the four landing-gear legs (n02137 / n02148 / n02159 / n02170, the nodes the Unreal LandingPose() drives) with their world transforms,
# animation data / constraints / drivers, their lowest evaluated vertex, and every other object reaching below z = -1.5 m. Never saves.
# Usage: blender -b <KestrelExterior.blend> --python inspect_k01_r3.py -- <out json>
import bpy, sys, json, math
import numpy as np
OUT = sys.argv[sys.argv.index("--") + 1]; sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); us = sc.unit_settings
def low(o):
    e = o.evaluated_get(dg)
    if o.type != "MESH": return None
    m = e.to_mesh(); n = len(m.vertices)
    if n == 0: e.to_mesh_clear(); return None
    V = np.empty(n * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); W = (np.c_[V, np.ones(n)] @ np.array(o.matrix_world).T)[:, :3]; e.to_mesh_clear()
    return W.min(0).round(4).tolist(), W.max(0).round(4).tolist()
legs = {}                                                                                         # (first run looked for leg objects - the hierarchy is
for node in ("2137", "2148", "2159", "2170"):                                                    #  flattened into names, so group the meshes by node path)
    objs = [o for o in bpy.data.objects if "LandingMechanisms/Node_%s/" % node in o.name]; lows = [l for l in (low(o) for o in objs) if l]
    legs["Node_" + node] = {"unrealNode": "n0" + node, "meshes": len(objs), "lowestZ": min(l[0][2] for l in lows), "boundsMin": [min(l[0][i] for l in lows) for i in range(3)], "boundsMax": [max(l[1][i] for l in lows) for i in range(3)],
                            "animationData": any(bool(o.animation_data and (o.animation_data.action or o.animation_data.drivers or o.animation_data.nla_tracks)) for o in objs),
                            "constraints": sorted({c.type for o in objs for c in o.constraints}), "parents": sorted({o.parent.name for o in objs if o.parent}), "collections": sorted({c.name for o in objs for c in o.users_collection})}
below = sorted([(o.name, low(o)[0][2], [c.name for c in o.users_collection][0]) for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and low(o) and low(o)[0][2] < -1.5], key=lambda t: t[1])
acts = [a.name for a in bpy.data.actions]
json.dump({"file": bpy.data.filepath, "blenderVersionSavedWith": list(bpy.data.version), "units": {"system": us.system, "scaleLength": us.scale_length, "lengthUnit": us.length_unit},
           "axes": "Blender Z up; K-01 nose towards +Y (export bounds y -12.43 .. +10.68); starboard sign per the export, the hull is mirror-symmetric in x",
           "legs": legs, "actions": acts, "objectsBelowMinus1_5m": [{"name": n, "lowestZ": z, "collection": c} for n, z, c in below],
           "collectionsWithProps": {c.name: {k: str(c[k])[:200] for k in c.keys()} for c in bpy.data.collections if len(c.keys())}, "saved": False},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("INSPECT_OK", len(legs), len(below), acts[:5])
