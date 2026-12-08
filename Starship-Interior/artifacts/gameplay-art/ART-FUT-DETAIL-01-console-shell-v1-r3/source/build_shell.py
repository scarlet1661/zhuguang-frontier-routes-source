# ART-FUT-DETAIL-01 console-shell-v1 (Claude): ConsoleBridge (part_00076) shell sample, background Blender, Cycles on CPU only.
#   A  = the original 336-vertex / 112-triangle mesh: positions, vertex order, triangles, flat normals and UV1 "SourceProjection" untouched;
#        only UV0 "UVMap" becomes a new atlas and the material a 2K PBR set (seams / edge rounding exist only in its normal map)
#   B  = welded original + 0.25 cm bevels on convex hard edges outside the protected zones + 9 closed 0.30 x 0.20 cm panel grooves;
#        LOD0 (2-segment bevel), LOD1 (1 segment), LOD2 (original 112 triangles); every change cuts into the original solid
#   high-poly source (Blender only, never exported) = 4-segment bevel + grooves with 0.9 mm rounded rims; bake source for A and B
# Coordinates: Blender metres = the FBX file values of batch_000.fbx; Unreal cm = (100 x, -100 y, 100 z) (coordinate-calibration.json).
# Export settings copied from Starship-Unreal-Lab/Tools/convert_meshes.py (the exporter that wrote batch_000.fbx).
# r1 (MAIN-195, copy of the frozen v1 source; v1 stays untouched):
#   - B LOD0 / LOD1 get a planar clean-up after bevel + grooves: coplanar faces merge and vertices that only sit on a straight edge drop
#     (no vertex moves: shape, envelope, supports, seam positions and the planar UV charts stay), then re-triangulation and edge flips
#     restricted to planar regions; this removes the micro / sliver triangles left by full-plane cut lines
#   - B LOD1 keeps its 1-segment bevels but no groove geometry: the seams come from the unchanged B normal / ORM maps
#   - --reuse-textures <dir>: no bake; the v1 texture set is loaded as is (A, B LOD2 and all textures stay v1 bytes, referenced)
#   - --uv-reference <v1 fbx dir>: bevel faces take the UV chart v1 used at the same place (flat faces follow the unchanged planar charts),
#     so the reused v1 maps land on the same surface points
#   - only B LOD0 / LOD1 are exported
# r2 (MAIN-198, copy of the frozen r1 source; r1 stays untouched): --lod1-grooves <id,...> keeps the named grooves as geometry on LOD1
#   (the candidate keeps centre_trim only: same pocket as LOD0, walls on the v1 groove-wall charts); without the flag the build is r1's
# Usage: blender --background --factory-startup --python build_shell.py -- <batch_000.fbx> <out dir> [--quick] [--reuse-textures <dir>]
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_point_tri, closest_point_on_tri, delaunay_2d_cdt
import bmesh.geometry
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]; FBX, OUT = argv[0], argv[1]; QUICK = "--quick" in argv
REUSE = argv[argv.index("--reuse-textures") + 1] if "--reuse-textures" in argv else None
LOD1_GROOVES = set(argv[argv.index("--lod1-grooves") + 1].split(",")) if "--lod1-grooves" in argv else False    # r2: grooves kept as geometry on LOD1
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
from fbx_raw import model_mesh
RES = 512 if QUICK else 2048; T0 = time.time(); REP = {"quick": QUICK, "textureSize": RES, "steps": []}
def step(msg, **kw): REP["steps"].append(dict(t=round(time.time() - T0, 1), msg=msg, **kw)); print("STEP %.1f %s %s" % (time.time() - T0, msg, kw), flush=True)
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
def UE(b): return [round(b[0] * 100, 4), round(-b[1] * 100, 4), round(b[2] * 100, 4)]
for d in ("blend", "fbx", "textures", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
# ---------------------------------------------------------------- scene (CPU only)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights): [blk.remove(x) for x in list(blk)]
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 1.0
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    return c
def link(o, cname): coll(cname).objects.link(o); return o
# ---------------------------------------------------------------- 1. original part, exactly as stored
src = model_mesh(FBX, "part_00076"); assert len(src["polygons"]) == 112 and len(src["vertices"]) == 336
assert src["global"]["UnitScaleFactor"][0] == 100.0 and [round(r, 4) for r in src["lcl"]["Lcl Rotation"]] == [0, 0, 180]
NRM = src["normals"][""]; SPU = src["uvs"]["SourceProjection"]
meA = bpy.data.meshes.new("SM_ConsoleShell_A"); meA.from_pydata([tuple(v) for v in src["vertices"]], [], [tuple(p) for p in src["polygons"]]); meA.update()
assert len(meA.vertices) == 336 and len(meA.polygons) == 112 and len(meA.loops) == 336
for i, p in enumerate(meA.polygons): assert tuple(p.vertices) == tuple(src["polygons"][i])
k, dots = 0, []
for p in meA.polygons:
    fn = sum((Vector(NRM[k + j]) for j in range(p.loop_total)), Vector()); k += p.loop_total; dots.append(p.normal.dot(fn.normalized()))
assert min(dots) > 0.99999, "stored normals are not the winding face normals"            # so flat shading reproduces them
REP["storedNormalsVsWinding"] = [round(min(dots), 9), round(max(dots), 9)]
# ---------------------------------------------------------------- 2. welded base solid, planes, charts
bm0 = bmesh.new(); bm0.from_mesh(meA); bmesh.ops.remove_doubles(bm0, verts=bm0.verts, dist=1e-6); bm0.normal_update()
assert len(bm0.verts) == 58 and len(bm0.faces) == 112 and all(len(e.link_faces) == 2 for e in bm0.edges), (len(bm0.verts), len(bm0.faces))
ORIG_TRIS = [tuple(v.co.copy() for v in f.verts) for f in bm0.faces]; bm_orig = bm0.copy()           # LOD2 and all solid tests use the unsplit original
groups = []
for f in bm0.faces:
    n = f.normal.normalized(); d = n.dot(f.verts[0].co)
    g = next((g for g in groups if n.dot(g["n"]) > 0.99999 and abs(d - g["d"]) < 1e-5), None)
    if g is None: groups.append({"n": n, "d": d, "faces": [f]})
    else: g["faces"].append(f)
CHARTS = []
for grp in groups:
    left = set(grp["faces"])
    while left:
        seed = left.pop(); comp, stack = [seed], [seed]
        while stack:
            f = stack.pop()
            for e in f.edges:
                for g in e.link_faces:
                    if g in left: left.remove(g); comp.append(g); stack.append(g)
        n, d = grp["n"], grp["d"]
        u = Vector((1, 0, 0)) if abs(n.z) > 0.9 else Vector((0, 0, 1)).cross(n); u = (u - n * n.dot(u)).normalized(); v = n.cross(u)
        pts = [vv.co for f in comp for vv in f.verts]; us = [p.dot(u) for p in pts]; vs = [p.dot(v) for p in pts]
        CHARTS.append({"kind": "plane", "n": n, "d": d, "u": u, "v": v, "bbox": (min(us), min(vs), max(us), max(vs)), "faces": len(comp),
                       "tris": [tuple(vv.co.copy() for vv in f.verts) for f in comp], "scale": 0.35 if n.z < -0.9 else 1.0})
REP["planeCharts"] = len(CHARTS)
# r1: chart order by geometry, not by set iteration (v1's order could change between runs; r1 reads v1's atlas places back anyway)
CHARTS.sort(key=lambda c: (round(c["n"].x, 4), round(c["n"].y, 4), round(c["n"].z, 4), round(c["d"], 5), round(c["bbox"][0], 5), round(c["bbox"][1], 5)))
# protected zones = import-manifest.json bounds (Unreal cm) of parts resting on / embedded in / touching the shell, +0.5 cm
PROT_UE = {"part_00077 ConsoleCenterInsert": ((800.0000357627869, -72.00000286102295, 92.99999848008156), (878.0000329017639, 72.00000286102295, 97.49999865889549)),
           "part_00089 ConsoleInsertLeft": ((763.5000199079514, -172.99999594688416, 102.45000496506691), (846.5000182390213, -86.99999451637268, 106.95000514388084)),
           "part_00100 ConsoleInsertRight": ((763.5000199079514, 86.99999451637268, 102.45000496506691), (846.5000182390213, 172.99999594688416, 106.95000514388084)),
           "part_00079 main screen frame": ((839.4028617575991, -71.49999737739563, 89.93259882533422), (874.5970772072446, 71.49999737739563, 166.06739545261985)),
           "part_00095 ConsoleReturnLeft": ((730.0000190734863, -225.0, 69.9999988079071), (786.9999885559082, -172.00000286102295, 107.50000476837158)),
           "part_00106 ConsoleReturnRight": ((730.0000190734863, 172.00000286102295, 69.9999988079071), (786.9999885559082, 225.0, 107.50000476837158)),
           "n00075 console pedestal body": ((806.5, -73.5, 8.5), (883.5, 73.5, 80)), "n01179 sill": ((887.5, -225, -3), (912.5, 225, 100))}
PROT = {}
for nm, (lo, hi) in PROT_UE.items():
    a, b = B(lo), B(hi); PROT[nm] = (Vector((min(a.x, b.x) - .005, min(a.y, b.y) - .005, min(a.z, b.z) - .005)), Vector((max(a.x, b.x) + .005, max(a.y, b.y) + .005, max(a.z, b.z) + .005)))
def in_prot(p): return [nm for nm, (lo, hi) in PROT.items() if all(lo[i] <= p[i] <= hi[i] for i in range(3))]
def slab(a, b, lo, hi, faces=False):                      # parameter range [t0, t1] of segment a-b inside a box, or None
    t0, t1, f0, f1 = 0.0, 1.0, None, None                 # faces=True also returns the box faces (axis, value) where it enters / leaves
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-12:
            if not lo[i] <= a[i] <= hi[i]: return None
        else:
            (s0, w0), (s1, w1) = sorted((((lo[i] - a[i]) / d, lo[i]), ((hi[i] - a[i]) / d, hi[i])))
            if s0 > t0: t0, f0 = s0, (i, w0)
            if s1 < t1: t1, f1 = s1, (i, w1)
            if t0 > t1: return None
    return (t0, t1, f0, f1) if faces else (t0, t1)
def seg_prot(a, b):                                       # boxes the segment runs into (touching a box face at one point does not count)
    return [nm for nm, (lo, hi) in PROT.items() if (lambda r: r and (r[1] - r[0]) * (b - a).length > 1e-6)(slab(a, b, lo, hi))]
def hard_convex(e): a = e.calc_face_angle(); return a is not None and a >= math.radians(20) and e.is_convex
# a hard convex edge that runs into a protected box (e.g. the wing front edges into the return ends) is cut by that padded box face, as a
# full planar loop through the shell: the part outside may be bevelled and its bevel ends on the loop; the part inside stays sharp
CUTS = set()
for e in [e for e in bm0.edges if hard_convex(e)]:
    a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
    for lo, hi in PROT.values():
        r = slab(a, b, lo, hi, faces=True)
        if r:
            for t, fc in ((r[0], r[2]), (r[1], r[3])):
                if fc and 1e-3 < t < 1 - 1e-3: CUTS.add((fc[0], round(fc[1], 7)))
for ax, val in sorted(CUTS):
    no = Vector([1.0 if i == ax else 0.0 for i in range(3)]); co = Vector([val if i == ax else 0.0 for i in range(3)])
    bmesh.ops.bisect_plane(bm0, geom=bm0.verts[:] + bm0.edges[:] + bm0.faces[:], dist=1e-7, plane_co=co, plane_no=no)
bmesh.ops.triangulate(bm0, faces=[f for f in bm0.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY'); bm0.normal_update()
assert all(f.calc_area() > 1e-8 for f in bm0.faces) and all(len(e.link_faces) == 2 for e in bm0.edges), "box cuts left a bad base"
REP["cutLoopsAtProtectedBoxes"] = [{"axis": "xyz"[ax], "unrealCm": round(val * 100 * (-1 if ax == 1 else 1), 3)} for ax, val in sorted(CUTS)]
BEVEL_KEYS, SKIPPED, CONCAVE = set(), [], 0
def ekey(e): return tuple(sorted(tuple(round(c, 6) for c in v.co) for v in e.verts))
EDGE_CO = {ekey(e): (e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm0.edges}
for e in bm0.edges:
    ang = e.calc_face_angle()
    if ang is None or ang < math.radians(20): continue
    if not e.is_convex: CONCAVE += 1; continue                                          # a bevel on a concave edge would add material
    hit = seg_prot(e.verts[0].co, e.verts[1].co)
    if hit: SKIPPED.append({"ue": [UE(e.verts[0].co), UE(e.verts[1].co)], "zones": hit})
    else: BEVEL_KEYS.add(ekey(e))
REP["bevelCandidateEdges"] = len(BEVEL_KEYS); REP["concaveHardEdgesNotBevelled"] = CONCAVE; REP["protectedEdgesNotBevelled"] = SKIPPED
# grooves: centre line in Unreal cm on a face plane; width 0.30 cm, depth 0.20 cm (inward); ends stay inside the face
GW, GD, KEEP = 0.003, 0.002, 0.004                       # KEEP: groove rectangle + 0.4 cm must lie on the flat face (bevel 0.25 cm + 0.15 cm)
GROOVES = []
for s in (-1, 1):
    side = "L" if s < 0 else "R"
    GROOVES += [{"id": "wing%s_trim" % side, "plane": "front", "a": (759, s * 87, 100.4), "b": (759, s * 171, 100.4)},
                {"id": "wing%s_kick" % side, "plane": "front", "a": (759, s * 87, 88.0), "b": (759, s * 171, 88.0)},
                {"id": "wing%s_split" % side, "plane": "front", "a": (759, s * 129, 88.0), "b": (759, s * 129, 100.4)},
                {"id": "side%s_split" % side, "plane": "side%s" % side, "a": (812, s * 182, 80.5), "b": (812, s * 182, 101.0)}]
GROOVES.append({"id": "centre_trim", "plane": "centre", "a": (799, -73, 91.6), "b": (799, 73, 91.6)})
PLANES = {"front": (B((759, 0, 90)), Vector((-1, 0, 0))), "centre": (B((799, 0, 90)), Vector((-1, 0, 0))),
          "sideL": (B((800, -182, 90)), Vector((0, 1, 0))), "sideR": (B((800, 182, 90)), Vector((0, -1, 0)))}       # point, outward normal (Blender)
def on_region(pt, n, d):                                  # point lies on an original triangle of the plane (n, d)
    for t in ORIG_TRIS:
        fn = (t[1] - t[0]).cross(t[2] - t[0]).normalized()
        if fn.dot(n) > 0.99999 and abs(n.dot(t[0]) - d) < 1e-5 and intersect_point_tri(pt, *t) is not None: return True
    return False
for g in GROOVES:
    A_, B_ = B(g["a"]), B(g["b"]); P0, n = PLANES[g["plane"]]; assert abs((A_ - P0).dot(n)) < 1e-6 and abs((B_ - P0).dot(n)) < 1e-6, g["id"]
    t = (B_ - A_).normalized(); p = n.cross(t).normalized(); g.update(A=A_, Bp=B_, n=n, t=t, p=p, L=(B_ - A_).length, d=n.dot(P0))
    L = g["L"]; steps = max(2, int(L / 0.005))
    for i in range(steps + 1):
        along = L * i / steps + (-KEEP if i == 0 else (KEEP if i == steps else 0.0))
        for q in (-1, 1):
            pt = A_ + t * along + p * q * (GW / 2 + KEEP)
            if not on_region(pt, n, g["d"]): raise RuntimeError("groove %s leaves its face near %s" % (g["id"], UE(pt)))
            if in_prot(pt): raise RuntimeError("groove %s enters a protected zone near %s" % (g["id"], UE(pt)))
REP["grooves"] = [{"id": g["id"], "plane": g["plane"], "fromUE": list(g["a"]), "toUE": list(g["b"]), "widthCm": GW * 100, "depthCm": GD * 100,
                   "minFaceMarginCm": KEEP * 100} for g in GROOVES]
# aux charts = groove walls / ends (unrolled; depth stretched x4 so a 0.2 cm wall gets a few texels)
VS = 4.0
for g in GROOVES:
    for q in (-1, 1):                                     # wall on side q of the centre line faces into the groove (-q p)
        nn = -g["p"] * q
        CHARTS.append({"kind": "wall", "g": g["id"], "n": nn, "d": nn.dot(g["A"] + g["p"] * q * GW / 2), "u": g["t"], "v": g["n"], "vs": VS, "scale": 1.0,
                       "bbox": (g["t"].dot(g["A"]) - GW, g["d"] - GD * 1.5, g["t"].dot(g["A"]) + g["L"] + GW, g["d"] + GD * .5)})
    for q, at in ((1, g["A"]), (-1, g["Bp"])):           # end walls face back along the groove
        nn = g["t"] * q
        CHARTS.append({"kind": "end", "g": g["id"], "n": nn, "d": nn.dot(at), "u": g["p"], "v": g["n"], "vs": VS, "scale": 1.0,
                       "bbox": (g["p"].dot(at) - GW, g["d"] - GD * 1.5, g["p"].dot(at) + GW, g["d"] + GD * .5)})
# texel priority: front faces (toward the seat) and groove walls get more; tops (mostly under the inserts), faces turned away from the
# seat (Unreal +X, toward screen / sill) and the underside get less
for c in CHARTS:
    if c["kind"] != "plane": c["scale"] = 1.4
    elif c["n"].z < -0.9: c["scale"] = 0.35
    elif c["n"].x < -0.5: c["scale"] = 1.4
    elif c["n"].x > 0.5: c["scale"] = 0.5
    elif c["n"].z > 0.9: c["scale"] = 0.6
REP["texelScale"] = "front 1.4, groove walls 1.4 (x4 along depth), sides / slopes 1.0, tops 0.6, rear 0.5, bottom 0.35"
# skyline packing with 90-degree turns (metres), margin 0.6 cm around every chart; smallest square found by bisection
M = 0.006
for c in CHARTS:
    c["iw"] = (c["bbox"][2] - c["bbox"][0]) * c["scale"]; c["ih"] = (c["bbox"][3] - c["bbox"][1]) * c["scale"] * c.get("vs", 1)
    c["w"], c["h"] = c["iw"] + 2 * M, c["ih"] + 2 * M
def skyline(S):
    sky, out = [[0.0, 0.0, S]], {}
    for i, c in sorted(enumerate(CHARTS), key=lambda ic: -max(ic[1]["w"], ic[1]["h"])):
        best = None
        for w, h, rot in ((c["w"], c["h"], False), (c["h"], c["w"], True)):
            for j in range(len(sky)):
                x0 = sky[j][0]
                if x0 + w > S + 1e-9: break
                top, rem, k = 0.0, w, j
                while rem > 1e-9 and k < len(sky): top = max(top, sky[k][1]); rem -= sky[k][2]; k += 1
                if rem > 1e-9 or top + h > S + 1e-9: continue
                if best is None or (top + h, x0) < best[0]: best = ((top + h, x0), x0, top, w, h, rot)
        if best is None: return None
        _, x0, top, w, h, rot = best; out[i] = (x0, top, rot); new = []
        for sx, sy, sw in sky:                                                         # cut [x0, x0 + w) out of the skyline
            if sx + sw <= x0 + 1e-12 or sx >= x0 + w - 1e-12: new.append([sx, sy, sw]); continue
            if sx < x0: new.append([sx, sy, x0 - sx])
            if sx + sw > x0 + w: new.append([x0 + w, sy, sx + sw - x0 - w])
        new.append([x0, top + h, w]); new.sort(key=lambda s: s[0]); sky = []
        for s in new:
            if sky and abs(sky[-1][1] - s[1]) < 1e-12: sky[-1][2] += s[2]
            else: sky.append(s)
    return out
area = sum(c["w"] * c["h"] for c in CHARTS); lo, hi = math.sqrt(area), 2.5 * math.sqrt(area); PLACE = skyline(hi); assert PLACE
for _ in range(40):
    mid = (lo + hi) / 2; r = skyline(mid)
    if r: hi, PLACE = mid, r
    else: lo = mid
SIDE = hi
for i, c in enumerate(CHARTS): c["ox"], c["oy"], c["rot"] = PLACE[i]
REP["atlasMetres"] = round(SIDE, 4); REP["texelCm"] = round(SIDE * 100 / RES, 4); REP["charts"] = len(CHARTS)
REP["atlasFill"] = round(sum(c["iw"] * c["ih"] for c in CHARTS) / SIDE ** 2, 3)
def chart_uv(c, p):
    lu = (p.dot(c["u"]) - c["bbox"][0]) * c["scale"]; lv = (p.dot(c["v"]) - c["bbox"][1]) * c["scale"] * c.get("vs", 1)
    if c["rot"]: lu, lv = c["ih"] - lv, lu                                              # quarter turn, not a mirror
    return ((c["ox"] + M + lu) / SIDE, (c["oy"] + M + lv) / SIDE)
def within(c, p, pad): return c["bbox"][0] - pad <= p.dot(c["u"]) <= c["bbox"][2] + pad and c["bbox"][1] - pad <= p.dot(c["v"]) <= c["bbox"][3] + pad
def region_dist(c, p): return min((p - closest_point_on_tri(p, *t)).length for t in c["tris"])     # distance to the chart's original faces
if "--uv-reference" in argv:
    # r1: v1 found its chart components through set iteration, so equal-size mirror charts could trade atlas places between runs. The
    # delivered v1 FBX are the truth: read every chart's atlas side, offset and quarter turn back from them (plane charts from A, which
    # covers every original plane; groove wall / end charts from v1 B LOD0), then verify every sample reproduces within 1e-5 UV.
    _d = argv[argv.index("--uv-reference") + 1]
    def _tri_uv(n_):
        m = model_mesh(os.path.join(_d, n_ + ".fbx"), n_); P = np.array(m["vertices"]); return P[np.array(m["polygons"])], np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
    _pools = {"plane": _tri_uv("SM_ConsoleShell_A"), "other": _tri_uv("SM_ConsoleShell_B_LOD0")}
    def _samples(c):
        TR, UVs = _pools["plane" if c["kind"] == "plane" else "other"]; out = []
        for t, uv in zip(TR, UVs):
            nn = np.cross(t[1] - t[0], t[2] - t[0]); ln = np.linalg.norm(nn)
            if ln < 1e-12: continue
            nn = Vector(nn / ln); cen = Vector(t.mean(0))
            if nn.dot(c["n"]) < 0.99999 or abs(c["n"].dot(cen) - c["d"]) > 2e-5: continue
            if c["kind"] == "plane" and region_dist(c, cen) > 1e-4: continue
            if c["kind"] != "plane" and not within(c, cen, 2e-5): continue
            out += [(Vector(p), Vector(q)) for p, q in zip(t, uv)]
        return out
    def _local(c, p): return (p.dot(c["u"]) - c["bbox"][0]) * c["scale"], (p.dot(c["v"]) - c["bbox"][1]) * c["scale"] * c.get("vs", 1)
    SAMP = {i: _samples(c) for i, c in enumerate(CHARTS)}
    big = max((i for i in SAMP if CHARTS[i]["kind"] == "plane"), key=lambda i: CHARTS[i]["iw"] * CHARTS[i]["ih"] if len(SAMP[i]) >= 3 else 0)
    def _fit(i, side):                                    # best (rot, ox, oy, worst error in UV) for one chart at a given atlas side
        c, best = CHARTS[i], None
        for rot in (False, True):
            ls = [_local(c, p) for p, _ in SAMP[i]]; ls = [((c["ih"] - lv, lu) if rot else (lu, lv)) for lu, lv in ls]
            ox = sum(q.x * side - M - l[0] for (_, q), l in zip(SAMP[i], ls)) / len(ls); oy = sum(q.y * side - M - l[1] for (_, q), l in zip(SAMP[i], ls)) / len(ls)
            err = max(max(abs((ox + M + l[0]) / side - q.x), abs((oy + M + l[1]) / side - q.y)) for (_, q), l in zip(SAMP[i], ls))
            if best is None or err < best[3]: best = (rot, ox, oy, err)
        return best
    (p0, q0), (p1, q1) = max(((a, b) for a in SAMP[big] for b in SAMP[big]), key=lambda ab: (_local(CHARTS[big], ab[0][0])[0] - _local(CHARTS[big], ab[1][0])[0]) ** 2 + (_local(CHARTS[big], ab[0][0])[1] - _local(CHARTS[big], ab[1][0])[1]) ** 2)
    la, lb = _local(CHARTS[big], p0), _local(CHARTS[big], p1); dl = math.hypot(la[0] - lb[0], la[1] - lb[1]); SIDE = dl / (q0 - q1).length    # local metres per UV unit
    fixed, worst = 0, 0.0
    for i, c in enumerate(CHARTS):
        if len(SAMP[i]) < 3: continue
        rot, ox, oy, err = _fit(i, SIDE)
        if err > 1e-5: raise RuntimeError("chart %d (%s) not reproduced from v1: %.3g UV" % (i, c["kind"], err))
        fixed += (c["ox"], c["oy"], c["rot"]) != (ox, oy, rot); c["ox"], c["oy"], c["rot"] = ox, oy, rot; worst = max(worst, err)
    REP["atlasFromV1"] = {"side": SIDE, "chartsWithSamples": sum(1 for i in SAMP if len(SAMP[i]) >= 3), "of": len(CHARTS), "chartsPlacedDifferentlyThanThisRun": fixed, "worstUvError": worst}
    REP["atlasMetres"] = round(SIDE, 4)
def chart_for(n, cen, verts=()):
    for c in CHARTS:
        if c["kind"] == "plane" and n.dot(c["n"]) > 0.9999 and abs(c["n"].dot(cen) - c["d"]) <= GD + 5e-4 and within(c, cen, 0.003) and region_dist(c, cen) <= GD + 5e-4: return c
        if c["kind"] != "plane" and n.dot(c["n"]) > 0.9999 and abs(c["n"].dot(cen) - c["d"]) < 2e-5 and within(c, cen, 2e-5): return c
    best = None                                   # bevel faces: an original face region that ALL its corners touch (<= 0.4 cm), closest normal
    for c in CHARTS:
        if c["kind"] == "plane" and n.dot(c["n"]) > 0.3 and within(c, cen, 0.004) and all(region_dist(c, p) <= 0.004 for p in (verts or (cen,))):
            if best is None or n.dot(c["n"]) > n.dot(best["n"]): best = c
    if best is None and len(verts) == 3 and (verts[1] - verts[0]).cross(verts[2] - verts[0]).length / 2 < 1e-8:     # < 0.01 mm2 sliver: nearest region
        best = min((c for c in CHARTS if c["kind"] == "plane"), key=lambda c: max(region_dist(c, p) for p in verts))
    return best
def source_projection(p, n):                              # convert_meshes.py rule on Unity axes (-y, z, x), with the face normal
    u = (-p.y, p.z, p.x); a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2)); return (u[pair[0]], u[pair[1]])
UVREF = None                                              # r1: chart choice of the frozen v1 B meshes, so the reused v1 textures stay valid
if "--uv-reference" in argv:
    UVREF = []
    for k in ("LOD0", "LOD1"):
        m = model_mesh(os.path.join(argv[argv.index("--uv-reference") + 1], "SM_ConsoleShell_B_%s.fbx" % k), "SM_ConsoleShell_B_" + k)
        P = np.array(m["vertices"]); TR = P[np.array(m["polygons"])]; UVs = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
        N = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); A2 = np.linalg.norm(N, axis=1); N = N / np.maximum(A2, 1e-30)[:, None]
        ch = []
        for t, uv in zip(TR, UVs):                        # which chart's projection reproduces this v1 triangle's UVs
            ch.append(next((ci for ci, c in enumerate(CHARTS) if max((Vector(chart_uv(c, Vector(p))) - Vector(q)).length for p, q in zip(t, uv)) < 2e-5), -1))
        UVREF.append((TR, N, A2, np.array(ch)))
    REP["uvReference"] = {"dir": argv[argv.index("--uv-reference") + 1], "v1TrianglesWithKnownChart": [int((r[3] >= 0).sum()) for r in UVREF], "of": [len(r[3]) for r in UVREF]}
def ref_chart(n, cen, lod):                               # chart v1 used, on the same LOD, for a parallel triangle holding this point
    c = np.array(cen); nn = np.array(n)
    for TR, N, A2, ch in UVREF[lod:lod + 1]:
        cand = np.where(((N @ nn) > 0.998) &(np.abs(((c - TR[:, 0]) * N).sum(1)) <= 1e-4) & (A2 > 1e-14) & (ch >= 0))[0]
        best = None
        for j in cand:                                    # the most-inside, best-aligned candidate (not the first one)
            A, Bv, C = TR[j]; v0, v1, v2 = Bv - A, C - A, c - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
            if abs(den) < 1e-30: continue
            w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; inside = min(1 - w1 - w2, w1, w2)
            if inside >= -1e-2:
                key = (min(inside, 0.0), float(N[j] @ nn))
                if best is None or key > best[0]: best = (key, j)
        if best: return CHARTS[ch[best[1]]]
    return None
def set_uvs_bm(bm, name, use_ref=None):
    uvl = bm.loops.layers.uv.new("UVMap"); spl = bm.loops.layers.uv.new("SourceProjection"); bad = []; refd = 0
    for f in bm.faces:
        n = f.normal.normalized(); c = chart_for(n, f.calc_center_median(), [v.co for v in f.verts])
        if use_ref is not None and UVREF and c is not None:  # any face with a v1 counterpart takes v1's chart there (bevels, and flat faces
            rc = ref_chart(n, f.calc_center_median(), use_ref)  # on the border of two charts of one plane, where v1's pick followed its set order)
            if rc is not None: refd += (rc is not c); c = rc
        if c is None: bad.append((UE(f.calc_center_median()), [round(x, 3) for x in (n.x, -n.y, n.z)], round(f.calc_area() * 1e6, 3))); continue
        for l in f.loops: l[uvl].uv = chart_uv(c, l.vert.co); l[spl].uv = source_projection(l.vert.co, n)
    if bad: raise RuntimeError("%s: %d faces without a UV chart (UE centre, UE normal, mm2): %s" % (name, len(bad), bad[:12]))
    return refd
# ---------------------------------------------------------------- 3. B geometry
def on_plane(f, n, d): return f.normal.dot(n) > 0.99999 and abs(n.dot(f.calc_center_median()) - d) < 1e-5
def add_grooves(bm, report):
    for pl in sorted({g["plane"] for g in GROOVES}):
        gs = [g for g in GROOVES if g["plane"] == pl]; n, d = gs[0]["n"], gs[0]["d"]
        for g in gs:
            for co, no in ((g["A"] + g["p"] * GW / 2, g["p"]), (g["A"] - g["p"] * GW / 2, g["p"]), (g["A"], g["t"]), (g["Bp"], g["t"])):
                fs = [f for f in bm.faces if on_plane(f, n, d)]
                geom = fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=co, plane_no=no)
        def inside(c): return any(-1e-6 <= (c - g["A"]).dot(g["t"]) <= g["L"] + 1e-6 and abs((c - g["A"]).dot(g["p"])) <= GW / 2 + 1e-6 for g in gs)
        strip = [f for f in bm.faces if on_plane(f, n, d) and inside(f.calc_center_median())]
        if not strip: raise RuntimeError("groove strip empty on " + pl)
        sa = sum(f.calc_area() for f in strip)
        ret = bmesh.ops.extrude_face_region(bm, geom=strip); nv = [x for x in ret["geom"] if isinstance(x, bmesh.types.BMVert)]
        kept = [f for f in strip if f.is_valid]                                         # the op leaves the source faces in place: remove them
        if kept: bmesh.ops.delete(bm, geom=kept, context='FACES')
        bmesh.ops.translate(bm, vec=-n * GD, verts=nv); report.append({"plane": pl, "stripFaces": len(strip), "stripAreaMm2": round(sa * 1e6, 3), "movedVerts": len(nv),
                                                                         "sourceFacesRemoved": len(kept)})
    bm.normal_update()
