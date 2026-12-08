# ART-GP-006C (Claude, MAIN-169 remaining order #2): 青禾 (agri_surface) terrain and facilities - production pieces on the frozen
# surface005 frame (contract.json revision 2), same conventions as ART-GP-006A / 006B (float64 construction, no coplanar overlaps,
# exact quarter-turn FBX export, exact convex hulls, per-element collision proposals, manifest per production-handoff.json).
# Replaces ONLY the two delivered pieces the contract lists as replaceable after review (SM_AGP005_VistaGround / VistaHills); the
# pad, markings, guides, fence, service desk and VistaFarm stay as delivered (never exported here, never touched).
# Answers the MAIN-168 / 169 review of the concept:
#   - terrain: one continuous grid (5 m inside +-650 m, then 3 % wider per line out to 18 km) split along grid lines into 6 x 6
#     chunks with identical seam vertices; the collision IS the visible triangles of each chunk (no height limit, no wall);
#     it replaces the concept's grid + overlapping far ring
#   - the rise side gets three big terraces (+12 / +22 / +34 m) with quiet, gently sloping plateaus instead of dense equal strips;
#     a stone revetment wall at the first riser foot is the near anchor seen from the pad edge
#   - near / mid / far anchors outside the protected zone: grain elevator + loading tower + galleries (near), greenhouse group on
#     terrace 1 and a water tower on terrace 2 (mid), viaduct over the valley and ridge wind turbines (far)
#   - concept details that floated are grounded: viaduct ends on abutments where the ground meets the deck, gallery 2 ends on a
#     support tower, every ground-standing part is sunk 0.5-1 m with its buried bottom face removed (nothing coplanar with ground)
# Space: port-local Blender metres (surface005): X, Y ground plane, Z up, origin = ship reference point; pad top -1.655 m; the new
# terrain lies at PAD_Z = -2.12 m inside r 260 m (1.5 cm under the delivered VistaFarm, below the delivered Floor top).
# Delivered in small packs (MAIN-175 "先小包验收"): PACK "near" = the four central terrain chunks (x, y -650 .. 650 m) plus the near and
# mid anchors standing inside them; PACK "far" = the 32 outer chunks, the viaduct, river and ridge turbines. Both packs come from the
# same deterministic grid, so the seams of neighbouring chunks share bit-identical vertices whichever pack they ship in.
# MAIN-177: terrain normals of near-r2 and far come from the gradient of the COMPLETE height field, cut after computing, written as free
# per-vertex normals - every shared seam vertex gets one float32 value; "near" still reproduces the delivered r1 (per-chunk smooth normals).
# Usage: blender -b --factory-startup --python build_qinghe.py -- <staging dir> <work dir> <contract.json> [near | near-r2 | far | all]
import bpy, sys, os, json, math, hashlib, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proxy_tools as pt
A_ = sys.argv[sys.argv.index("--") + 1:]; STAGE, WORK, CONTRACT = [os.path.abspath(p) for p in A_[:3]]; PACK = A_[3] if len(A_) > 3 else "near"
for d in ("fbx", "obj", "data", "source"): os.makedirs(os.path.join(STAGE, d), exist_ok=True)
os.makedirs(WORK, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene
CT = json.loads(open(CONTRACT, "rb").read().decode("utf-8-sig")); AG = next(p for p in CT["places"] if p["id"] == "agri_surface")
KEEP = {"%d_%s" % (i, v["kind"]): (v["min"], v["max"]) for i, v in enumerate(AG["newSolidExclusionVolumesBlenderM"])}
KEEP["approach_corridor_r2"] = ((-30, -320, -1.05), (30, 30, 140.0)); KEEP["descent_column_r2"] = ((-16, -16, -1.05), (16, 16, 140.0))
PAD_Z = -2.12
MATS = {"terrain": ("MI_AGP006_QingheTerrain", (.30, .29, .22), .92, 0.0, None, 0), "stone": ("MI_AGP006_RevetmentStone", (.38, .36, .32), .9, 0.0, None, 0),
        "silo": ("MI_AGP006_SiloPaint", (.70, .68, .62), .5, 0.0, None, 0), "hull": ("MI_AGP006_HullPanel", (.50, .51, .49), .55, 0.0, None, 0),
        "dark": ("MI_AGP006_StructureDark", (.06, .065, .07), .6, .3, None, 0), "rust": ("MI_AGP006_RustPaint", (.36, .20, .10), .65, 0.0, None, 0),
        "deck": ("MI_AGP006_Concrete", (.42, .41, .39), .85, 0.0, None, 0), "white": ("MI_AGP006_TurbineWhite", (.82, .83, .82), .45, 0.0, None, 0),
        "glass": ("MI_AGP006_GreenhouseGlass", (.10, .14, .12), .12, 0.0, None, 0), "win": ("MI_AGP006_WindowWarm", (.20, .18, .15), .4, 0.0, (1.0, .72, .42), 7.0),
        "water": ("MI_AGP006_RiverWater", (.05, .12, .14), .08, 0.0, None, 0), "beacon": ("MI_AGP006_Beacon", (.30, .02, .02), .4, 0.0, (1.0, .08, .04), 40.0)}
ORDER = list(MATS)
def srgb8(c): return [int(round(255 * ((12.92 * v) if v <= .0031308 else (1.055 * v ** (1 / 2.4) - .055)))) for v in c]
MAT = {}
for k, (slot, base, rough, metal, emit, es) in MATS.items():
    m = bpy.data.materials.new(slot); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    if k == "terrain":                                                                     # preview: tint by the vertex colour (rock / field / wet)
        nt = m.node_tree; ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"; sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ca.outputs["Color"], sp.inputs[0])
        mx1 = nt.nodes.new("ShaderNodeMix"); mx1.data_type = "RGBA"; mx1.inputs["A"].default_value = (*base, 1); mx1.inputs["B"].default_value = (.36, .34, .30, 1); nt.links.new(sp.outputs["Red"], mx1.inputs["Factor"])
        mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = "RGBA"; nt.links.new(mx1.outputs["Result"], mx2.inputs["A"]); mx2.inputs["B"].default_value = (.20, .30, .09, 1); nt.links.new(sp.outputs["Green"], mx2.inputs["Factor"])
        mx3 = nt.nodes.new("ShaderNodeMix"); mx3.data_type = "RGBA"; nt.links.new(mx2.outputs["Result"], mx3.inputs["A"]); mx3.inputs["B"].default_value = (.12, .20, .10, 1); nt.links.new(sp.outputs["Blue"], mx3.inputs["Factor"])
        nt.links.new(mx3.outputs["Result"], b.inputs["Base Color"])
    MAT[k] = m
SPEC = {MATS[k][0]: {"baseColorLinear": list(MATS[k][1]), "baseColorSRGB8": srgb8(MATS[k][1]), "roughness": MATS[k][2], "metallic": MATS[k][3],
                     **({"emissiveColorLinear": list(MATS[k][4]), "previewEmissionStrength": MATS[k][5], "emissive": "windows / beacon only"} if MATS[k][4] else {}),
                     "textures": None} for k in ORDER}
SPEC["MI_AGP006_QingheTerrain"]["vertexColour"] = "Col (linear): R = rock (slope), G = crop field (terrace plateaus), B = wet meadow (river valley); blend tiling ground textures by it"
SPEC["MI_AGP006_GreenhouseGlass"]["note"] = "glazing: translucent / reflective in engine; preview opaque"
# ---------------------------------------------------------------- terrain
def vnoise(x, y, seed, scale):
    r = np.random.default_rng(seed).random((257, 257)); r[256, :] = r[0, :]; r[:, 256] = r[:, 0]
    X, Y = x / scale, y / scale; xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
    fx, fy = X - xi, Y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); xi %= 256; yi %= 256
    a_, b_, c_, d_ = r[xi, yi], r[xi + 1, yi], r[xi, yi + 1], r[xi + 1, yi + 1]
    return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy
