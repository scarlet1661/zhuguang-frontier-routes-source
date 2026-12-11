"""Lists every mesh that carries one of the three finishes: triangles, UV box, texel scale and the ship direction of U and V.

blender <baseline .blend> --python finish_survey.py -- <out json>          (read only)
"""
import json
import sys
import bpy
import numpy as np

KEYS = ("Coat1035", "Basin1032", "Glaze1035")
out = {k: [] for k in KEYS}
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    me = ob.data
    slots = [m.name if m else "" for m in me.materials]
    hit = [k for k in KEYS if any(s == k or s.startswith(k + ".") for s in slots)]
    if not hit:
        continue
    me.calc_loop_triangles()
    co = np.array([tuple(ob.matrix_world @ v.co) for v in me.vertices]) * [1, -1, 1]
    for k in hit:
        idx = [i for i, s in enumerate(slots) if s == k or s.startswith(k + ".")]
        for layer in me.uv_layers:
            uv = np.array([tuple(d.uv) for d in layer.data])
            tris = [t for t in me.loop_triangles if t.material_index in idx]
            if not tris:
                continue
            P = np.array([[co[v] for v in t.vertices] for t in tris])
            T = np.array([[uv[l] for l in t.loops] for t in tris])
            e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
            d1, d2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
            det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
            ok = np.abs(det) > 1e-12
            dPdu = (e1[ok] * d2[ok, 1:2] - e2[ok] * d1[ok, 1:2]) / det[ok, None]
            dPdv = (e2[ok] * d1[ok, 0:1] - e1[ok] * d2[ok, 0:1]) / det[ok, None]
            area = 0.5 * np.linalg.norm(np.cross(e1, e2), axis=1)
            uarea = 0.5 * np.abs(det)
            w = area[ok]
            lu, lv = np.linalg.norm(dPdu, axis=1), np.linalg.norm(dPdv, axis=1)
            def wq(a, q):
                o = np.argsort(a); c = np.cumsum(w[o]); return float(a[o][np.searchsorted(c, q * c[-1])])
            udir = (np.abs(dPdu) / np.maximum(lu[:, None], 1e-9) * w[:, None]).sum(0) / w.sum()
            vdir = (np.abs(dPdv) / np.maximum(lv[:, None], 1e-9) * w[:, None]).sum(0) / w.sum()
            out[k].append(dict(object=ob.name, uvLayer=layer.name, active=layer.active_render, triangles=len(tris), areaCm2=round(float(area.sum()), 1), uvArea=round(float(uarea.sum()), 5),
                               uvMin=np.round(T.reshape(-1, 2).min(0), 4).tolist(), uvMax=np.round(T.reshape(-1, 2).max(0), 4).tolist(),
                               boundsMin=np.round(P.reshape(-1, 3).min(0), 1).tolist(), boundsMax=np.round(P.reshape(-1, 3).max(0), 1).tolist(),
                               cmPerU=[round(wq(lu, q), 1) for q in (.1, .5, .9)], cmPerV=[round(wq(lv, q), 1) for q in (.1, .5, .9)],
                               uAlongXYZ=np.round(udir, 2).tolist(), vAlongXYZ=np.round(vdir, 2).tolist(), mirrored=round(float((det[ok] < 0).mean()), 2)))
path = sys.argv[sys.argv.index("--") + 1]
open(path, "w", encoding="utf8").write(json.dumps(out, ensure_ascii=False, indent=1))
for k in KEYS:
    print("==", k, len(out[k]), "rows", sum(r["triangles"] for r in out[k]), "tris")
    for r in out[k]:
        print(" ", r["object"][:58].ljust(58), r["uvLayer"][:10], r["triangles"], "uv", r["uvMin"], r["uvMax"], "cm/U", r["cmPerU"], "cm/V", r["cmPerV"], "U~", r["uAlongXYZ"], "V~", r["vAlongXYZ"], "mir", r["mirrored"])
print("SURVEY DONE")