def retri_planes(bm, with_grooves, report):
    # r1: every original plane region is rebuilt by a constrained Delaunay triangulation of its own boundary (plus the groove rectangles on it).
    # No cut line is carried across a face any more, so no vertex lands on a region boundary (the T-vertices that left 3 mm caps in the bevel
    # strips), and lines of the protection cut loops that only crossed a flat interior disappear. Every vertex stays on its plane.
    sel = [g for g in GROOVES if with_grooves is True or (with_grooves and g["id"] in with_grooves)]     # r2: True = all, or a set of groove ids
    rects = [(g, [g["A"] + g["p"] * GW / 2, g["Bp"] + g["p"] * GW / 2, g["Bp"] - g["p"] * GW / 2, g["A"] - g["p"] * GW / 2]) for g in sel]
    st = {"regions": 0, "skipped": [], "facesBefore": 0, "trianglesAfter": 0, "newVerts": 0}; strips = {}
    for c in [c for c in CHARTS if c["kind"] == "plane"]:
        n, d, U, W = c["n"], c["d"], c["u"], c["v"]
        faces = [f for f in bm.faces if f.normal.dot(n) > 0.99999 and abs(n.dot(f.calc_center_median()) - d) < 1e-5 and region_dist(c, f.calc_center_median()) <= 0.003]
        left, comps = set(faces), []
        while left:
            s = left.pop(); comp, stack = [s], [s]
            while stack:
                f = stack.pop()
                for e in f.edges:
                    for g in e.link_faces:
                        if g in left: left.remove(g); comp.append(g); stack.append(g)
            comps.append(comp)
        for comp in comps:
            cs = set(comp); bedges = {e for f in comp for e in f.edges if sum(1 for g in e.link_faces if g in cs) == 1}
            adj = {}
            for e in bedges:
                for v in e.verts: adj.setdefault(v, []).append(e)
            if any(len(x) != 2 for x in adj.values()): st["skipped"].append({"chart": c["faces"], "why": "pinched boundary"}); continue
            loops, todo = [], set(bedges)
            while todo:
                e0 = todo.pop(); loop = [e0.verts[0]]; v, e = e0.verts[1], e0
                while v is not loop[0]:
                    loop.append(v); e = [x for x in adj[v] if x is not e][0]; todo.discard(e); v = e.other_vert(v)
                loops.append(loop)
            if len(loops) != 1: st["skipped"].append({"centreUE": UE(comp[0].calc_center_median()), "why": "%d boundary loops" % len(loops)}); continue
            loop = loops[0]; mine = [(g, r) for g, r in rects if g["n"].dot(n) > 0.99999 and abs(g["d"] - d) < 1e-5 and any(bmesh.geometry.intersect_face_point(f, (g["A"] + g["Bp"]) / 2) for f in comp)]
            pts = [Vector((v.co.dot(U), v.co.dot(W))) for v in loop] + [Vector((p.dot(U), p.dot(W))) for _, r in mine for p in r]
            nl = len(loop); edges_in = [(nl + 4 * k + i, nl + 4 * k + (i + 1) % 4) for k in range(len(mine)) for i in range(4)]
            vo, eo, fo, ov, oe, of = delaunay_2d_cdt(pts, edges_in, [list(range(nl))], 1, 1e-9, True)
            mapv, lost = {}, set(range(nl))
            for i, origs in enumerate(ov):
                o = [k for k in origs if k < nl]
                if o: mapv[i] = loop[o[0]]; lost -= set(o)
            if lost: st["skipped"].append({"centreUE": UE(comp[0].calc_center_median()), "why": "CDT dropped %d boundary vertices" % len(lost)}); continue
            st["facesBefore"] += len(comp)
            inner_e = {e for f in comp for e in f.edges} - bedges; inner_v = {v for f in comp for v in f.verts} - set(loop)
            bmesh.ops.delete(bm, geom=comp, context='FACES_ONLY')
            bmesh.ops.delete(bm, geom=[e for e in inner_e if e.is_valid and not e.link_faces], context='EDGES')
            bmesh.ops.delete(bm, geom=[v for v in inner_v if v.is_valid and not v.link_edges], context='VERTS')
            for i, p in enumerate(vo):
                if i not in mapv: mapv[i] = bm.verts.new(U * p[0] + W * p[1] + n * d); st["newVerts"] += 1
            for tri in fo:
                vs = [mapv[i] for i in tri]
                if len(set(vs)) < 3: continue
                if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).dot(n) < 0: vs = vs[::-1]
                f = bm.faces.new(vs); st["trianglesAfter"] += 1; cen = f.calc_center_median()
                for g, _ in mine:
                    if -1e-7 <= (cen - g["A"]).dot(g["t"]) <= g["L"] + 1e-7 and abs((cen - g["A"]).dot(g["p"])) <= GW / 2 + 1e-7: strips.setdefault(g["plane"], []).append(f); break
            st["regions"] += 1
    bm.normal_update()
    for pl, strip in sorted(strips.items()):                 # sink the groove rectangles 0.2 cm (closed pockets, as in v1)
        n = PLANES[pl][1]; sa = sum(f.calc_area() for f in strip)
        ret = bmesh.ops.extrude_face_region(bm, geom=strip); nv = [x for x in ret["geom"] if isinstance(x, bmesh.types.BMVert)]
        kept = [f for f in strip if f.is_valid]
        if kept: bmesh.ops.delete(bm, geom=kept, context='FACES')
        bmesh.ops.translate(bm, vec=-n * GD, verts=nv); report.append({"plane": pl, "stripFaces": len(strip), "stripAreaMm2": round(sa * 1e6, 3), "movedVerts": len(nv)})
    if sorted(strips) != sorted({g["plane"] for g in sel}): raise RuntimeError("groove strips missing: %s" % sorted(strips))
    bm.normal_update(); return st