def fbm(x, y, seed, scale, octv=5):
    s, amp, tot = 0, 1, 0
    for o in range(octv): s = s + amp * vnoise(x, y, seed + o, scale / 2 ** o); tot += amp; amp *= .5
    return s / tot
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
RISE_AZ, DROP_AZ = math.radians(150), math.radians(5)
def H(X, Y):
    X, Y = np.asarray(X, float), np.asarray(Y, float); r = np.hypot(X, Y); th = np.arctan2(Y, X)
    wr = sstep(.05, .55, np.cos(th - RISE_AZ)); wd = sstep(.05, .55, np.cos(th - DROP_AZ))
    terr = 12 * sstep(302, 306, r) + 22 * sstep(560, 590, r) + 34 * sstep(830, 865, r)                 # three big terraces
    terr = terr + 2.5 * sstep(306, 560, r) + 4 * sstep(590, 830, r) + 6 * sstep(865, 1250, r)             # quiet plateau slopes
    terr = terr + 300 * sstep(1300, 3200, r) ** 1.3 * (.75 + .5 * fbm(X, Y, 3, 1400))                   # hills beyond terrace 3
    cx = 1050 + 160 * np.sin(Y / 420.0)
    valley = -95 * sstep(300, 430, r) + 380 * sstep(2300, 4400, r) * (.6 + .4 * fbm(X, Y, 9, 1800)) - 9 * np.exp(-((X - cx) / 38.0) ** 2)
    z = PAD_Z + wr * terr + wd * valley + (1 - wr) * (1 - wd) * 30 * sstep(300, 1500, r) * fbm(X, Y, 13, 700)
    z = z + 1.5 * (fbm(X, Y, 11, 260) - .5) * sstep(320, 600, r) * (1 - .8 * wr * sstep(306, 320, r))   # mild undulation, kept off the plateau edges
    ridge = 1 - np.abs(2 * fbm(X, Y, 21, 3800) - 1)
    z = z + 560 * sstep(4400, 5200, r) + 1500 * sstep(4800, 8500, r) * ridge ** 1.4
    return np.where(r < 260, PAD_Z, z)
def g(x, y): return float(H(np.array([x]), np.array([y]))[0])
def grid_axis():
    out, s, x = [], 5.0, 650.0
    while x < 18000.0 - 1e-9: s *= 1.03; x = min(x + s, 18000.0); out.append(x)
    out = np.array(out); return np.concatenate([-out[::-1], np.arange(-650.0, 650.0001, 5.0), out])
AX = grid_axis(); NA = len(AX)
EDGES = [int(np.argmin(np.abs(AX - e))) for e in (-18000, -4500, -650, 0, 650, 4500, 18000)]
def terrain_colours(X, Y, Z):
    gy, gx = np.gradient(Z, AX, AX); slope = 1 - 1 / np.sqrt(1 + gx * gx + gy * gy); r = np.hypot(X, Y); th = np.arctan2(Y, X)
    wr = sstep(.05, .55, np.cos(th - RISE_AZ)); wd = sstep(.05, .55, np.cos(th - DROP_AZ)); cx = 1050 + 160 * np.sin(Y / 420.0)
    R = sstep(.06, .35, slope); G = wr * (1 - R) * sstep(306, 330, r) * (1 - sstep(1250, 1600, r)); B = wd * (1 - R) * sstep(420, 470, r) * np.exp(-((X - cx) / 140.0) ** 2)
    return np.stack([R, G, B, np.ones_like(R)], -1)
# ---------------------------------------------------------------- float64 primitives (as ART-GP-006A / 006B)
X3, Y3, Z3 = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
BOXF = {"-x": (0, 1, 3, 2), "+x": (4, 6, 7, 5), "-y": (0, 4, 5, 1), "+y": (2, 3, 7, 6), "-z": (0, 2, 6, 4), "+z": (1, 5, 7, 3)}
class Piece(pt.Tracked):
    def __init__(s, pid, pivot, lod): s.id, s.pivot, s.L = pid, np.array(pivot, float), lod; s.V, s.F, s.M = [], [], []; s.C = None; s.sockets = {}; s.track_init()
    def add(s, V, F, m, out):
        V = [np.asarray(p, float) for p in V]; b = len(s.V); s.V += V
        for f in F:
            Q = [V[i] for i in f]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q)))
            o = out(sum(Q) / len(Q)) if callable(out) else np.asarray(out, float)
            if n @ o < 0: f = tuple(f[::-1])
            s.F.append(tuple(i + b for i in f)); s.M.append(m)
