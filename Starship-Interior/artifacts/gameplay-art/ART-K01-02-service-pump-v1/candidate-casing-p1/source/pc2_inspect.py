# inspect the C2 casing LODs: bounds (UE cm), non-manifold edges, shells, z histogram of vertices
import bpy, bmesh, sys, json
import numpy as np
out = {}
for l in range(3):
    o = bpy.data.objects["SM_K0102_PumpCasing_C2_LOD%d" % l]; mw = o.matrix_world
    V = np.array([tuple(mw @ v.co) for v in o.data.vertices]); U = np.c_[V[:, 0] * 100, -V[:, 1] * 100, V[:, 2] * 100]
    bm = bmesh.new(); bm.from_mesh(o.data); nm = [e for e in bm.edges if not e.is_manifold]; bm.verts.ensure_lookup_table()
    # shells
    seen = set(); shells = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); cnt = 0; zs = []
        while st:
            x = st.pop(); cnt += 1; zs.append(U[x.index])
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        zs = np.array(zs); shells.append({"n": cnt, "min": zs.min(0).round(2).tolist(), "max": zs.max(0).round(2).tolist()})
    vol = bm.calc_volume() * 1e6
    out[l] = {"min": U.min(0).round(2).tolist(), "max": U.max(0).round(2).tolist(), "nonManifold": len(nm), "nmSample": [[round(c, 2) for c in (U[e.verts[0].index])] for e in nm[:6]], "shells": shells, "volume_cm3": round(vol, 1)}
    bm.free()
print("PC2_INSPECT", json.dumps(out), flush=True)