def round_lips(bm, BEV, width):
    # high-poly only: round the groove rims so the bake (rays along the face normal) records the seam in the normal map, also for A
    rim = []
    for e in bm.edges:
        if len(e.link_faces) != 2: continue
        for n, d in {(tuple(g["n"]), round(g["d"], 7)): (g["n"], g["d"]) for g in GROOVES}.values():
            if not all(abs(n.dot(v.co) - d) < 1e-5 for v in e.verts): continue
            fs = e.link_faces
            if any(on_plane(f, n, d) for f in fs) and any(abs(f.normal.dot(n)) < 1e-3 for f in fs): rim.append(e); break
    out = bmesh.ops.bevel(bm, geom=rim, offset=width, offset_type='OFFSET', profile_type='SUPERELLIPSE', segments=3, profile=0.5, affect='EDGES',
                          clamp_overlap=True, loop_slide=True, mark_seam=False, mark_sharp=False, harden_normals=False, miter_outer='SHARP', miter_inner='SHARP')
    for f in out["faces"]: f[BEV] = 1
    bm.normal_update(); return len(rim)
def do_bevel(bm, segments):
    edges = [e for e in bm.edges if ekey(e) in BEVEL_KEYS]; assert len(edges) == len(BEVEL_KEYS)
    return bmesh.ops.bevel(bm, geom=edges, offset=0.0025, offset_type='OFFSET', profile_type='SUPERELLIPSE', segments=segments, profile=0.5, affect='EDGES',
                           clamp_overlap=True, loop_slide=True, mark_seam=False, mark_sharp=False, harden_normals=False, miter_outer='SHARP', miter_inner='SHARP')
