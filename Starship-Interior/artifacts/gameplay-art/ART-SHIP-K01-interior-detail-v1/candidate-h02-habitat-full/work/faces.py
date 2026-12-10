"""Ray maps of the hull faces seen from inside the habitat: which base object is hit where and how deep."""
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()


def cast(o, d):
    hit, p, _, _, obj, _ = scene.ray_cast(graph, Vector((o[0], -o[1], o[2])), Vector((d[0], -d[1], d[2])), distance=900)
    return ((p.x, -p.y, p.z), obj) if hit else (None, None)


def face(title, origin_of, direction, us, vs, depth_axis, labels):
    print("==", title)
    seen = {}
    for u in us:
        for v in vs:
            p, obj = cast(origin_of(u, v), direction)
            if p is None:
                continue
            key = (obj.name[:44], round(p[depth_axis], 1), obj.get("ship_client_state", "")[:8])
            s = seen.setdefault(key, [u, u, v, v, 0])
            s[0], s[1], s[2], s[3], s[4] = min(s[0], u), max(s[1], u), min(s[2], v), max(s[3], v), s[4] + 1
    for key, s in sorted(seen.items(), key=lambda kv: -kv[1][4]):
        if s[4] >= 2:
            print(f"  {key[0]:44} depth {key[1]:7.1f} {labels[0]} {s[0]:6.0f}..{s[1]:6.0f} {labels[1]} {s[2]:6.0f}..{s[3]:6.0f} n {s[4]:4d} {key[2]}")


ys, zs = np.arange(-325, 326, 6), np.arange(4, 292, 6)
face("aft bulkhead seen from x=-140 (vestibule) looking aft", lambda y, z: (-140, y, z), (-1, 0, 0), ys, zs, 0, "y z")
face("soffit step seen from x=-60 looking aft, z 240..300", lambda y, z: (-60, y, z), (-1, 0, 0), ys, np.arange(238, 300, 3), 0, "y z")
face("forward bulkhead seen from x=380 looking forward", lambda y, z: (380, y, z), (1, 0, 0), ys, np.arange(4, 256, 6), 0, "y z")
xs = np.arange(-188, 406, 6)
face("port wall seen from y=-150, z 200..256", lambda x, z: (x, -150, z), (0, -1, 0), xs, np.arange(200, 256, 3), 1, "x z")
face("port wall seen from y=-150, z 4..200", lambda x, z: (x, -150, z), (0, -1, 0), xs, np.arange(4, 200, 6), 1, "x z")
face("starboard wall seen from y=150, z 4..256", lambda x, z: (x, 150, z), (0, 1, 0), xs, np.arange(4, 256, 6), 1, "x z")
face("ceiling seen from z=225", lambda x, y: (x, y, 225), (0, 0, 1), xs, ys, 2, "x y")
face("deck seen from z=60", lambda x, y: (x, y, 60), (0, 0, -1), np.arange(-240, 452, 6), ys, 2, "x y")
face("flight door reveal from (430,0) looking port/stbd", lambda x, z: (x, 0, z), (0, 1, 0), np.arange(398, 456, 2), np.arange(4, 256, 12), 1, "x z")
face("aft door reveal from y=0 looking starboard", lambda x, z: (x, 0, z), (0, 1, 0), np.arange(-222, -180, 2), np.arange(4, 256, 12), 1, "x z")
face("aft door head from z=200 looking up", lambda x, y: (x, y, 200), (0, 0, 1), np.arange(-222, -140, 2), np.arange(-100, 101, 10), 2, "x y")
face("flight door head from z=200 looking up", lambda x, y: (x, y, 200), (0, 0, 1), np.arange(398, 456, 2), np.arange(-100, 101, 10), 2, "x y")
face("alcove from y=200 looking starboard", lambda x, z: (x, 200, z), (0, 1, 0), np.arange(-140, 141, 4), np.arange(236, 282, 2), 1, "x z")
face("alcove ceiling from z=230 at y 236..326", lambda x, y: (x, y, 230), (0, 0, 1), np.arange(-140, 141, 6), np.arange(236, 327, 3), 2, "x y")
print("FACES DONE")