def abox(P, lo, hi, m, omit=()):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); c = (lo + hi) / 2; P.begin("box", c=tuple(c), axes=(X3, Y3, Z3), h=tuple((hi - lo) / 2))
    V = [np.array((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    P.add(V, [f for k, f in BOXF.items() if k not in omit], m, lambda q: q - c); P.end()
def obox(P, c, axes, h, m, omit=()):
    c = np.asarray(c, float); e = [nrm(a) for a in axes]; P.begin("box", c=tuple(c), axes=tuple(e), h=tuple(h))
    V = [c + sx * h[0] * e[0] + sy * h[1] * e[1] + sz * h[2] * e[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    P.add(V, [f for k, f in BOXF.items() if k not in omit], m, lambda q: q - c); P.end()
def beam(P, a, b, w, m, ref=Z3, caps=(True, True)):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); ax = (b - a) / L
    r = ref if np.linalg.norm(np.cross(ax, ref)) > 1e-6 else X3; u = nrm(np.cross(ax, r)); v = np.cross(ax, u)
    omit = tuple(k for k, on in (("-z", caps[0]), ("+z", caps[1])) if not on)
    P.begin("beam", c=tuple((a + b) / 2), axes=(u, v, ax), h=(w / 2, w / 2, L / 2)); obox(P, (a + b) / 2, (u, v, ax), (w / 2, w / 2, L / 2), m, omit); P.end()
def prism(P, c, ax, e1, r, h0, h1, n, m, caps=(True, True), phase=0.0):
    c, ax = np.asarray(c, float), nrm(ax); e1 = nrm(np.asarray(e1, float) - ax * (np.asarray(e1, float) @ ax)); e2 = np.cross(ax, e1)
    th = [2 * math.pi * (i + phase) / n for i in range(n)]
    R0 = [c + ax * h0 + r * (math.cos(t) * e1 + math.sin(t) * e2) for t in th]; R1 = [p + ax * (h1 - h0) for p in R0]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if caps[0]: F.append(tuple(range(n))[::-1])
    if caps[1]: F.append(tuple(range(n, 2 * n)))
    eps = 1e-3 * (h1 - h0)
    def out(q): t = np.clip((q - c) @ ax, h0 + eps, h1 - eps); return q - (c + ax * t)
    P.begin("cyl"); P.add(R0 + R1, F, m, out); P.end()
def extrude(P, base_pts, ax, length, m, omit_faces=()):
    """Convex polygon (list of 3D points, any order around) extruded along ax by length; omit_faces: indices of side faces to drop."""
    B = [np.asarray(p, float) for p in base_pts]; n = len(B); T = [p + np.asarray(ax, float) * length for p in B]; c = (sum(B) + sum(T)) / (2 * n)
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n) if i not in omit_faces] + [tuple(range(n)), tuple(range(n, 2 * n))]
    P.begin("cyl"); P.add(B + T, F, m, lambda q: q - c); P.end()
def ground_box(P, cx, cy, hx, hy, top, m, sink=.5, axes=None):
    """Box standing on the terrain: bottom = lowest ground under its footprint - sink (buried face removed)."""
    if axes is None:
        corners = [(cx + sx * hx, cy + sy * hy) for sx in (-1, 1) for sy in (-1, 1)] + [(cx, cy)]
        zb = min(g(x, y) for x, y in corners) - sink; abox(P, (cx - hx, cy - hy, zb), (cx + hx, cy + hy, top), m, omit=("-z",)); return zb
    u, v = nrm(axes[0]), nrm(axes[1]); corners = [np.array((cx, cy, 0)) + sx * hx * u + sy * hy * v for sx in (-1, 1) for sy in (-1, 1)]
    zb = min(g(p[0], p[1]) for p in corners) - sink; obox(P, (cx, cy, (zb + top) / 2), (u, v, Z3), (hx, hy, (top - zb) / 2), m, omit=("-z",)); return zb
# ---------------------------------------------------------------- facilities (concept positions; grounded, coplanar-safe)
G0 = PAD_Z
def grain_elevator(P):
    ex, ey = 150.0, 20.0; L = P.L
    P.el("silos")
    for i in range(3):
        for j in range(2):
            x, y = ex + i * 14, ey + j * 14 - 7; zb = min(g(x + dx, y + dy) for dx in (-6.5, 6.5) for dy in (-6.5, 6.5)) - .5
            prism(P, (x, y, zb), Z3, X3, 6.5, 0, G0 + 44.6 - zb, 28 if L == 0 else 14, "silo", caps=(False, True))
            prism(P, (x, y, G0), Z3, X3, 6.7, 44.0, 45.5, 28 if L == 0 else 14, "dark")       # roof ring; silo top cap sits inside it
    P.el("work_tower"); ground_box(P, ex - 13, ey, 6, 6, G0 + 62, "silo"); abox(P, (ex - 20, ey - 7, G0 + 61), (ex - 6, ey + 7, G0 + 67), "rust")
    P.el("work_tower_windows", "decoration", reason="window glazing set into the tower wall (glow)", parent="work_tower")
    for k in range(6): abox(P, (ex - 15.5, ey - 6.15, G0 + 6.8 + k * 9), (ex - 10.5, ey - 5.9, G0 + 9.2 + k * 9), "win")
def galleries(P):
    ex, ey = 150.0, 20.0
    P.el("gallery_1"); beam(P, (ex - 13, ey, G0 + 58), (74, 26, G0 + 34), 3.4, "rust")
    P.el("gallery_2"); beam(P, (ex - 13, ey, G0 + 52), (ex + 40, ey + 60, G0 + 30), 3.4, "rust")
    P.el("gallery_posts")
    for t in (.33, .66):
        p = np.array((ex - 13, ey, G0 + 58)) * (1 - t) + np.array((74, 26, G0 + 34)) * t; zb = g(p[0], p[1]) - 1.0
        beam(P, (p[0], p[1], zb), (p[0], p[1], p[2] - 1.0), 1.2, "dark", caps=(False, True))
    p = np.array((ex - 13, ey, G0 + 52)) * .5 + np.array((ex + 40, ey + 60, G0 + 30)) * .5; zb = g(p[0], p[1]) - 1.0
    beam(P, (p[0], p[1], zb), (p[0], p[1], p[2] - 1.0), 1.2, "dark", caps=(False, True))
    P.el("gallery_2_end_tower"); ground_box(P, ex + 40, ey + 60, 3, 3, G0 + 31, "dark")    # concept gallery 2 ended in mid-air
    P.el("loading_tower"); ground_box(P, 74, 26, 3, 3, G0 + 34, "dark"); abox(P, (70, 22, G0 + 33.5), (78, 30, G0 + 38.5), "rust")
def ops_tower(P):
    x, y = -75.0, -112.0
    P.el("ops_tower"); ground_box(P, x, y, 4, 4, G0 + 30, "hull"); abox(P, (x - 7.6, y - 7.6, G0 + 36.2), (x + 7.6, y + 7.6, G0 + 37.8), "dark")
    P.el("ops_cab"); abox(P, (x - 7, y - 7, G0 + 29.8), (x + 7, y + 7, G0 + 36.4), "win")    # glazed cab (solid room), lit
    P.el("antenna"); prism(P, (x, y, G0 + 37.4), Z3, X3, .4, 0, 14.4, 8, "dark"); abox(P, (x - .7, y - .7, G0 + 51.6), (x + .7, y + .7, G0 + 53.0), "beacon")
def sheds(P):
    P.el("sheds")
    for x0, y0 in ((-200, -60), (-200, -30)):
        for k in range(3): ground_box(P, x0 - k * 22, y0, 10, 12, G0 + 10 + 6 * k, ("hull", "silo", "rust")[k])
VA0, VA1 = np.array((330.0, 260.0)), np.array((1500.0, 1300.0)); VD = nrm(VA1 - VA0); DECK = G0 + 7.0
def viaduct_ends():
    """Abutments where the ground comes within 8 m under the deck. The pad-side plateau is PAD_Z = deck - 7 m, so the west end stops at
    the escarpment top; a 6 m rule (first run) never triggered there and walked the full 400 m back to the pad (31, -6) - fixed."""
    s0 = 0.0
    while g(*(VA0 - VD * s0)) < DECK - 8 and s0 < 400: s0 += 1.0
    s1 = 0.0
    while g(*(VA1 + VD * s1)) < DECK - 8 and s1 < 4000: s1 += 2.0
    assert s0 < 400 and s1 < 4000 and np.hypot(*(VA0 - VD * s0)) > 260, ("viaduct abutment search failed", s0, s1)
    return VA0 - VD * s0, VA1 + VD * s1
VW, VE = viaduct_ends(); VM = (VW + VE) / 2
def viaduct(half):
    def f(P):
        a, b = (VW, VM) if half == 0 else (VM, VE); side = np.array((-VD[1], VD[0], 0.0)); L = np.linalg.norm(b - a)
        ext = 2.0 if half == 0 else 0.0                                                  # the deck runs 2 m past the west abutment centre only; the halves meet at VM
        P.el("deck"); obox(P, (*((a + b) / 2 - VD * ext / 2), DECK), (VD.tolist() + [0.0], side, Z3), (L / 2 + ext / 2, 6.0, 2.2), "deck", omit=("+x",) if half == 0 else ("-x",))
        n = int(L // 80)                                                                  # (first far run: both halves ran 2 m into each other and both carried the VM pier -> coplanar)
        P.el("piers")
        for i in range(0 if half == 0 else 1, n + 1):                                    # the joint pier at VM belongs to the west half only
            p = a + (b - a) * (i / max(n, 1)); zf = g(*p)
            if DECK - zf > 9: abox(P, (p[0] - 4.5, p[1] - 4.5, zf - 1.0), (p[0] + 4.5, p[1] + 4.5, DECK - 1.0), "deck", omit=("-z",)); abox(P, (p[0] - 7, p[1] - 7, DECK - 5.0), (p[0] + 7, p[1] + 7, DECK - 2.0), "deck")
        end = VW if half == 0 else VE
        P.el("abutment"); ground_box(P, end[0], end[1], 8, 8, DECK - 1.0, "deck", sink=1.0, axes=(VD.tolist() + [0.0], (-VD[1], VD[0], 0.0)))
    return f
TURB = [(-1250, 900), (-1500, 650), (-1700, 300), (-1050, 1250), (-1800, -60)]
def turbine(k):
    def f(P):
        x, y = TURB[k]; z0 = g(x, y)
        P.el("tower"); zb = min(g(x + dx, y + dy) for dx in (-2.2, 2.2) for dy in (-2.2, 2.2)) - 1.0
        prism(P, (x, y, zb), Z3, X3, 2.2, 0, z0 + 92 - zb, 12 if P.L == 0 else 6, "white", caps=(False, True)); abox(P, (x - 2, y - 8, z0 + 91), (x + 2, y + 2, z0 + 95), "white")
        P.el("hub"); abox(P, (x - 1.5, y - 10.2, z0 + 91.5), (x + 1.5, y - 7.5, z0 + 94.5), "white")   # rotor in front of the nacelle (first run: blades met at one point
        P.el("blades")                                                                    # inside the nacelle, their side faces on one plane -> coplanar overlap at the root)
        for b in range(3):
            a_ = math.radians(b * 120 + 25 * k); d2 = np.array((math.cos(a_), 0, math.sin(a_))); hub = np.array((x, y - 9, z0 + 93)); beam(P, hub + d2 * 1.0, hub + d2 * 49, 1.6, "white", caps=(False, True))
    return f
def revetment(P):
    """Stone retaining wall at the foot of the first terrace riser (r 301.0-302.2, rise sector): one continuous strip, a convex
    segment per 2.5 deg (no internal end faces), bottom 1 m under the lower ground, top 0.8 m over the upper terrace."""
    P.el("wall"); r0, r1 = 301.0, 302.2; az = np.radians(np.arange(95.0, 205.0001, 2.5)); st = []
    for a in az:
        d = np.array((math.cos(a), math.sin(a), 0.0)); up = g(*(d[:2] * 312)); lo = min(g(*(d[:2] * 300.5)), g(*(d[:2] * 303.5)))
        st.append((d, lo - 1.0, up + 0.8, up - lo))
    for i in range(len(st) - 1):
        (d0, b0, t0, h0), (d1, b1, t1, h1) = st[i], st[i + 1]
        if min(h0, h1) < 2.0: continue                                                    # no wall where the riser has faded out
        V = [d0 * r0 + Z3 * b0, d0 * r0 + Z3 * t0, d0 * r1 + Z3 * b0, d0 * r1 + Z3 * t0, d1 * r0 + Z3 * b1, d1 * r0 + Z3 * t1, d1 * r1 + Z3 * b1, d1 * r1 + Z3 * t1]
        c = sum(V) / 8; tg = nrm(d1 - d0); first = i == 0 or min(st[i - 1][3], h0) < 2.0; last = i == len(st) - 2 or min(h1, st[i + 2][3]) < 2.0
        P.begin("hexa")
        P.add(V, [(0, 4, 5, 1)], "stone", -(d0 + d1)); P.add(V, [(2, 3, 7, 6)], "stone", d0 + d1); P.add(V, [(1, 5, 7, 3)], "stone", Z3)
        if first: P.add(V, [(0, 1, 3, 2)], "stone", -tg)
        if last: P.add(V, [(4, 6, 7, 5)], "stone", tg)
        P.end()
def greenhouses(P):
    d = np.array((math.cos(RISE_AZ), math.sin(RISE_AZ), 0.0)); t = np.array((-d[1], d[0], 0.0)); C0 = d * 405
    for i, (a, b) in enumerate([(a, b) for a in (-9.0, 9.0) for b in (-46.0, 0.0, 46.0)]):
        c = C0 + d * a + t * b; foot = [c + d * sx * 6.6 + t * sy * 20.6 for sx in (-1, 1) for sy in (-1, 1)]
        zlo = min(g(p[0], p[1]) for p in foot); zhi = max(g(p[0], p[1]) for p in foot)
        P.el("plinth_%d" % i); obox(P, (c[0], c[1], (zlo - .5 + zhi + .4) / 2), (d, t, Z3), (6.6, 20.6, (zhi + .4 - zlo + .5) / 2), "deck", omit=("-z",))
        P.el("hall_%d" % i); z0 = zhi + .3
        sec = [c + d * -6 + Z3 * z0, c + d * 6 + Z3 * z0, c + d * 6 + Z3 * (z0 + 4), c + Z3 * (z0 + 6.5), c + d * -6 + Z3 * (z0 + 4)]
        extrude(P, [p - t * 20 for p in sec], t, 40, "glass", omit_faces=(0,))           # floor face buried in the plinth
        if P.L == 0: P.el("hall_%d_ridge" % i); beam(P, c - t * 20.3 + Z3 * (z0 + 6.6), c + t * 20.3 + Z3 * (z0 + 6.6), .5, "dark")
def water_tower(P):
    a = math.radians(140); c = np.array((math.cos(a), math.sin(a))) * 700; zt = max(g(c[0] + sx * 6, c[1] + sy * 6) for sx in (-1, 1) for sy in (-1, 1)) + 28
    P.el("legs"); legs = [(c[0] + sx * 6, c[1] + sy * 6) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in legs: beam(P, (x, y, g(x, y) - 1.0), (x, y, zt + .5), 1.6, "dark", caps=(False, True))
    P.el("bracing")
    for lv in (.35, .7):
        for (x0, y0), (x1, y1) in (((legs[0]), legs[1]), (legs[1], legs[3]), (legs[3], legs[2]), (legs[2], legs[0])):
            z = g(x0, y0) * (1 - lv) + zt * lv; dv = nrm(np.array((x1 - x0, y1 - y0, 0.0))); a3, b3 = np.array((x0, y0, z)) + dv * .7, np.array((x1, y1, z)) - dv * .7
            beam(P, a3, b3, .9, "rust")
    P.el("tank"); prism(P, (c[0], c[1], zt), Z3, X3, 7.5, 0, 10, 24 if P.L == 0 else 12, "silo"); prism(P, (c[0], c[1], zt), Z3, X3, 3, 9.6, 12, 12 if P.L == 0 else 6, "dark")
RIVER_Z = PAD_Z - 99
def river(P):
    """Valley water surface over the carved channel (decoration: the terrain chunk under it carries the collision)."""
    P.el("water", "decoration", reason="water surface 0-3 m above the carved channel bed; the terrain surface underneath is the collision", parent="SM_AGP006_Qinghe_Terrain")
    ys = np.arange(-3000.0, 3000.01, 20.0); keep = [y for y in ys if g(1050 + 160 * math.sin(y / 420), y) < RIVER_Z - .5]
    runs, cur = [], []
    for y in ys:
        if y in keep: cur.append(y)
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)
    for run in runs:
        if len(run) < 2: continue
        V = []
        for y in run: cx = 1050 + 160 * math.sin(y / 420); V += [np.array((cx - 34, y, RIVER_Z)), np.array((cx + 34, y, RIVER_Z))]
        P.begin("strip"); P.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(run) - 1)], "water", Z3); P.end()