# a convex bevel that ends at a vertex shared with a concave crease can push its corner patch outside the original solid: bevel with 4, 2
# and 1 segments, test every vertex / face centre / edge midpoint (BVH distance + generalized winding number) and every face normal, and
# give back the edges next to any point more than 0.005 cm outside or any folded face, until all three are clean (one shared edge set
# keeps the bake source and the LODs consistent)
BVH0 = BVHTree.FromBMesh(bm_orig); OTRIS = ORIG_TRIS
def wind(p):
    s = 0.0
    for a0, b0, c0 in OTRIS:
        a, b, c = a0 - p, b0 - p, c0 - p; la, lb, lc = a.length, b.length, c.length
        s += 2 * math.atan2(a.dot(b.cross(c)), la * lb * lc + a.dot(b) * lc + b.dot(c) * la + c.dot(a) * lb)
    return s / (4 * math.pi)
WSIGN = 1.0 if wind(B((830, -130, 90))) > 0 else -1.0; assert abs(abs(wind(B((830, -130, 90)))) - 1) < 1e-4
def outside_pts(bm, tol=5e-5):                            # 0.005 cm: the contract's 0.05 cm is for export rounding, not for real bulges
    # points more than tol outside the original solid, plus centres of folded faces (normal against the nearest original face)
    pts = [v.co.copy() for v in bm.verts] + [f.calc_center_median() for f in bm.faces] + [(e.verts[0].co + e.verts[1].co) / 2 for e in bm.edges]
    bad = [(p, BVH0.find_nearest(p)[3]) for p in pts if BVH0.find_nearest(p)[3] > tol and WSIGN * wind(p) < 0.5]
    bm.normal_update()
    return bad + [(f.calc_center_median(), -1.0) for f in bm.faces if f.calc_area() > 1e-12 and f.normal.dot(BVH0.find_nearest(f.calc_center_median())[1]) < 0.0]
