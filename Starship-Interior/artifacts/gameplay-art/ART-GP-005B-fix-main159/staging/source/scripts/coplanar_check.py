# MAIN-159 P1 re-check (Claude): positive-area coplanar overlap test on exported FBX, after Codex's method in
# AgricultureLoop-20261025/arrow-coplanar-review.json: import each FBX, take the horizontal triangles, group by height, clip every
# candidate pair in 2D (Sutherland-Hodgman, both convex) and report pairs whose overlap area is > 1 mm^2. Pairs that only share an
# edge or a vertex give zero area and drop out. Checks within each mesh and between all meshes of one delivery.
# Usage: blender -b --factory-startup --python coplanar_check.py -- <out json> <label>=<fbx dir or .fbx>[,<more>] ...
import bpy, sys, os, json, glob, math
from mathutils import Vector
from collections import defaultdict
A = sys.argv[sys.argv.index("--") + 1:]; OUT, SETS = A[0], A[1:]
MIN_AREA = 1e-6                                                     # m^2 = 1 mm^2
def pivot_of(path):
    """Piece pivot from the delivery's build.json (UE cm) -> offset in the imported FBX frame (x' = UE X, y' = -UE Y, metres)."""
    bj = os.path.join(os.path.dirname(os.path.dirname(path)), "data", "build.json"); name = os.path.splitext(os.path.basename(path))[0]
    if not os.path.exists(bj): return (0.0, 0.0, 0.0)
    for p in json.load(open(bj, encoding="utf-8"))["pieces"]:
        if p["name"] == name: X, Y, Z = p["pivot_ue_cm"]; return (X / 100, -Y / 100, Z / 100)
    return (0.0, 0.0, 0.0)
def tris_of(path):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Y", axis_up="Z"); off = pivot_of(path)   # place each piece at its pivot
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        me = o.data; me.calc_loop_triangles(); M = o.matrix_world
        for t in me.loop_triangles:
            P = [M @ me.vertices[i].co + Vector(off) for i in t.vertices]
            n = (P[1] - P[0]).cross(P[2] - P[0])
            if n.length < 1e-12 or abs(n.normalized().z) < .999: continue
            out.append(([(p.x, p.y) for p in P], sum(p.z for p in P) / 3, t.index, 1 if n.z > 0 else -1))
    return out
def area(poly): return .5 * abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))))
def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
def clip(subject, clipper):
    out = subject
    for i in range(3):
        a, b = clipper[i], clipper[(i + 1) % 3]; inp, out = out, []
        if not inp: break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sq >= 0:
                if sp < 0: t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                out.append(q)
            elif sp >= 0: t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
report = {"method": "FBX import (Blender, axis -Y / Z as exported), horizontal triangles grouped by height (0.1 mm), 2D convex clipping, overlap > 1 mm^2; "
                    "within each mesh and between meshes of one delivery. Shared edges / vertices give zero area.", "minArea_mm2": 1.0, "sets": {}}
for s in SETS:
    label, items = s.split("=", 1)                                  # items: fbx dirs and / or single .fbx files, comma separated
    files = sorted(f for d in items.split(",") for f in ([d] if d.lower().endswith(".fbx") else glob.glob(os.path.join(d, "*.fbx"))))
    T = []                                                          # (mesh, local tri index, 2D ccw tri, z, facing +1 up / -1 down)
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        for pts, z, idx, up in tris_of(f): T.append((name, idx, ccw(pts), z, up))
    grid = defaultdict(list); C = 1.0
    for k, (_, _, t, z, _u) in enumerate(T):
        xs, ys = [p[0] for p in t], [p[1] for p in t]
        for gx in range(math.floor(min(xs) / C), math.floor(max(xs) / C) + 1):
            for gy in range(math.floor(min(ys) / C), math.floor(max(ys) / C) + 1): grid[(round(z * 1e4), gx, gy)].append(k)
    seen, pairs = set(), []
    for cell in grid.values():
        for a_ in range(len(cell)):
            for b_ in range(a_ + 1, len(cell)):
                i, j = cell[a_], cell[b_]
                if (i, j) in seen: continue
                seen.add((i, j)); ti, tj = T[i][2], T[j][2]
                if max(p[0] for p in ti) <= min(p[0] for p in tj) or max(p[0] for p in tj) <= min(p[0] for p in ti): continue
                if max(p[1] for p in ti) <= min(p[1] for p in tj) or max(p[1] for p in tj) <= min(p[1] for p in ti): continue
                poly = clip(ti, tj)
                if len(poly) >= 3:
                    ar = area(poly)
                    if ar > MIN_AREA:
                        cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
                        pairs.append({"meshA": T[i][0], "triA": T[i][1], "meshB": T[j][0], "triB": T[j][1], "area_cm2": round(ar * 1e4, 3), "sameFacing": T[i][4] == T[j][4], "facing": T[i][4] if T[i][4] == T[j][4] else 0,
                                      "centroid_ue_cm": [round(cy * 100, 1), round(cx * 100, 1), round(T[i][3] * 100, 2)]})
    per, same = defaultdict(int), defaultdict(int)
    for p in pairs:
        k = p["meshA"] if p["meshA"] == p["meshB"] else "%s x %s" % tuple(sorted((p["meshA"], p["meshB"])))
        per[k] += 1; same[k] += p["sameFacing"]
    report["sets"][label] = {"files": [os.path.basename(f) for f in files], "horizontalTriangles": len(T), "candidatePairsClipped": len(seen),
                             "positiveAreaPairs": len(pairs), "byMesh": dict(per), "sameFacingByMesh": {k: v for k, v in same.items() if v},
                             "sameFacingPairs": [p for p in pairs if p["sameFacing"]][:400], "pairsSample": pairs[:100]}
    print("COPLANAR", label, len(T), "tris,", len(pairs), "pairs; same-facing", {k: v for k, v in same.items() if v})
json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
