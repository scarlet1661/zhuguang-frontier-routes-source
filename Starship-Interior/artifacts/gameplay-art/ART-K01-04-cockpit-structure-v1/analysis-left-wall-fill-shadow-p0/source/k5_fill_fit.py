# Blender background (CPU, BVH ray casts only, no render). Same seated left view as MAIN603/608/633 (eye UE (725,0,187),
# P -26.017714, Y -56.413354, hFOV 76, 1280x720). For every pixel: first visible face (one-sided back faces pass through, as in k4_view),
# then a ray toward the MAIN633 map fill direction (UE ship space toFill) through all opaque ship parts. Writes per-pixel arrays.
# Usage: blender --background --factory-startup --python k5_fill_fit.py -- <ship.npz> <out.npz> <step> <excluded casters "part_a,part_b" | none> [one]
#   "one" = UE 5.8 one-sided shadow casting (ShadowDepthRendering.cpp SetupShadowCullMode); runs used: fit2 (two-sided, none),
#   fitO (one), fitOA (one, part_01838,part_01839), fitOB (one, part_01838,part_01839,part_02460,part_02462); step 2
import bpy, sys, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]; SHIP, OUT, STEP = argv[0], argv[1], int(argv[2]); EXC = set(argv[3].split(",")) if len(argv) > 3 and argv[3] else set()
z = np.load(SHIP, allow_pickle=False); meta = json.loads(str(z["meta"]))
V = []; P = []; owner = []; two = []; base = 0
for k, m in enumerate(meta):
    v = z["v%d" % k]; t = z["t%d" % k]
    V.append(v); P.append(t + base); base += len(v); owner.append(np.full(len(t), k, np.int32)); two.append(np.full(len(t), m["twoSided"], bool))
V = np.vstack(V); P = np.vstack(P); owner = np.concatenate(owner); two = np.concatenate(two)
t0 = time.time(); bvh = BVHTree.FromPolygons([tuple(x) for x in V], [tuple(int(i) for i in p) for p in P], all_triangles=True); print("BVH", len(P), round(time.time() - t0, 1), flush=True)
def ue2raw(a): return Vector((a[0], -a[1], a[2]))
L = ue2raw((0.5566704209457899, 0.6634139342608664, 0.49999999427255587)).normalized(); Ln = np.array(L)
# Shadow casters. UE 5.8 ShadowDepthRendering.cpp SetupShadowCullMode: for VSM / directional depths the mesh keeps its back-face culling,
# so with "one" a one-sided face casts only when its front side faces the light (face normal . toLight > 0); two-sided materials always
# cast. The light direction is fixed, so the caster set is chosen per face up front (no skipping along the ray: skipping a back face by a
# small step would also skip a coincident front face, e.g. the canopy trim lying on the shell rim).
ONESIDED = len(argv) > 4 and argv[4] == "one"; tri = V[P]; nf = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
keep = np.array([meta[o]["id"] not in EXC for o in owner]) & (two | (nf @ Ln > 0) if ONESIDED else True)
sbvh = BVHTree.FromPolygons([tuple(x) for x in V], [tuple(int(i) for i in p) for p in P[keep]], all_triangles=True); sown = owner[keep]
print("shadow casters: excluded parts", sorted(EXC), "one-sided culling", ONESIDED, "caster faces", int(keep.sum()), "of", len(P), flush=True)
mism = [0, 0]
Pd, Yd = math.radians(-26.017714), math.radians(-56.413354)
F = ue2raw((math.cos(Pd) * math.cos(Yd), math.cos(Pd) * math.sin(Yd), math.sin(Pd))); R = ue2raw((-math.sin(Yd), math.cos(Yd), 0.0)); U = ue2raw((-math.sin(Pd) * math.cos(Yd), -math.sin(Pd) * math.sin(Yd), math.cos(Pd)))
EYE = Vector((7.25, 0.0, 1.87)); FOC = 640.0 / math.tan(math.radians(38.0))
W, H = 1280 // STEP, 720 // STEP
part = np.full((H, W), -1, np.int32); face = np.full((H, W), -1, np.int32); pos = np.zeros((H, W, 3), np.float32); nor = np.zeros((H, W, 3), np.float32)
ndl = np.zeros((H, W), np.float32); occ = np.full((H, W), -1, np.int32); occf = np.full((H, W), -1, np.int32); occd = np.zeros((H, W), np.float32); chain = {}
t0 = time.time()
for yy in range(H):
    for xx in range(W):
        px, py = (xx + 0.5) * STEP, (yy + 0.5) * STEP
        d = (F + R * ((px - 640.0) / FOC) + U * ((360.0 - py) / FOC)).normalized(); o = EYE.copy()
        for _ in range(24):
            loc, n, i, dist = bvh.ray_cast(o, d, 60.0)
            if loc is None: break
            mism[0] += 1; mism[1] += int((np.array(n) @ nf[i]) < 0)   # BVH normal vs winding normal used for the caster set
            if n.dot(d) > 0 and not two[i]: o = loc + d * 1e-4; continue
            if n.dot(d) > 0: n = -n
            part[yy, xx] = owner[i]; face[yy, xx] = i; pos[yy, xx] = loc; nor[yy, xx] = n; break
        if part[yy, xx] < 0: continue
        nd = n.dot(L); ndl[yy, xx] = nd
        if nd <= 0: continue
        s = loc + n * 2e-3; hits = []
        for _ in range(8):   # first caster decides; the following ones are only listed (coincident blockers)
            hl, hn, hi, hd = sbvh.ray_cast(s, L, 30.0)
            if hl is None: break
            hits.append((int(sown[hi]), int(hi), float((hl - loc).length))); s = hl + L * 1e-4
        if hits: occ[yy, xx], occf[yy, xx], occd[yy, xx] = hits[0]; chain["%d,%d" % (xx, yy)] = hits
    if yy % 40 == 0: print("row", yy, round(time.time() - t0, 1), flush=True)
np.savez_compressed(OUT, part=part, face=face, pos=pos, nor=nor, ndl=ndl, occ=occ, occf=occf, occd=occd, names=np.array(json.dumps([m["id"] + " " + m["name"] for m in meta])), chain=np.array(json.dumps(chain)), step=STEP)
print("normal sign mismatches BVH vs winding", mism[1], "of", mism[0]); print("DONE", round(time.time() - t0, 1))