def seg_dist(p, a, b): ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (a + ab * t - p).length
def is_mirror(k1, k2):                                    # same edge reflected across the centre plane (Unreal y = 0), float noise allowed
    m = lambda v: Vector((v.x, -v.y, v.z)); (a1, b1), (a2, b2) = EDGE_CO[k1], EDGE_CO[k2]
    return ((m(a1) - a2).length < 1e-5 and (m(b1) - b2).length < 1e-5) or ((m(a1) - b2).length < 1e-5 and (m(b1) - a2).length < 1e-5)
base_bad = outside_pts(bm0.copy())
if base_bad: raise RuntimeError("cut base already outside / folded at %s" % [(UE(p), round(d * 100, 5)) for p, d in base_bad[:5]])
GIVEN_BACK = []
for it in range(60):
    worst = []
    for segs in (4, 2, 1):
        bm = bm0.copy(); do_bevel(bm, segs); worst += outside_pts(bm); bm.free()
    if not worst: break
    drop = {k for k in BEVEL_KEYS if any(seg_dist(p, *EDGE_CO[k]) < 0.006 for p, _ in worst)}
    if not drop:                                          # nothing within 6 mm: give back the nearest bevel edge
        if not BEVEL_KEYS: raise RuntimeError("outside / folded points with no bevel left: %s" % [UE(p) for p, _ in worst[:5]])
        drop = {min(BEVEL_KEYS, key=lambda k: min(seg_dist(p, *EDGE_CO[k]) for p, _ in worst))}
    drop |= {k for k in BEVEL_KEYS if any(is_mirror(k, d) for d in drop)}            # keep the two wings symmetric
    BEVEL_KEYS -= drop
    GIVEN_BACK += [{"round": it, "ue": [UE(a) for a in EDGE_CO[k]], "worstOutsideCm": round(max(d for _, d in worst) * 100, 4),
                    "foldedFaces": sum(1 for _, d in worst if d < 0)} for k in sorted(drop)]