def terrain_tile(a, b):
    def f(P):
        i0, i1, j0, j1 = EDGES[a], EDGES[a + 1], EDGES[b], EDGES[b + 1]
        xs, ys = AX[i0:i1 + 1], AX[j0:j1 + 1]; X, Y = np.meshgrid(xs, ys, indexing="ij"); Zg = H(X, Y)
        Zfull = H(*np.meshgrid(AX, AX, indexing="ij")) if "ZF" not in globals() else ZF
        col = terrain_colours(*np.meshgrid(AX, AX, indexing="ij"), Zfull)[i0:i1 + 1, j0:j1 + 1] if "CF" not in globals() else CF[i0:i1 + 1, j0:j1 + 1]
        nx, ny = len(xs), len(ys); V = np.stack([X, Y, Zg], -1).reshape(-1, 3)
        idx = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)[None, :]).ravel()
        Fq = np.concatenate([np.stack([idx, idx + ny, idx + ny + 1], 1), np.stack([idx, idx + ny + 1, idx + 1], 1)])      # CCW from above
        P.el("terrain", "surface"); P.begin("grid"); b0 = len(P.V); P.V += [v for v in V]; P.F += [tuple(int(k) + b0 for k in t) for t in Fq]; P.M += ["terrain"] * len(Fq); P.end()
        P.C = col.reshape(-1, 4); P.gridshape = (nx, ny); P.grid = (i0, i1, j0, j1)
    return f
