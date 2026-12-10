import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np

regions = {
    "A ceiling z>222 (x -215..455)": lambda lo, hi: hi[2] > 222 and hi[0] > -215 and lo[0] < 455,
    "B aft bulkhead x -260..-140": lambda lo, hi: hi[0] > -260 and lo[0] < -140,
    "C forward bulkhead x 395..460": lambda lo, hi: hi[0] > 395 and lo[0] < 460,
    "D starboard y>236, x -240..130": lambda lo, hi: hi[1] > 236 and lo[0] < 130 and hi[0] > -240,
    "E port y<-285 z>200": lambda lo, hi: lo[1] < -285 and hi[2] > 200,
    "F floor z<8": lambda lo, hi: lo[2] < 8 and hi[2] < 30,
}
rows = []
for o in bpy.data.objects:
    if o.type != "MESH" or o.get("client_keep_out") or "ship_id" not in o:
        continue
    m = np.array(o.matrix_world)
    co = np.empty(len(o.data.vertices) * 3, dtype="f4")
    o.data.vertices.foreach_get("co", co)
    p = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * [1, -1, 1]
    rows.append((o, p.min(0), p.max(0)))
for title, test in regions.items():
    print("==", title)
    hits = [(o, lo, hi) for o, lo, hi in rows if test(lo, hi)]
    hits.sort(key=lambda r: (r[1][0], r[1][1]))
    for o, lo, hi in hits:
        state = o.get("ship_client_state", "")
        mats = ",".join(mt.name.replace("mat_", "") for mt in o.data.materials if mt)[:22]
        print(f"{o['ship_id'][-5:]} {o['ship_name'][:26]:26} x {lo[0]:7.1f} {hi[0]:7.1f} y {lo[1]:7.1f} {hi[1]:7.1f} z {lo[2]:6.1f} {hi[2]:6.1f} {mats:22} {'*' + state[:8] if state else ''}")
print("CENSUS DONE")