else: raise RuntimeError("bevel validation did not converge")
REP["bevelEdges"] = len(BEVEL_KEYS); REP["bevelEdgesGivenBackOutside"] = GIVEN_BACK
REP["bevelEdgesKeptUE"] = sorted([UE(a), UE(b)] for a, b in (EDGE_CO[k] for k in BEVEL_KEYS))
# r1 sliver clean-up with the MAIN-195 formulas (micro: area < 0.01 mm^2; sliver: longest^2 / (2 area) > 1000). Only shape-preserving moves:
#   - collapse a short edge v -> u (link condition kept) when every well-shaped face around v keeps its exact plane (u on it, <= 0.005 mm,
#     so planar faces and their UV charts do not move) and, for the flagged faces, v lies within 0.1 mm of the plane of the new face (u, a,
#     b) (0.005 mm inside protected boxes): the old fan lies on the new faces; new faces must not flip, must not be micro, the
#     fan must end with fewer flagged faces (or as many, with a better worst one) and nothing may reach 0.005 cm outside the original solid
#   - otherwise flip the longest edge when the two faces are coplanar (5e-6 m), keep their orientation and the worse aspect improves
# (sliver normals are not trusted: planes are taken from the new, well-shaped faces). Whatever is left is listed with its size.
def tri_q(pts):
    a = (pts[1] - pts[0]).cross(pts[2] - pts[0]).length / 2; L = max((pts[i] - pts[i - 1]).length for i in range(3))
    return a, (L * L / (2 * a) if a > 0 else float("inf"))
def bad_q(q): return q[0] < 1e-8 or q[1] > 1000
def fq(f): return tri_q([x.co for x in f.verts])
def tri_n(pts): c = (pts[1] - pts[0]).cross(pts[2] - pts[0]); return c.normalized() if c.length > 0 else Vector()
PLANE_TOL = float(argv[argv.index("--plane-tol") + 1]) if "--plane-tol" in argv else 5e-6     # how far u may sit off a well-shaped face's plane (m)
def clean_slivers(bm):
    rep = {"collapsed": 0, "flipped": 0}
    def try_collapse(v, u, e):
        opp = {x for f in e.link_faces for x in f.verts} - {v, u}
        if ({x.other_vert(v) for x in v.link_edges} & {x.other_vert(u) for x in u.link_edges}) - opp: return False      # link condition
        fan = [f for f in v.link_faces if u not in f.verts]
        tol = 5e-6 if in_prot(v.co) or in_prot(u.co) else 1e-4      # 0.1 mm surface shift at most for needles at bevel ends; 0.005 mm in protected boxes
        ref = sum((tri_n([x.co for x in f.verts]) * fq(f)[0] for f in v.link_faces), Vector()).normalized()     # area-weighted fan normal
        olds = [fq(f) for f in v.link_faces]; news = [tri_q([u.co if x is v else x.co for x in f.verts]) for f in fan]
        nb_old, nb_new = sum(map(bad_q, olds)), sum(map(bad_q, news))
        if any(q[0] < 1e-8 for q in news): return False                                           # no new micro
        if not (nb_new < nb_old or (nb_new == nb_old and max(q[1] for q in news) < max(q[1] for q in olds))): return False   # fan gets better
        for f in fan:
            npts = [u.co if x is v else x.co for x in f.verts]
            nn = tri_n(npts); old_ok = not bad_q(fq(f))
            if old_ok and abs((u.co - v.co).dot(tri_n([x.co for x in f.verts]))) > PLANE_TOL: return False    # a well-shaped face keeps its plane
            if abs((v.co - npts[0]).dot(nn)) > tol: return False                               # v must lie on the new face's plane
            if nn.dot(tri_n([x.co for x in f.verts]) if old_ok else ref) < (0.99 if old_ok else 0.3): return False
            for p in (sum(npts, Vector()) / 3, (npts[0] + npts[1]) / 2, (npts[1] + npts[2]) / 2, (npts[2] + npts[0]) / 2):
                if BVH0.find_nearest(p)[3] > 5e-5 and WSIGN * wind(p) < 0.5: return False     # never outside the original solid
        return True
    for it in range(60):
        changed = False
        for f in sorted((f for f in bm.faces if bad_q(fq(f))), key=lambda f: (-fq(f)[1], tuple(round(c, 6) for c in f.calc_center_median()))):
            if not f.is_valid or not bad_q(fq(f)): continue
            done = False
            for e in sorted(f.edges, key=lambda e: e.calc_length()):
                for v, u in ((e.verts[0], e.verts[1]), (e.verts[1], e.verts[0])):
                    if try_collapse(v, u, e): bmesh.ops.weld_verts(bm, targetmap={v: u}); rep["collapsed"] += 1; done = True; break
                if done: break
            if not done:
                e = max(f.edges, key=lambda e: e.calc_length())
                pl = None
                if len(e.link_faces) == 2:                        # coplanar pair: plane of the better-shaped face holds the other face's far vertex
                    g1, g2 = sorted(e.link_faces, key=lambda g: fq(g)[1]); n1 = tri_n([x.co for x in g1.verts])
                    far = [x for x in g2.verts if x not in e.verts][0]
                    if not bad_q(fq(g1)) and abs((far.co - g1.verts[0].co).dot(n1)) <= 5e-6: pl = n1
                if pl is not None:
                    before = max(fq(g)[1] for g in e.link_faces); ne = bmesh.utils.edge_rotate(e, True)
                    if ne:
                        def up(g): return tri_n([x.co for x in g.verts]).dot(pl) > 0.99
                        ok = max(fq(g)[1] for g in ne.link_faces) < before and not any(fq(g)[0] < 1e-8 for g in ne.link_faces) and all(up(g) for g in ne.link_faces)
                        if ok: rep["flipped"] += 1; done = True                         # (a non-convex quad would fold one triangle: rejected)
                        else: bmesh.utils.edge_rotate(ne, True)                         # back to the old diagonal
            changed |= done
        bm.normal_update()
        if not changed: break
    rep["rounds"] = it + 1
    rep["remaining"] = [{"centreUE": UE(f.calc_center_median()), "areaMm2": round(fq(f)[0] * 1e6, 5), "aspect": round(fq(f)[1], 1),
                         "edgesMm": sorted(round(x.calc_length() * 1000, 3) for x in f.edges)} for f in bm.faces if bad_q(fq(f))]
    return rep
def make_b(segments, grooves=True, lips=0.0, clean=False):
    bm = (bm0 if segments else bm_orig).copy(); BEV = bm.faces.layers.int.new("bevel_face"); rep = {"segments": segments, "grooves": [], "planarClean": clean}
    if segments:
        out = do_bevel(bm, segments)
        for f in out["faces"]: f[BEV] = 1
        bm.normal_update(); bad = [e for e in bm.edges if len(e.link_faces) != 2]
        if bad: raise RuntimeError("bevel left %d non-manifold edges (segments %d), e.g. %s" % (len(bad), segments, [UE(v.co) for v in bad[0].verts]))
    if clean: rep["planarRetriangulation"] = retri_planes(bm, grooves, rep["grooves"])              # r1 (LOD0 / LOD1)
    elif grooves: add_grooves(bm, rep["grooves"])
    if lips: rep["roundedRimEdges"] = round_lips(bm, BEV, lips); rep["rimRadiusMm"] = lips * 1000
    bmesh.ops.dissolve_degenerate(bm, dist=5e-5, edges=bm.edges[:])                  # merge < 0.05 mm slivers left where bevel ends meet cut loops
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    if bad: raise RuntimeError("non-manifold edges after triangulation: %d (segments %d) e.g. %s" % (len(bad), segments, [UE(v.co) for v in bad[0].verts]))
    # an n-gon with collinear cut points can triangulate into a zero-area ear (a, v, b with v on a-b); flipping a-b keeps the shape
    flips = 0
    for _ in range(200):
        sl = [f for f in bm.faces if f.calc_area() < 1e-10]
        if not sl: break
        e = max(sl[0].edges, key=lambda e: e.calc_length())
        if bmesh.utils.edge_rotate(e, True) is None: raise RuntimeError("zero-area triangle near %s cannot be flipped" % UE(sl[0].calc_center_median()))
        flips += 1; bm.normal_update()
    rep["zeroAreaFlips"] = flips
    if clean: rep["sliverClean"] = clean_slivers(bm)
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    if bad: raise RuntimeError("non-manifold edges: %d (segments %d) e.g. %s" % (len(bad), segments, [UE(v.co) for v in bad[0].verts]))
    areas = [f.calc_area() for f in bm.faces]
    if min(areas) < 1e-10: raise RuntimeError("degenerate triangle area %.3g m2" % min(areas))
    sharp = 0
    # smooth only coplanar splits and edges between two bevel faces; flat-to-bevel and all original / groove edges hard, so every flat face
    # keeps its exact face normal (no averaged normals leaking into the bake or the shading)
    # "flat" is decided by geometry (the bevel op also returns rebuilt flat pieces): parallel to an original plane (groove floors included)
    # or lying on a groove wall / end plane
    def flat(f):
        n, cen = f.normal, f.calc_center_median()
        return any(n.dot(c["n"]) > 0.99999 and abs(c["n"].dot(cen) - c["d"]) <= (GD + 5e-4 if c["kind"] == "plane" else 2e-5) for c in CHARTS)
    FLAT = {f: flat(f) for f in bm.faces}
    for e in bm.edges:
        fl = [FLAT[f] for f in e.link_faces]; a = e.calc_face_angle()
        soft = (a < 1e-3 and fl[0] == fl[1]) or (a < math.radians(50) and not any(fl)); e.smooth = soft; sharp += not soft
    for f in bm.faces: f.smooth = True
    rep.update(triangles=len(bm.faces), sharpEdges=sharp, minEdgeMm=round(min(e.calc_length() for e in bm.edges) * 1000, 4), minAreaMm2=round(min(areas) * 1e6, 5))
    return bm, rep