ZF = H(*np.meshgrid(AX, AX, indexing="ij")); CF = terrain_colours(*np.meshgrid(AX, AX, indexing="ij"), ZF)
def grid_vertex_normals():
    """Blender's smooth-normal rule (face normals summed with the corner angle as weight, then normalised) evaluated over the COMPLETE
    575 x 575 grid triangulation (same diagonal split as every chunk), from the float32 positions Blender stores; float64 arithmetic."""
    Pf = np.stack(list(np.meshgrid(AX, AX, indexing="ij")) + [ZF], -1).astype(np.float32).astype(np.float64).reshape(-1, 3); n1 = NA
    idx = (np.arange(NA - 1)[:, None] * n1 + np.arange(NA - 1)[None, :]).ravel()
    T = np.concatenate([np.stack([idx, idx + n1, idx + n1 + 1], 1), np.stack([idx, idx + n1 + 1, idx + 1], 1)])
    A0, B0, C0 = Pf[T[:, 0]], Pf[T[:, 1]], Pf[T[:, 2]]; fn = np.cross(B0 - A0, C0 - A0); fn /= np.linalg.norm(fn, axis=1)[:, None]; acc = np.zeros_like(Pf)
    for a, b, c, k in ((A0, B0, C0, 0), (B0, C0, A0, 1), (C0, A0, B0, 2)):
        e1, e2 = b - a, c - a; w = np.arccos(np.clip((e1 * e2).sum(1) / np.linalg.norm(e1, axis=1) / np.linalg.norm(e2, axis=1), -1, 1)); np.add.at(acc, T[:, k], fn * w[:, None])
    return (acc / np.linalg.norm(acc, axis=1)[:, None]).reshape(NA, NA, 3)
NORMALS = "chunk" if PACK == "near" else "global"      # "near" reproduces the delivered r1 (Blender smooth normals of each chunk alone);
ELEM = {}                                               # MAIN-177: near-r2 and far both take the one complete-neighbourhood rule below
GNRM32 = grid_vertex_normals().astype(np.float32) if NORMALS == "global" else None
NSEAM = collections.Counter()
def chunk_normals(P, vn):
    """Normals of a chunk = the angle-weighted normal of every vertex over its COMPLETE neighbourhood in the whole grid. Inside a chunk
    that neighbourhood is the chunk's own, so Blender's own vertex normal vn (float32) is kept bit for bit (= r1); on the chunk's border
    rows / columns the chunk alone misses the neighbour chunk's faces, so the whole-grid value (GNRM32) is written - the same float32 triple
    in both chunks of a seam. (MAIN-177 trials replaced: np.gradient normals differed from r1 by up to 21 deg on the terrace risers;
    the MAIN-176 far trial copied r1 border normals into the far chunks.)"""
    i0, i1, j0, j1 = P.grid; G = vn.reshape(i1 - i0 + 1, j1 - j0 + 1, 3).copy(); S = GNRM32[i0:i1 + 1, j0:j1 + 1]
    for sl in (np.s_[0, :], np.s_[-1, :], np.s_[:, 0], np.s_[:, -1]): G[sl] = S[sl]
    NSEAM[P.id] = 2 * (i1 - i0 + 1) + 2 * (j1 - j0 + 1) - 4; return G.reshape(-1, 3)
PIECES = [("SM_AGP006_Qinghe_Terrain_r%dc%d" % (a, b), (0, 0, 0), terrain_tile(a, b), "terrain chunk %d,%d (x %.0f..%.0f, y %.0f..%.0f m); collision = these triangles" % (a, b, AX[EDGES[a]], AX[EDGES[a + 1]], AX[EDGES[b]], AX[EDGES[b + 1]]), False)
          for a in range(6) for b in range(6)]
PIECES += [("SM_AGP006_Qinghe_GrainElevator", (164, 20, 0), grain_elevator, "near anchor: six silos, work tower and head house at the terrace edge", True),
           ("SM_AGP006_Qinghe_Galleries", (120, 40, 0), galleries, "conveyor galleries, posts, loading tower and gallery-2 end tower", False),
           ("SM_AGP006_Qinghe_OpsTower", (-75, -112, 0), ops_tower, "operations tower with glazed cab, antenna and beacon", False),
           ("SM_AGP006_Qinghe_Sheds", (-222, -45, 0), sheds, "two rows of stepped farm sheds west of the pad", False),
           ("SM_AGP006_Qinghe_ViaductWest", (int(round(((VW + VM) / 2)[0])), int(round(((VW + VM) / 2)[1])), 0), viaduct(0), "far anchor: viaduct over the river valley, west half with abutment", False),
           ("SM_AGP006_Qinghe_ViaductEast", (int(round(((VM + VE) / 2)[0])), int(round(((VM + VE) / 2)[1])), 0), viaduct(1), "viaduct east half with abutment where the far slope meets the deck", False),
           ("SM_AGP006_Qinghe_Revetment", (int(round(math.cos(RISE_AZ) * 302)), int(round(math.sin(RISE_AZ) * 302)), 0), revetment, "near anchor: stone revetment at the first terrace riser", False),
           ("SM_AGP006_Qinghe_Greenhouses", (int(round(math.cos(RISE_AZ) * 405)), int(round(math.sin(RISE_AZ) * 405)), 0), greenhouses, "mid anchor: six greenhouse halls on terrace 1 (single LOD: 216 triangles; a ridge-less LOD1 would drop a material slot)", False),
           ("SM_AGP006_Qinghe_WaterTower", (int(round(math.cos(math.radians(140)) * 700)), int(round(math.sin(math.radians(140)) * 700)), 0), water_tower, "mid / far anchor: water tower on terrace 2", True),
           ("SM_AGP006_Qinghe_River", (1050, 0, int(round(RIVER_Z))), river, "valley water surface (decoration)", False)]
PIECES += [("SM_AGP006_Qinghe_WindTurbine_%d" % k, (TURB[k][0], TURB[k][1], int(round(g(*TURB[k])))), turbine(k), "far anchor: ridge wind turbine %d" % k, True) for k in range(5)]
NEAR = {"SM_AGP006_Qinghe_Terrain_r%dc%d" % (a, b) for a in (2, 3) for b in (2, 3)} | {"SM_AGP006_Qinghe_" + n for n in ("GrainElevator", "Galleries", "OpsTower", "Sheds", "Revetment", "Greenhouses", "WaterTower")}
if PACK != "all": PIECES = [p for p in PIECES if (p[0] in NEAR) == (PACK in ("near", "near-r2"))]       # near-r2 = the near pieces with whole-grid terrain normals
print("PACK", PACK, len(PIECES), "pieces")
BUILT = {}
for pid, piv, fn, role, lod1 in PIECES:
    for L in ((0, 1) if lod1 else (0,)):
        P = Piece(pid, piv, L); fn(P); BUILT[(pid, L)] = P
for pid, piv, fn, role, lod1 in PIECES:
    if (pid, 1) in BUILT:
        t0, t1 = [sum(len(f) - 2 for f in BUILT[(pid, L)].F) for L in (0, 1)]
        if t1 > .75 * t0: del BUILT[(pid, 1)]