def to_object(bm, name, cname):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); me.update(); o = bpy.data.objects.new(name, me); link(o, cname); return o
step("base", charts=len(CHARTS), bevelEdges=len(BEVEL_KEYS), skipped=len(SKIPPED), concave=CONCAVE)
bmL0, r0 = make_b(2, clean=True); r0["bevelFacesChartFromV1"] = set_uvs_bm(bmL0, "B_LOD0", 0); L0 = to_object(bmL0, "SM_ConsoleShell_B_LOD0", "B_Runtime")
bmL1, r1 = make_b(1, grooves=LOD1_GROOVES, clean=True); r1["groovesKept"] = sorted(LOD1_GROOVES) if LOD1_GROOVES else []; r1["bevelFacesChartFromV1"] = set_uvs_bm(bmL1, "B_LOD1", 1); L1 = to_object(bmL1, "SM_ConsoleShell_B_LOD1", "B_Runtime")
bmL2, r2 = make_b(0, grooves=False); set_uvs_bm(bmL2, "B_LOD2"); L2 = to_object(bmL2, "SM_ConsoleShell_B_LOD2", "B_Runtime")
bmH, rH = make_b(4, lips=0.0009); HI =to_object(bmH, "HP_ConsoleShell_source", "B_HighPoly_SourceOnly")
REP["lods"] = {"LOD0": r0, "LOD1": r1, "LOD2": r2, "highPolySource": rH}
assert r0["triangles"] <= 6000 and r1["triangles"] <= 2500 and r2["triangles"] <= 800, REP["lods"]
step("b-geometry", lod0=r0["triangles"], lod1=r1["triangles"], lod2=r2["triangles"], high=rH["triangles"])
# no fastener heads, no decals, no emissive: detail comes only from bevels, panel seams and closed groove ends (user, 2026-10-27)
REP["fasteners"] = 0
# A: stored data + new UV0 atlas; SourceProjection copied value for value; flat faces reproduce the stored normals
uvA = meA.uv_layers.new(name="UVMap"); spA = meA.uv_layers.new(name="SourceProjection")
for i in range(len(meA.loops)): spA.data[i].uv = SPU[i]
for p in meA.polygons:
    p.use_smooth = False; c = chart_for(p.normal.normalized(), p.center)
    if c is None: raise RuntimeError("A face %d without chart" % p.index)
    for li in p.loop_indices: uvA.data[li].uv = chart_uv(c, meA.vertices[meA.loops[li].vertex_index].co)
meA.update(); A = bpy.data.objects.new("SM_ConsoleShell_A", meA); link(A, "A_Runtime")
step("a-ready")
# ---------------------------------------------------------------- 4. context (read-only reference, never exported)
# local vertices are placed at the part origin of import-manifest.json (no Lcl Translation in the FBX); bounds must match the manifest
MAN = {p["id"]: p for p in json.load(open(os.path.join(os.path.dirname(os.path.dirname(FBX)), "import-manifest.json"), encoding="utf-8"))["parts"]}
REP["context"] = []
for pid, nm in (("part_00077", "ConsoleCenterInsert"), ("part_00079", "HabitatMesh_0079"), ("part_00089", "ConsoleInsertLeft"), ("part_00100", "ConsoleInsertRight"),
                ("part_00095", "ConsoleReturnLeft"), ("part_00106", "ConsoleReturnRight")):
    m = model_mesh(FBX, pid); org = B(MAN[pid]["origin"]); vs = [Vector(v) + org for v in m["vertices"]]
    ue = [UE(v) for v in vs]; lo = [min(p[i] for p in ue) for i in range(3)]; hi = [max(p[i] for p in ue) for i in range(3)]
    err = max(max(abs(lo[i] - MAN[pid]["boundsMin"][i]), abs(hi[i] - MAN[pid]["boundsMax"][i])) for i in range(3))
    if err > 0.01: raise RuntimeError("context %s placed off its manifest bounds by %.4f cm" % (pid, err))
    me = bpy.data.meshes.new("REF_%s_%s" % (pid, nm)); me.from_pydata([tuple(v) for v in vs], [], [tuple(p) for p in m["polygons"]]); me.update()
    link(bpy.data.objects.new(me.name, me), "REF_Context_NotExported"); REP["context"].append({"part": pid, "name": nm, "boundsErrorCm": round(err, 5)})
ORIG = bpy.data.objects.new("REF_part_00076_ConsoleBridge_original", meA.copy()); link(ORIG, "REF_Context_NotExported")
# ---------------------------------------------------------------- 5. materials
def nodes_of(mat): mat.use_nodes = True; nt = mat.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; return nt
def sock(socks, ident): return next(s for s in socks if s.identifier == ident)
def lk(nt, a, b):
    if isinstance(a, (int, float, tuple)): b.default_value = a
    else: nt.links.new(a, b)
def mixf(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = 'FLOAT'; lk(nt, fac, sock(m.inputs, "Factor_Float")); lk(nt, a, sock(m.inputs, "A_Float")); lk(nt, b, sock(m.inputs, "B_Float"))
    return sock(m.outputs, "Result_Float")
def mixc(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = 'RGBA'; lk(nt, fac, sock(m.inputs, "Factor_Float")); lk(nt, a, sock(m.inputs, "A_Color")); lk(nt, b, sock(m.inputs, "B_Color"))
    return sock(m.outputs, "Result_Color")
def math_(nt, op, a, b=None, clamp=False):
    m = nt.nodes.new("ShaderNodeMath"); m.operation = op; m.use_clamp = clamp; lk(nt, a, m.inputs[0])
    if b is not None: lk(nt, b, m.inputs[1])
    return m.outputs[0]
def maprange(nt, x, a, b):
    m = nt.nodes.new("ShaderNodeMapRange"); m.clamp = True; lk(nt, x, m.inputs[0]); m.inputs[1].default_value = a; m.inputs[2].default_value = b; return m.outputs[0]
# paint keeps the hue of mat_0005 (Unity sRGB 0.278 / 0.341 / 0.369 -> linear 0.063 / 0.095 / 0.112, roughness 0.69); worn edges show bare steel
SRGB5 = (0.27843138575553894, 0.34117648005485535, 0.3686274588108063)
LIN5 = tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in SRGB5)
PAINT, PAINT2, METAL = LIN5 + (1,), tuple(c * 1.14 for c in LIN5) + (1,), (0.42, 0.42, 0.40, 1)
def surface_fields(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord"); geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    def noise(scale, detail):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = '3D'; n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); return n.outputs["Fac"]
    low, micro, brk = noise(3.0, 2.0), noise(60.0, 4.0), noise(25.0, 3.0)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 16; ao.inputs["Distance"].default_value = 0.006
    bev = nt.nodes.new("ShaderNodeBevel"); bev.samples = 8; bev.inputs["Radius"].default_value = 0.003
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = 'DOT_PRODUCT'; nt.links.new(bev.outputs[0], dot.inputs[0]); nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    # light wear on outer convex edges only: groove rims sit in local AO < 0.96 and are excluded; strongest on the front top edge, max 0.6
    edge = maprange(nt, math_(nt, 'SUBTRACT', 1.0, dot.outputs["Value"]), 0.02, 0.10)
    convex = maprange(nt, ao.outputs["AO"], 0.96, 0.995)
    zone = math_(nt, 'MULTIPLY', maprange(nt, math_(nt, 'SUBTRACT', 7.68, sep.outputs[0]), 0.0, 0.08), maprange(nt, sep.outputs[2], 0.96, 1.01))
    zone = math_(nt, 'ADD', 0.10, math_(nt, 'MULTIPLY', zone, 0.90))
    wear = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', edge, convex), math_(nt, 'MULTIPLY', zone, maprange(nt, brk, 0.50, 0.70)), clamp=True)
    wear = math_(nt, 'MULTIPLY', wear, 0.6)
    cav = math_(nt, 'SUBTRACT', 1.0, ao.outputs["AO"], clamp=True)
    paint = mixc(nt, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', low, 0.5), 0.6), PAINT, PAINT2)
    paint = mixc(nt, math_(nt, 'MULTIPLY', cav, 0.15), paint, (0.04, 0.045, 0.048, 1))                  # AO-level tone in seams, no grime layer
    base = mixc(nt, wear, paint, METAL)
    rough = math_(nt, 'ADD', 0.64, math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', low, 0.5), 0.10), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', micro, 0.5), 0.04)))
    rough = math_(nt, 'ADD', mixf(nt, wear, rough, 0.34), math_(nt, 'MULTIPLY', cav, 0.10), clamp=True)
    return base, rough, wear