TERRAIN = [p[0] for p in PIECES if "_Terrain_" in p[0]]
def tris_of(P): V = np.asarray(P.V); F = P.F; return np.array([[V[f[0]], V[f[i]], V[f[i + 1]]] for f in F for i in range(1, len(f) - 1)])
print("BUILT", len(BUILT), "terrain tris", sum(len(BUILT[(t, 0)].F) for t in TERRAIN), "viaduct", VW.round(1).tolist(), VE.round(1).tolist())
# ---------------------------------------------------------------- coplanar check in float64 (all orientations, terrain included)
def clip_area(a, b):
    def area(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    s, c = ccw(list(a)), ccw(list(b))
    for i in range(3):
        p0, q0 = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q0[0] - p0[0]) * (p[1] - p0[1]) - (q0[1] - p0[1]) * (p[0] - p0[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp_, sr = side(p), side(r)
            if sr >= 0:
                if sp_ < 0: t = sp_ / (sp_ - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp_ >= 0: t = sp_ / (sp_ - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return area(s)
def coplanar(sets):
    T = np.concatenate([t for _, t in sets]); own = np.concatenate([[n] * len(t) for n, t in sets])
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A2 = np.linalg.norm(n, axis=1); ok = A2 > 1e-9; T, own, n = T[ok], own[ok], n[ok] / A2[ok, None]
    k = np.argmax(np.abs(n) > 1e-9, axis=1); sgn = np.sign(n[np.arange(len(n)), k]); nc = n * sgn[:, None]; d = (nc * T[:, 0]).sum(1)
    groups = collections.defaultdict(list); keys = np.column_stack([np.round(nc * 1e6), np.round(d * 1e5)]).astype(np.int64)
    for i, key in enumerate(map(tuple, keys)): groups[key].append(i)
    hits = []; pairs = 0
    for key, idx in groups.items():
        if len(idx) < 2: continue
        nn = nc[idx[0]]; u = nrm(np.cross(nn, X3 if abs(nn[0]) < .9 else Y3)); w = np.cross(nn, u)
        Q = np.einsum("tij,j->ti", T[idx], u), np.einsum("tij,j->ti", T[idx], w)
        bx0, bx1, by0, by1 = Q[0].min(1), Q[0].max(1), Q[1].min(1), Q[1].max(1); order = np.argsort(bx0)
        for x in range(len(order)):
            i = order[x]
            for y in range(x + 1, len(order)):
                j = order[y]
                if bx0[j] >= bx1[i]: break
                if by1[i] <= by0[j] or by1[j] <= by0[i]: continue
                pairs += 1; ar = clip_area(list(zip(Q[0][i], Q[1][i])), list(zip(Q[0][j], Q[1][j])))
                if ar > 1e-6: hits.append({"a": str(own[idx[i]]), "b": str(own[idx[j]]), "area_mm2": round(ar * 1e6, 3), "horizontal": bool(abs(nn[2]) > 1 - 1e-9), "planeNormal": [round(float(v), 6) for v in nn], "planeOffsetM": round(float(d[idx[i]]), 6)})
    return {"triangles": int(len(T)), "pairsClipped": pairs, "positiveAreaPairs": len(hits), "horizontalPairs": sum(h["horizontal"] for h in hits), "hits": hits[:40]}
def lodset(lod): return [(pid, tris_of(P)) for (pid, L), P in BUILT.items() if L == lod or (lod == 1 and L == 0 and (pid, 1) not in BUILT)]
COPL = {"LOD0": coplanar(lodset(0)), "LOD1": coplanar(lodset(1))}
print("COPLANAR", json.dumps({k: {kk: v[kk] for kk in ("triangles", "positiveAreaPairs", "horizontalPairs")} for k, v in COPL.items()}))
# ---------------------------------------------------------------- collision proposals (facilities), terrain = its own triangles
PROX, MAP = [], []
for pid, piv, fn, role, lod1 in PIECES:
    P0 = BUILT[(pid, 0)]; short = pid.replace("SM_AGP006_Qinghe_", "")
    if pid in TERRAIN:
        tri = len(P0.F); row = dict(id=short + "__surface", name=short + "__surface", partIds=[pid], elementId="terrain", shape="triangleSurface",
                                    source="obj/%s_LOD0.obj (the very triangles of the visible chunk)" % pid, triangles=tri, units="m", sourceFrame="surface005",
                                    ueHint="complex-as-simple collision on this chunk; seams share identical vertices with the neighbouring chunks")
        PROX.append(row); MAP.append({"part": pid, "elements": [{"id": "terrain", "collisionRole": "surface", "strategy": "visible-triangles", "collisionIds": [row["id"]],
                                                                  "boundsSiteM": [pt._r(np.asarray(P0.V).min(0), 3), pt._r(np.asarray(P0.V).max(0), 3)]}], "lodCoverage": {}})
        BUILT[(pid, "rows")] = ([], None, {}); continue
    rows = pt.derive(P0, "surface005"); hulls = pt.Hulls(rows); parts, PT = pt.check(P0, rows, hulls, "surface005", KEEP)
    for r in rows:
        el = r["partIds"][0]; r["elementId"] = el; r["partIds"] = [pid]; old = r["id"]; r["id"] = r["name"] = "%s__%s" % (short, old); PT[r["id"]] = PT.pop(old)
        if old in hulls.planes: hulls.planes[r["id"]] = hulls.planes.pop(old); hulls.tris[r["id"]] = hulls.tris.pop(old)
    for p in parts: p["collisionIds"] = ["%s__%s" % (short, c) for c in p["collisionIds"]]
    lodcov = {}
    for L in (0, 1):
        if (pid, L) not in BUILT: continue
        PL = BUILT[(pid, L)]; solid = [e for e in PL.E if e["role"] == "solid"]
        if not solid: continue
        S = pt.face_samples(np.asarray(PL.V), [PL.F[i] for e in solid for p in e["prims"] for i in range(p["f0"], p["f1"])], 2.0)
        dd = pt.outside_any(rows, hulls, S); lodcov["LOD%d" % L] = {"solidFaceSamples": int(len(S)), "outsideProxies": int((dd > 1e-3).sum()), "maxOutsideM": round(float(dd.max()), 4)}
    BUILT[(pid, "rows")] = (rows, hulls, PT); PROX += rows; MAP.append({"part": pid, "elements": parts, "lodCoverage": lodcov})
    print("PIECE", pid, {k: sum(len(f) - 2 for f in BUILT[(pid, k)].F) for k in (0, 1) if (pid, k) in BUILT}, "proxies", len(rows), lodcov,
          "keepout", sum(sum(p["keepoutTriangleHits"].values()) for p in parts), [r["id"] for r in rows if any(r.get("keepoutHits", {}).values())])
SOLID = [r for r in PROX if r["shape"] in ("box", "convex")]; GH = pt.Hulls(SOLID)
for mp in MAP:
    if mp["part"] in TERRAIN: continue
    P0 = BUILT[(mp["part"], 0)]; E = {e["id"]: e for e in P0.E}
    for el in mp["elements"]:
        if el["collisionRole"] != "decoration": continue
        pv_ = np.asarray(P0.V)[sorted({i for p in E[el["id"]]["prims"] for f in P0.F[p["f0"]:p["f1"]] for i in f})]
        if el["parent"] == "SM_AGP006_Qinghe_Terrain":                                    # water: height over the terrain under it
            el["maxProudOfSolidProxiesM"] = round(float(max(0.0, max(p[2] - g(p[0], p[1]) for p in pv_))), 3); el["proudMeasuredAgainst"] = "terrain surface under each water vertex"
        else: el["maxProudOfSolidProxiesM"] = round(float(pt.outside_any(SOLID, GH, pv_).max()), 3); el["proudMeasuredAgainst"] = "all proposals of this slice"
# ---------------------------------------------------------------- Blender objects, colours, UVs, FBX export, review OBJ
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def RZ(p): return (p[1], -p[0], p[2])
cols = {}
for c in ("LOD0", "LOD1", "Collision"):
    cols[c] = bpy.data.collections.new("AGP006C_" + c); scn.collection.children.link(cols[c])
ROWS = []
for pid, piv, fn, role, lod1 in PIECES:
    rows, hulls, PT = BUILT[(pid, "rows")]; slots0 = None; lods = []
    for L in (0, 1):
        if (pid, L) not in BUILT: continue
        P = BUILT[(pid, L)]; on = "%s_LOD%d" % (pid, L); W = np.asarray(P.V) - P.pivot
        keys = [k for k in ORDER if k in set(P.M)]
        if slots0 is None: slots0 = keys
        assert keys == slots0, (on, "LOD material slots differ", keys, slots0)
        me = bpy.data.meshes.new(on); me.from_pydata([tuple(v) for v in W], [], [list(f) for f in P.F])
        for k in keys: me.materials.append(MAT[k])
        me.polygons.foreach_set("material_index", [keys.index(k) for k in P.M]); me.polygons.foreach_set("use_smooth", [pid in TERRAIN] * len(P.F))
        Vw = np.asarray(P.V); FA = P.F
        if pid in TERRAIN:                                                                # UV0 = site XY / 10 m; vertex colour layer "Col"
            loops = np.array([i for f in FA for i in f]); uv = Vw[loops][:, :2] / 10.0
            ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", P.C.astype(np.float32).ravel())
        else:
            uvl = []
            for f in FA:
                Q = Vw[list(f)]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q))); k = int(np.argmax(np.abs(n))); a, b = [(1, 2), (0, 2), (0, 1)][k]; sg = 1 if n[k] >= 0 else -1
                uvl += [(sg * q[a] / 4.0, q[b] / 4.0) for q in Q]
            uv = np.array(uvl)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
        changed = me.validate(verbose=False); assert not changed, (on, "mesh.validate changed the mesh")
        ob = bpy.data.objects.new(on, me); ob.location = tuple(P.pivot); cols["LOD%d" % L].objects.link(ob); ob["sourceFrame"] = "surface005"; ob["pivotSiteM"] = list(P.pivot)
        ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
        if pid in TERRAIN and NORMALS == "global":                                         # MAIN-177: complete-neighbourhood normals, one value per seam vertex
            vx = np.empty(len(ex.vertices) * 3, np.float32); ex.vertex_normals.foreach_get("vector", vx); vx = vx.reshape(-1, 3)   # Blender's own normals of the EXPORTED
            GN = chunk_normals(P, np.stack([-vx[:, 1], vx[:, 0], vx[:, 2]], 1))           # (quarter-turned) mesh, as r1 wrote them; back to site axes (exact swap / sign)
            ex.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([GN[:, 1], -GN[:, 0], GN[:, 2]], 1).ravel()); ex.update()
            me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", GN.ravel()); me.update()   # free float3 normals: stored / exported bit-exact
            # (first far run used normals_split_custom_set: 16-bit corner encoding, ~0.05 deg between the corners of one vertex)
        tmp = bpy.data.objects.new(on + "__x", ex); scn.collection.objects.link(tmp); ob.name = on + "__src"; tmp.name = on
        for x in scn.objects: x.select_set(False)
        tmp.select_set(True); bpy.context.view_layer.objects.active = tmp; path = os.path.join(STAGE, "fbx", on + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                                 colors_type="LINEAR", add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
        np.save(os.path.join(WORK, "verts_%s.npy" % on), np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).astype(np.float64))
        bpy.data.objects.remove(tmp, do_unlink=True); ob.name = on
        objp = os.path.join(STAGE, "obj", on + ".obj")
        with open(objp, "w", encoding="utf-8") as f:                                       # indexed triangulated review OBJ (site metres, no further matrix)
            f.write("# %s - review mesh, port-local Blender metres (surface005), triangulated, no further matrix\n" % on)
            f.write("".join("v %.6f %.6f %.6f\n" % tuple(p) for p in Vw))
            f.write("".join("f %d %d %d\n" % (fa[0] + 1, fa[i] + 1, fa[i + 1] + 1) for fa in FA for i in range(1, len(fa) - 1)))
        if pid not in TERRAIN:                                                           # MAIN-176: exact element ownership per face / per OBJ triangle
            fe = [None] * len(FA)
            for e in P.E:
                for pr in e["prims"]:
                    for fi in range(pr["f0"], pr["f1"]): fe[fi] = e["id"]
            assert None not in fe, (on, "face without element")
            tstart = np.concatenate([[0], np.cumsum([len(f) - 2 for f in FA])]).astype(int); EL = {e["id"]: e for e in P.E}
            ELEM[on] = {"piece": pid, "lod": L, "faces": len(FA), "triangles": int(tstart[-1]), "faceElement": fe,
                        "elements": [{"id": e["id"], "role": e["role"], "strategy": e["how"], "reason": e["reason"], "parent": e["parent"],
                                      "faceRanges": [[pr["f0"], pr["f1"]] for pr in e["prims"]], "triangleRanges": [[int(tstart[pr["f0"]]), int(tstart[pr["f1"]])] for pr in e["prims"]]} for e in P.E]}
        U = np.stack([W[:, 1] * 100, W[:, 0] * 100, W[:, 2] * 100], 1); ntri = sum(len(f) - 2 for f in FA)
        lods.append({"lod": L, "fbxFile": "fbx/%s.fbx" % on, "fbxSha256": sha(path), "reviewObjFile": "obj/%s.obj" % on, "reviewObjSha256": sha(objp),
                     "triangleCount": int(ntri), "vertexCount": len(P.V), "materialSlots": [MATS[k][0] for k in keys],
                     "boundsSiteM": [Vw.min(0).round(4).tolist(), Vw.max(0).round(4).tolist()], "boundsLocalUeCm": [U.min(0).round(2).tolist(), U.max(0).round(2).tolist()]})
    pv = BUILT[(pid, 0)].pivot; Mx = [[1, 0, 0, float(pv[0])], [0, 1, 0, float(pv[1])], [0, 0, 1, float(pv[2])], [0, 0, 0, 1]]
    ROWS.append({"id": pid, "siteId": "agri_surface", "sourceFrame": "surface005", "function": role, "pivotSiteM": pv.tolist(), "pivotUeCm": [float(pv[1] * 100), float(pv[0] * 100), float(pv[2] * 100)],
                 "sourceToSiteMatrix": Mx, "sourceToSiteMatrixNote": "row-major, column vectors: editable .blend object-local metres -> site metres (pure translation by the pivot)",
                 "fbxConvention": "raw FBX vertices in metres; UE local cm = 100 * (x, -y, z) + pivotUeCm (ART-GP-005/005B/006 convention, UnitScaleFactor 100, model Lcl Rotation 0 0 180)",
                 "lods": lods, "materialSlots": [MATS[k][0] for k in slots0], "renderCollision": "NoCollision (no UCX, no auto convex)", "sockets": {},
                 **({"terrainGrid": {"lines": [int(EDGES[int(pid[-3])]), int(EDGES[int(pid[-3]) + 1]), int(EDGES[int(pid[-1])]), int(EDGES[int(pid[-1]) + 1])], "vertexColour": "Col (R rock, G field, B wet)"}} if pid in TERRAIN else {})})
    V_, F_ = [], []
    for r in rows:
        for t in PT[r["id"]]: b0 = len(V_); V_ += [tuple(p - pv) for p in t]; F_.append((b0, b0 + 1, b0 + 2))
    if V_:
        cm = bpy.data.meshes.new(pid + "_CollisionProposal"); cm.from_pydata(V_, [], F_); co_ = bpy.data.objects.new(pid + "_CollisionProposal", cm); co_.location = tuple(pv); cols["Collision"].objects.link(co_)
groups = [(r["id"], BUILT[(pid, "rows")][2][r["id"]]) for pid, *_ in PIECES if pid not in TERRAIN for r in BUILT[(pid, "rows")][0]]
prng = pt.write_obj_groups(os.path.join(STAGE, "data", "collision_proposals.obj"), groups, "ART-GP-006C collision proposals for the facilities (box / exact convex hull triangles), port-local Blender metres, full float64; terrain chunks collide with their own review OBJ triangles", full=True)
for r in PROX:
    if r["id"] in prng: r["triangleRangeInProposalsObj"] = prng[r["id"]]
json.dump(pt.public(PROX), open(os.path.join(STAGE, "data", "collision_proposals.json"), "w"), indent=1)
json.dump({"pieces": ROWS, "materials": SPEC, "collisionMap": MAP, "coplanarFloat64": COPL, "keepoutVolumes": {k: {"min": list(lo), "max": list(hi)} for k, (lo, hi) in KEEP.items()},
           "terrain": {"padZ": PAD_Z, "gridLines": int(NA), "spacing": "5 m inside +-650 m, each further line 3 % wider, to +-18 km", "chunkEdgesM": [float(AX[e]) for e in EDGES],
                       "terraces": "rise sector az 150 deg: +12 m riser r 302-306 (revetment at 301-302.2), +22 m r 560-590, +34 m r 830-865; quiet plateau slopes 2.5 / 4 / 6 m",
                       "valley": "drop sector az 5 deg: -95 m escarpment r 300-430, river channel -9 m at x = 1050 + 160 sin(y / 420)", "replaces": ["SM_AGP005_VistaGround", "SM_AGP005_VistaHills"],
                       "keeps": ["SM_AGP005_Floor", "PadMarkings", "CargoGuide", "WalkGuide", "Fence", "ServiceDesk", "VistaFarm"],
                       "normals": NORMALS, "normalsNote": {"chunk": "Blender smooth normals from the faces of each chunk alone (near r1 as delivered)",
                                                           "global": "free per-vertex normals (float3 attribute custom_normal, exported ByVertice) = Blender's smooth-normal rule (corner-angle-weighted face "
                                                                     "normals) over each vertex's COMPLETE neighbourhood in the whole 575 x 575 grid: chunk-interior vertices keep Blender's own value "
                                                                     "bit for bit; chunk-border vertices take the whole-grid value (float64 from the float32 positions, written float32), the same "
                                                                     "triple in both chunks of every seam (near / near, near / far, far / far)"}[NORMALS],
                       **({"seamVerticesPerChunk": dict(NSEAM)} if NSEAM else {})},
           "pack": PACK,
           "viaduct": {"westAbutmentSiteM": VW.round(2).tolist(), "eastAbutmentSiteM": VE.round(2).tolist(), "deckZ": DECK, "conceptEnds": [VA0.tolist(), VA1.tolist()]},
           "contract": {"path": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "revision": CT["revision"], "sha256": sha(CONTRACT)}},
          open(os.path.join(STAGE, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"note": "exact element ownership of every facility face and OBJ triangle (fan order of each polygon, as the review OBJ and the FBX polygons); terrain chunks are one 'surface' element each",
           "lods": ELEM}, open(os.path.join(STAGE, "data", "element-map.json"), "w", encoding="utf-8"), ensure_ascii=False)
if PACK == "far":                                                                         # the complete editable terrain: far chunks + the near chunks (exported in near-r2)
    tc = bpy.data.collections.new("AGP006C_TerrainComplete_36chunks"); scn.collection.children.link(tc)
    for o in cols["LOD0"].objects:
        if "_Terrain_" in o.name: tc.objects.link(o)
    for a in (2, 3):
        for b in (2, 3):
            P = Piece("SM_AGP006_Qinghe_Terrain_r%dc%d" % (a, b), (0, 0, 0), 0); terrain_tile(a, b)(P); nm = P.id + "_LOD0_editableOnly"
            me = bpy.data.meshes.new(nm); me.from_pydata([tuple(v) for v in np.asarray(P.V)], [], [list(f) for f in P.F]); me.materials.append(MAT["terrain"])
            me.polygons.foreach_set("use_smooth", [True] * len(P.F)); Vw = np.asarray(P.V); loops = np.array([i for f in P.F for i in f])
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", (Vw[loops][:, :2] / 10.0).astype(np.float32).ravel())
            me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", P.C.astype(np.float32).ravel())
            vn = np.empty(len(me.vertices) * 3, np.float32); me.vertex_normals.foreach_get("vector", vn)
            me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", chunk_normals(P, vn).ravel()); me.update()   # same rule as near-r2
            o = bpy.data.objects.new(nm, me); tc.objects.link(o); o["note"] = "near chunk rebuilt from the same generator for editing only (whole-grid normals as near-r2); staging-near-r2 holds its export"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STAGE, "source", "ART-GP-006C_qinghe.blend"), compress=True)
print("AGP006C_BUILD_OK", len(ROWS), "pieces", sum(len(r["lods"]) for r in ROWS), "fbx", len(PROX), "proposals")