def mat_emit(name, which):
    mat = bpy.data.materials.new(name); nt = nodes_of(mat); out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    if which == "ao":
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 32; ao.inputs["Distance"].default_value = 0.03
        cc = nt.nodes.new("ShaderNodeCombineColor"); [nt.links.new(ao.outputs["AO"], cc.inputs[i]) for i in range(3)]; nt.links.new(cc.outputs[0], em.inputs["Color"])
    else:
        base, rough, wear = surface_fields(nt)
        if which == "base": nt.links.new(base, em.inputs["Color"])
        else: cc = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(rough, cc.inputs[0]); nt.links.new(wear, cc.inputs[1]); cc.inputs[2].default_value = 0; nt.links.new(cc.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"]); return mat
def mat_pbr_proc(name):
    mat = bpy.data.materials.new(name); nt = nodes_of(mat); out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    base, rough, wear = surface_fields(nt); nt.links.new(base, bs.inputs["Base Color"]); nt.links.new(rough, bs.inputs["Roughness"]); nt.links.new(wear, bs.inputs["Metallic"])
    nt.links.new(bs.outputs[0], out.inputs["Surface"]); return mat
M_EB, M_ERM, M_EAO, M_HP = mat_emit("BAKE_emit_basecolor", "base"), mat_emit("BAKE_emit_rough_metal", "rm"), mat_emit("BAKE_emit_ao", "ao"), mat_pbr_proc("HP_procedural_paint")
HI.data.materials.clear(); HI.data.materials.append(M_HP)
# ---------------------------------------------------------------- 6. bakes (Cycles CPU, selected to active), one 2K set per variant
def new_img(name, srgb):
    im = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im
def bake(low, img, btype, hi_mat, samples, **kw):
    mat = bpy.data.materials.get("BAKE_target") or bpy.data.materials.new("BAKE_target"); nt = nodes_of(mat)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; nt.nodes.active = tex; low.data.materials.clear(); low.data.materials.append(mat)
    HI.data.materials[0] = hi_mat
    bpy.context.view_layer.update()
    for o in list(SC.objects): o.select_set(False); o.hide_render = o not in (HI, low)
    HI.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low; SC.cycles.samples = samples
    # rays start 1.2 mm out (groove walls are 3 mm apart) and reach 5 mm (groove floor 2 mm, bevel <= 2.5 mm)
    bpy.ops.object.bake(type=btype, use_selected_to_active=True, cage_extrusion=0.0012, max_ray_distance=0.005, margin=8, margin_type='EXTEND', uv_layer="UVMap", **kw)
TEX = {}
if REUSE:                                                 # r1: the v1 set as is (no bake, no re-save)
    for tag in ("A", "B"):
        TEX[tag] = {}
        for kk in ("BaseColor", "Normal", "ORM"):
            im = bpy.data.images.load(os.path.join(REUSE, "T_ConsoleShell_%s_%s.png" % (tag, kk)), check_existing=False)
            im.colorspace_settings.name = 'sRGB' if kk == "BaseColor" else 'Non-Color'; TEX[tag][kk] = im
    REP["texturesReused"] = REUSE; step("textures-reused", dir=REUSE)
for tag, low in ((("A", A), ("B", L0)) if not REUSE else ()):
    tb = time.time(); ims = {kk: new_img("T_ConsoleShell_%s_%s" % (tag, kk), kk == "BaseColor") for kk in ("BaseColor", "Normal", "AO", "RM")}
    bake(low, ims["Normal"], 'NORMAL', M_HP, 1 if QUICK else 4, normal_space='TANGENT', normal_r='POS_X', normal_g='NEG_Y', normal_b='POS_Z')
    bake(low, ims["AO"], 'EMIT', M_EAO, 2 if QUICK else 8)
    bake(low, ims["BaseColor"], 'EMIT', M_EB, 2 if QUICK else 8)
    bake(low, ims["RM"], 'EMIT', M_ERM, 2 if QUICK else 8)
    px = lambda im: np.array(im.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
    ao, rm = px(ims["AO"]), px(ims["RM"]); orm = np.ones((RES, RES, 4), np.float32); orm[..., 0] = ao[..., 0]; orm[..., 1] = rm[..., 0]; orm[..., 2] = rm[..., 1]
    ims["ORM"] = new_img("T_ConsoleShell_%s_ORM" % tag, False); ims["ORM"].pixels[:] = orm.ravel()
    for kk in ("BaseColor", "Normal", "ORM"):
        ims[kk].filepath_raw = os.path.join(OUT, "textures", "T_ConsoleShell_%s_%s.png" % (tag, kk)); ims[kk].file_format = 'PNG'; ims[kk].save()
    TEX[tag] = ims; step("baked", variant=tag, seconds=round(time.time() - tb, 1))
for o in list(SC.objects): o.hide_render = False
# ---------------------------------------------------------------- 7. preview materials (DirectX normal -> G flipped back for Blender) and plain export slots
def mat_runtime(tag):
    mat = bpy.data.materials.new("PREVIEW_ConsoleShell_%s" % tag); nt = nodes_of(mat); out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    def tex(kk): n = nt.nodes.new("ShaderNodeTexImage"); n.image = TEX[tag][kk]; return n
    bc, orm, nm = tex("BaseColor"), tex("ORM"), tex("Normal")
    nt.links.new(bc.outputs["Color"], bs.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(orm.outputs["Color"], s.inputs[0])
    nt.links.new(s.outputs[1], bs.inputs["Roughness"]); nt.links.new(s.outputs[2], bs.inputs["Metallic"])
    s2 = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(nm.outputs["Color"], s2.inputs[0]); inv = math_(nt, 'SUBTRACT', 1.0, s2.outputs[1])
    cc = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(s2.outputs[0], cc.inputs[0]); nt.links.new(inv, cc.inputs[1]); nt.links.new(s2.outputs[2], cc.inputs[2])
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.space = 'TANGENT'; nmap.uv_map = "UVMap"; nt.links.new(cc.outputs[0], nmap.inputs["Color"]); nt.links.new(nmap.outputs[0], bs.inputs["Normal"])
    nt.links.new(bs.outputs[0], out.inputs["Surface"]); return mat
PREV = {"A": mat_runtime("A"), "B": mat_runtime("B")}
SLOT = {t: bpy.data.materials.new("MI_ConsoleShell_%s" % t) for t in ("A", "B")}        # export slot only: no texture paths inside the FBX
def assign(which):
    for o, t in ((A, "A"), (L0, "B"), (L1, "B"), (L2, "B")): o.data.materials.clear(); o.data.materials.append((PREV if which == "preview" else SLOT)[t])
def flat(name, rgb, rough):
    mat = bpy.data.materials.new(name); nt = nodes_of(mat); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs.inputs["Base Color"].default_value = rgb + (1,); bs.inputs["Roughness"].default_value = rough; nt.links.new(bs.outputs[0], out.inputs["Surface"]); return mat
mo, mc = flat("REF_mat_0005_flat", LIN5, 0.69), flat("REF_context_grey", (0.08, 0.085, 0.09), 0.8)
for o in coll("REF_Context_NotExported").objects: o.data.materials.clear(); o.data.materials.append(mo if o is ORIG else mc)
# ---------------------------------------------------------------- 8. FBX export (settings of convert_meshes.py), one object per file
def export(o, path):
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='OFF', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
assign("slot")
for o in ((A, L0, L1, L2) if not REUSE else (L0, L1)): export(o, os.path.join(OUT, "fbx", o.name + ".fbx"))    # r1: A / LOD2 stay v1 bytes
assign("preview"); step("exported")
# ---------------------------------------------------------------- 9. save blend + report
for nm in [im.name for im in bpy.data.images if im.name.endswith(("_AO", "_RM"))]: bpy.data.images.remove(bpy.data.images[nm])
if bpy.data.materials.get("BAKE_target"): bpy.data.materials.remove(bpy.data.materials["BAKE_target"])
HI.data.materials[0] = M_HP                               # the high-poly source keeps its procedural paint; bake and slot materials are kept
for m in (M_HP, M_EB, M_ERM, M_EAO, SLOT["A"], SLOT["B"]): m.use_fake_user = True   # (0-user datablocks are dropped on save otherwise)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "ConsoleShell_v1_r1.blend" if REUSE else "ConsoleShell_v1.blend"), relative_remap=True, compress=True)
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
REP["exportSettings"] = "convert_meshes.py: axis_forward -Y, axis_up Z, global_scale 1, apply_unit_scale, FBX_SCALE_UNITS, no space bake, modifiers applied, smoothing OFF, tangents, path_mode AUTO (slot materials carry no textures)"
REP["seconds"] = round(time.time() - T0, 1)
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("BUILD_SHELL_OK", r0["triangles"], r1["triangles"], r2["triangles"], REP["seconds"], flush=True)
