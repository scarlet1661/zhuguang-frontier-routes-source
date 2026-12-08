# ART-GP-006A (Claude, MAIN-169): 启明港城 (haven) near-zone PRODUCTION slice - berth groups, deck frame, berth-07 marker,
# crane deck, tank farm and repair cradle - per production-handoff.json (first engineering slice) on the frozen station165
# frame of contract.json revision 2. Outline, rows / columns, heights and positions are the accepted r1-r3 concept; the
# MAIN-168 review is answered inside that outline: the ~30 identical bays become three functional groups on three depth
# planes - A general berths flush with the original hangar (mouths y +-52), B maintenance berths recessed to +-46 with work
# platforms and gantries out to +-58, C heavy berths forward at +-56 with ribbed doors. Floating r3 details are attached
# (cradle link starts inside the wall, tank supports reach the bays, cradle lamps sit on the frame, freighter clamped).
# Every piece: own pivot (whole metres, site frame), LOD0 and (where it saves >= 25 %) LOD1 with the same pivot and the same
# named material slots, flat normals, box-projected UV0 (4 m per unit), NoCollision render mesh; per-element collision
# proposals (proxy_tools.py: exact boxes / convex hulls, one convex envelope per braced truss, door assemblies fitted);
# glow parts are decoration with a reason. Coplanar-safe construction (no two faces of the same plane overlap by > 1 mm2):
# stacked parts sink into their support, joints use different member widths, nothing abuts on a shared plane.
# Space: station165 Blender metres, X right, Y departure (+Y gate at 300 m), Z up, origin = ship reference point in the
# original hangar (never exported, never touched). FBX: mesh turned by the exact quarter-turn RZ, axis_forward -Y, up Z
# (ART-GP-005 / 005B convention): UE cm = 100 * (B.y, B.x, B.z) = contract blenderToUnrealCm.
# Usage: blender -b --factory-startup --python build_haven.py -- <staging dir> <work dir> <contract.json>
import bpy, sys, os, json, math, hashlib, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proxy_tools as pt
A_ = sys.argv[sys.argv.index("--") + 1:]; STAGE, WORK, CONTRACT = [os.path.abspath(p) for p in A_[:3]]
for d in ("fbx", "obj", "data", "source"): os.makedirs(os.path.join(STAGE, d), exist_ok=True)
os.makedirs(WORK, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene
CT = json.loads(open(CONTRACT, "rb").read().decode("utf-8-sig")); HAV = next(p for p in CT["places"] if p["id"] == "haven")
KEEP = {v["kind"]: (v["min"], v["max"]) for v in HAV["newSolidExclusionVolumesBlenderM"]}
KEEP["transit_+Y_0.7km"] = ((-32, 48, -10), (32, 700, 32)); KEEP["transit_-Y_0.7km"] = ((-32, -700, -10), (32, -48, 32))
# ---------------------------------------------------------------- materials: slot = UE material-instance name
MATS = {"hull": ("MI_AGP006_HullPanel", (.50, .51, .49), .55, 0.0, None, 0), "dark": ("MI_AGP006_StructureDark", (.06, .065, .07), .6, .3, None, 0),
        "door": ("MI_AGP006_BayDoor", (.33, .34, .33), .5, .1, None, 0), "amber": ("MI_AGP006_HazardAmber", (.80, .42, .10), .45, 0.0, None, 0),
        "rust": ("MI_AGP006_RustPaint", (.36, .20, .10), .65, 0.0, None, 0), "green": ("MI_AGP006_PaintGreen", (.16, .34, .12), .5, 0.0, None, 0),
        "win": ("MI_AGP006_WindowWarm", (.20, .18, .15), .4, 0.0, (1.0, .72, .42), 7.0), "red_l": ("MI_AGP006_LampClosedRed", (.30, .02, .02), .4, 0.0, (1.0, .10, .05), 6.0),
        "white_l": ("MI_AGP006_LampWork", (.50, .50, .50), .4, 0.0, (1.0, .95, .85), 25.0), "beacon": ("MI_AGP006_Beacon", (.30, .02, .02), .4, 0.0, (1.0, .08, .04), 40.0),
        "green_l": ("MI_AGP006_Berth07Green", (.05, .30, .10), .4, 0.0, (.25, 1.0, .45), 14.0)}
ORDER = list(MATS)
def srgb8(c): return [int(round(255 * ((12.92 * v) if v <= .0031308 else (1.055 * v ** (1 / 2.4) - .055)))) for v in c]
MAT = {}
for k, (slot, base, rough, metal, emit, es) in MATS.items():
    m = bpy.data.materials.new(slot); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    MAT[k] = m
SPEC = {MATS[k][0]: {"baseColorLinear": list(MATS[k][1]), "baseColorSRGB8": srgb8(MATS[k][1]), "roughness": MATS[k][2], "metallic": MATS[k][3],
                     **({"emissiveColorLinear": list(MATS[k][4]), "previewEmissionStrength": MATS[k][5], "emissive": "small lamp / glow surfaces only; Codex sets the in-engine intensity"} if MATS[k][4] else {}),
                     "textures": None} for k in ORDER}
# ---------------------------------------------------------------- float64 geometry
X3, Y3, Z3 = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
BOXF = {"-x": (0, 1, 3, 2), "+x": (4, 6, 7, 5), "-y": (0, 4, 5, 1), "+y": (2, 3, 7, 6), "-z": (0, 2, 6, 4), "+z": (1, 5, 7, 3)}
class Piece(pt.Tracked):
    def __init__(s, pid, pivot, lod): s.id, s.pivot, s.L = pid, np.array(pivot, float), lod; s.V, s.F, s.M = [], [], []; s.sockets = {}; s.track_init()
    def add(s, V, F, m, out):
        V = [np.asarray(p, float) for p in V]; b = len(s.V); s.V += V
        for f in F:
            Q = [V[i] for i in f]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q)))
            if n @ out(sum(Q) / len(Q)) < 0: f = tuple(f[::-1])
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
def sphere(P, c, r, seg, rings, m):
    c = np.asarray(c, float); V = [c + np.array((0, 0, -r))]
    for j in range(1, rings):
        ph = -math.pi / 2 + math.pi * j / rings
        V += [c + r * np.array((math.cos(ph) * math.cos(2 * math.pi * i / seg), math.cos(ph) * math.sin(2 * math.pi * i / seg), math.sin(ph))) for i in range(seg)]
    V.append(c + np.array((0, 0, r))); F = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rings - 2): F += [(1 + j * seg + i, 1 + j * seg + (i + 1) % seg, 1 + (j + 1) * seg + (i + 1) % seg, 1 + (j + 1) * seg + i) for i in range(seg)]
    t = len(V) - 1; F += [(1 + (rings - 2) * seg + i, 1 + (rings - 2) * seg + (i + 1) % seg, t) for i in range(seg)]
    P.begin("sphere"); P.add(V, F, m, lambda q: q - c); P.end()
def truss_x(P, x0, x1, yc, zc, s, rod, m, nbay):
    """Braced square truss along +X; chords / frames / diagonals have different widths (no shared face planes) and open ends
    (both ends sit inside collars). LOD1: chords + frames."""
    h = s / 2; cs = [(h, h), (-h, h), (-h, -h), (h, -h)]; xs = [x0 + (x1 - x0) * i / nbay for i in range(nbay + 1)]
    P.begin("truss", axes=(X3, Y3, Z3), s=s, rod=rod, bayLen=(x1 - x0) / nbay)
    for dy, dz in cs: beam(P, (x0, yc + dy, zc + dz), (x1, yc + dy, zc + dz), rod, m, caps=(False, False))
    for x in xs[1:-1]:                                                                   # frame members across Y 0.7 rod, across Z 0.64 rod: no shared +-x planes
        for j in range(4): (a0, b0), (a1, b1) = cs[j], cs[(j + 1) % 4]; beam(P, (x, yc + a0, zc + b0), (x, yc + a1, zc + b1), rod * (.7 if b0 == b1 else .64), m, caps=(False, False))
    if P.L == 0:
        for i in range(nbay):
            for j in range(4): (a0, b0), (a1, b1) = cs[j], cs[(j + 1) % 4]; beam(P, (xs[i], yc + a0, zc + b0), (xs[i + 1], yc + a1, zc + b1), rod * .55, m, caps=(False, False))
    P.end()
# ---------------------------------------------------------------- layout (r1-r3 concept outline)
UP, DN = [52, 88, 124, 160], [-44, -80, -116]; BW, BH = 29.0, 16.0
GROUP = {"A": {"cols": [0, 64], "bd": 52.0}, "B": {"cols": [128, 192], "bd": 46.0}, "C": {"cols": [256], "bd": 56.0}}
def bays_of(g):
    out = [(cx, cz) for cx in GROUP[g]["cols"] for cz in UP + DN if (cx, cz) != (0, -116)]
    return out + [(cx, 8) for cx in GROUP[g]["cols"] if cx in (192, 256)]
def ys(s, bd, d0, d1): return (bd + d0, bd + d1) if s > 0 else (-bd - d1, -bd - d0)
def bay(P, cx, cz, bd, heavy=False):
    L = P.L; tag = "x%03d_z%+04d" % (cx, cz)
    P.el("bay_" + tag); abox(P, (cx - BW, -bd, cz - BH), (cx + BW, bd, cz + BH), "hull")
    for s, st in ((1, "P"), (-1, "N")):
        P.el("bay_%s_door%s" % (tag, st), how="fit", axes=(X3, Y3, Z3))
        y0, y1 = ys(s, bd, -.05, .65)
        if L == 0:
            abox(P, (cx + .6, y0, cz - 12), (cx + 24, y1, cz + 8), "door"); abox(P, (cx - 24, y0, cz - 12), (cx - .6, y1, cz + 8), "door")
            a0, a1 = ys(s, bd, -.05, .8); abox(P, (cx - .3, a0, cz - 12), (cx + .3, a1, cz + 8), "dark")                     # centre seam
        else:
            abox(P, (cx - 24, y0, cz - 12), (cx + 24, y1, cz + 8), "door")
            a0, a1 = ys(s, bd, .3, .8); abox(P, (cx - .3, a0, cz - 11.9), (cx + .3, a1, cz + 7.9), "dark")                 # seam sunk into the panel
        b0, b1 = ys(s, bd, .35, .75); abox(P, (cx - 23.8, b0, cz - 11.8), (cx + 23.8, b1, cz - 9.8), "amber")                # hazard band at the door foot
        if heavy and L == 0:                                                                                               # heavy-cargo doors: three ribs per leaf
            r0, r1 = ys(s, bd, .6, .95)
            for zc in (-7, -2, 3): abox(P, (cx + 1.0, r0, cz + zc - .3), (cx + 23.6, r1, cz + zc + .3), "dark"); abox(P, (cx - 23.6, r0, cz + zc - .3), (cx - 1.0, r1, cz + zc + .3), "dark")
        P.el("bay_%s_lamp%s" % (tag, st), "decoration", reason="red 'closed' lamp lens on the bay wall (glow; the bay is decorative and never a service point)", parent="bay_" + tag)
        l0, l1 = ys(s, bd, -.05, .45); abox(P, (cx + 24.2, l0, cz + 11.2), (cx + 25.8, l1, cz + 12.8), "red_l")
        if L == 0:
            P.el("bay_%s_plate%s" % (tag, st), "decoration", reason="blank bay-number plate on the wall face (lettering surface; no baked digits)", parent="bay_" + tag)
            p0, p1 = ys(s, bd, -.05, .5); abox(P, (cx - 28, p0, cz + 11.8), (cx - 24.2, p1, cz + 14.2), "amber")
def beacons(P, pts):
    P.el("beacons")
    for p in pts: sphere(P, p, 2.2, 12 if P.L == 0 else 6, 6 if P.L == 0 else 3, "beacon")
def group_A(P):
    for cx, cz in bays_of("A"): bay(P, cx, cz, GROUP["A"]["bd"])
    beacons(P, [(-29, s * 52, z) for s in (-1, 1) for z in (176, -96)])
def group_C(P):
    for cx, cz in bays_of("C"): bay(P, cx, cz, GROUP["C"]["bd"], heavy=True)
    beacons(P, [(285, s * 56, z) for s in (-1, 1) for z in (176, -132)])
def group_B(P):
    bd = GROUP["B"]["bd"]
    for cx, cz in bays_of("B"): bay(P, cx, cz, bd)
    levels = [(cz, 99.2, 220.8) for cz in UP + DN] + [(8, 163.2, 220.8)]              # ends 0.2 m inside the bay side planes (no shared face plane)
    for cz, x0, x1 in levels:
        for s, st in ((1, "P"), (-1, "N")):
            tag = "z%+04d_%s" % (cz, st); sg = 1 if s > 0 else -1
            P.el("platform_" + tag)                                                      # work platform out to |y| 58, 0.3 m above the bay sill
            y0, y1 = (45.6, 58.0) if s > 0 else (-58.0, -45.6); abox(P, (x0, y0, cz - 17.5), (x1, y1, cz - 15.7), "dark")
            if P.L == 0: e0, e1 = (57.6, 58.2) if s > 0 else (-58.2, -57.6); abox(P, (x0 + .3, e0, cz - 16.0), (x1 - .3, e1, cz - 15.5), "amber")
            P.el("gantry_" + tag)                                                        # two posts + rail; trolley, cable, hook on LOD0
            for px in (x0 + 1.5, x1 - 1.5): beam(P, (px, sg * 56.5, cz - 16.2), (px, sg * 56.5, cz + 13), 1.6, "amber")
            beam(P, (x0 + .5, sg * 56.5, cz + 13), (x1 - .5, sg * 56.5, cz + 13), 1.8, "amber")
            hx = x0 + .3 * (x1 - x0)
            if P.L == 0:
                abox(P, (hx - 2, sg * 56.5 - 1, cz + 10.6), (hx + 2, sg * 56.5 + 1, cz + 12.3), "dark")
                beam(P, (hx, sg * 56.5, cz + 11), (hx, sg * 56.5, cz + 2), .3, "dark")
                abox(P, (hx - .8, sg * 56.5 - .6, cz + .8), (hx + .8, sg * 56.5 + .6, cz + 2.4), "amber")
            P.el("worklamps_" + tag, "decoration", reason="work-lamp lenses hanging under the gantry rail (glow)", parent="gantry_" + tag)
            for lx in (x0 + .15 * (x1 - x0), x0 + .85 * (x1 - x0)): abox(P, (lx - .45, sg * 56.5 - .4, cz + 11.7), (lx + .45, sg * 56.5 + .4, cz + 12.25), "white_l")
def deck_frame(P):
    P.el("deck_slabs")
    for cz in (34, 70, 106, 142, -26, -62, -98): abox(P, (-34, -48, cz - .8), (290, 48, cz + .8), "dark")
    P.el("pylons")
    for cx in (-32, 32, 96, 160, 224, 288):
        for sy in (-40, 40): abox(P, (cx - 2.2, sy - 2.2, 34), (cx + 2.2, sy + 2.2, 180), "dark"); abox(P, (cx - 2.2, sy - 2.2, -140), (cx + 2.2, sy + 2.2, -26), "dark")
def berth07(P):
    for s, st in ((1, "P"), (-1, "N")):
        P.el("board_" + st)                                                              # solid mounting board; digits / state are runtime-drawn
        y0, y1 = (51.8, 52.6) if s > 0 else (-52.6, -51.8); abox(P, (-9, y0, 36.1), (9, y1, 38.9), "green_l")
        P.sockets["SOCKET_Berth07Board_%sY" % ("Pos" if s > 0 else "Neg")] = {"siteM": (0.0, s * 52.62, 37.5), "facingSite": (0.0, float(s), 0.0)}
        P.el("guides_" + st, "decoration", reason="green guide light bars under the slab edges (glow); the slabs above carry the collision", parent="SM_AGP006_Haven_DeckFrame/deck_slabs")
        g0, g1 = (47.9, 48.5) if s > 0 else (-48.5, -47.9)
        abox(P, (-30, g0, 32.95), (30, g1, 33.45), "green_l"); abox(P, (-30, g0, -25.45), (30, g1, -24.95), "green_l")
def crane_deck(P):
    P.el("deck"); abox(P, (-37, -56, 178), (293, 56, 184), "hull")
    P.el("containers")                                                                   # 12.19 x 2.44 x 2.59 m containers, 4 abreast, 2-6 high
    pal = ["amber", "hull", "rust", "green"]
    for i in range(10):
        for j in range(3):
            n = 2 * (1 + (i + j) % 3); bx, byc = 20 + i * 24, -30 + j * 30
            for k in range(4):
                yc = byc + (k - 1.5) * 2.5; top = 183.9 + (n - 1) * 2.69 + 2.59
                P.begin("box", c=(bx, yc, (183.9 + top) / 2), axes=(X3, Y3, Z3), h=(6.095, 1.22, (top - 183.9) / 2))
                if P.L == 0:
                    for l in range(n): abox(P, (bx - 6.095, yc - 1.22, 183.9 + l * 2.69), (bx + 6.095, yc + 1.22, 183.9 + l * 2.69 + 2.59), pal[(i * 3 + j * 5 + k + l) % 4], omit=("-z",) if l == 0 else ())
                else: abox(P, (bx - 6.095, yc - 1.22, 183.9), (bx + 6.095, yc + 1.22, top), pal[(i * 3 + j * 5 + k) % 4], omit=("-z",))
                P.end()
    P.el("gantry_cranes")
    for cx in (60, 200):
        for sx in (-30, 30):
            for sy in (-50, 50): beam(P, (cx + sx, sy, 183.5), (cx + sx, sy, 214), 2.0, "amber")
            beam(P, (cx + sx, -51.2, 214), (cx + sx, 51.2, 214), 2.4, "amber")
        beam(P, (cx - 30, 0, 214), (cx + 30, 0, 214), 2.0, "amber")
        abox(P, (cx - 3, -2.5, 210.5), (cx + 3, 2.5, 213.5), "dark")                   # trolley under the cross beam
def tank_farm(P):
    P.el("tanks")
    for i in range(7): sphere(P, (40 + i * 34, (i % 2) * 30 - 15, -162 - (i % 3) * 8), 14, 24 if P.L == 0 else 12, 12 if P.L == 0 else 6, "hull")
    P.el("tank_supports")                                                                # r3 supports stopped 2 m under the bays: now reach into them
    for i in range(7):
        x, y, zc = 40 + i * 34, (i % 2) * 30 - 15, -162 - (i % 3) * 8; beam(P, (x, y, zc + 10), (x, y, -131), 3.0, "dark")
def repair_cradle(P):
    C = np.array((380.0, -30.0, 40.0)); L = P.L
    P.el("freighter"); abox(P, C - (16, 46, 11), C + (16, 46, 11), "rust")
    abox(P, C + (-7, 28, 10.5), C + (7, 38, 16), "hull")                                 # bridge
    for k, (y0, y1, mk) in enumerate(((-40, -22, "amber"), (-20, -2, "green"), (0, 18, "hull"))): abox(P, C + (-12, y0, 10.4), C + (12, y1, 16.5), mk)
    for ex in (-9, 0, 9): prism(P, C + (ex, -45, 0), -Y3, X3, 4.2, 0, 7, 16 if L == 0 else 8, "dark", caps=(False, True))
    P.el("freighter_windows", "decoration", reason="lit bridge window strip (glow surface)", parent="freighter")
    abox(P, C + (-6, 37.9, 13.5), C + (6, 38.3, 14.6), "win")
    P.el("cradle_frame")
    for sx in (-24, 24):
        for sy in (-40, 0, 40): beam(P, C + (sx, sy, -26), C + (sx, sy, 26), 2.0, "dark")
        for sz in (-26, 26): beam(P, C + (sx, -41.2, sz), C + (sx, 41.2, sz), 2.4, "dark")
    for sy in (-40, 0, 40): beam(P, C + (-24, sy, 26), C + (24, sy, 26), 1.6, "dark")
    P.el("clamp_arms")                                                                   # r3 freighter floated inside the frame
    for sx in (-1, 1):
        for sy in (-40, 0, 40): beam(P, C + (sx * 24, sy, 0), C + (sx * 15.5, sy, 0), 1.4, "dark")
    P.el("lamps")                                                                        # lamp heads on the -Y cross beam (r3: 6 m off the frame)
    for k in range(4): sphere(P, C + (-24 + 16 * k, -41.8, 26), 1.4, 8 if L == 0 else 4, 4 if L == 0 else 2, "white_l")
    P.el("link_collars"); abox(P, (281, -35, 35), (287, -25, 45), "dark"); abox(P, (354, -35, 35), (358, -25, 45), "dark")
    P.el("link_truss", how="fit"); truss_x(P, 283, 356, -30, 40, 8, .9, "dark", 8)       # starts inside the heavy-berth wall (r3 began in mid-air at x 300)
PIECES = [("SM_AGP006_Haven_BerthGroupA", (32, 0, 0), group_A, "general berths around berth 07 (decorative, closed); mouths flush with the original hangar at y +-52", True),
          ("SM_AGP006_Haven_BerthGroupB", (160, 0, 0), group_B, "maintenance berths, mouths recessed to y +-46, work platforms with gantries out to y +-58", True),
          ("SM_AGP006_Haven_BerthGroupC", (256, 0, 0), group_C, "heavy-cargo berths, mouths forward at y +-56, ribbed doors", True),
          ("SM_AGP006_Haven_DeckFrame", (128, 0, 0), deck_frame, "deck slabs between the berth rows and the wall pylons", False),
          ("SM_AGP006_Haven_Berth07Marker", (0, 0, 0), berth07, "berth 07 mounting boards (runtime digits) and guide light bars over the ORIGINAL hangar mouths", False),
          ("SM_AGP006_Haven_CraneDeck", (128, 0, 184), crane_deck, "top container deck with stacks and two gantry cranes", True),
          ("SM_AGP006_Haven_TankFarm", (142, 0, -150), tank_farm, "spherical tanks under the wall on supports", True),
          ("SM_AGP006_Haven_RepairCradle", (380, -30, 40), repair_cradle, "repair cradle with a clamped freighter, linked to the heavy-berth wall", True)]
# ---------------------------------------------------------------- build all pieces / LODs
BUILT = {}
for pid, piv, fn, role, lod1 in PIECES:
    for L in ((0, 1) if lod1 else (0,)):
        P = Piece(pid, piv, L); fn(P); BUILT[(pid, L)] = P
for pid, piv, fn, role, lod1 in PIECES:                                                 # LOD1 only where it saves >= 25 % triangles
    if (pid, 1) in BUILT:
        t0, t1 = [sum(len(f) - 2 for f in BUILT[(pid, L)].F) for L in (0, 1)]
        if t1 > .75 * t0: del BUILT[(pid, 1)]
def tris_of(P): V = np.asarray(P.V); return np.array([[V[f[0]], V[f[i]], V[f[i + 1]]] for f in P.F for i in range(1, len(f) - 1)])
# ---------------------------------------------------------------- coplanar check in float64 (all orientations; horizontal = Codex criterion)
def clip_area(a, b):
    def area(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    s, c = ccw(list(a)), ccw(list(b))
    for i in range(3):
        p0, q0 = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q0[0] - p0[0]) * (p[1] - p0[1]) - (q0[1] - p0[1]) * (p[0] - p0[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
            if sr >= 0:
                if sp < 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return area(s)
def coplanar(lod):
    T, own = [], []
    for (pid, L), P in BUILT.items():
        if L != lod and not (lod == 1 and (pid, 1) not in BUILT and L == 0): continue
        t = tris_of(P); T.append(t); own += [pid] * len(t)
    T = np.concatenate(T); own = np.array(own); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A2 = np.linalg.norm(n, axis=1); ok = A2 > 1e-9
    T, own, n = T[ok], own[ok], n[ok] / A2[ok, None]
    k = np.argmax(np.abs(n) > 1e-9, axis=1); sgn = np.sign(n[np.arange(len(n)), k]); nc = n * sgn[:, None]; d = (nc * T[:, 0]).sum(1)
    groups = collections.defaultdict(list); keys = np.column_stack([np.round(nc * 1e6), np.round(d * 1e5)]).astype(np.int64)
    for i, key in enumerate(map(tuple, keys)): groups[key].append(i)
    hits = []; pairs = 0
    for key, idx in groups.items():
        if len(idx) < 2: continue
        nn = nc[idx[0]]; u = nrm(np.cross(nn, X3 if abs(nn[0]) < .9 else Y3)); w = np.cross(nn, u)
        Q = [[(p @ u, p @ w) for p in T[i]] for i in idx]; bb = [(min(q[0] for q in t), max(q[0] for q in t), min(q[1] for q in t), max(q[1] for q in t)) for t in Q]
        order = np.argsort([b[0] for b in bb])
        for x in range(len(order)):
            i = order[x]
            for y in range(x + 1, len(order)):
                j = order[y]
                if bb[j][0] >= bb[i][1]: break
                if bb[i][3] <= bb[j][2] or bb[j][3] <= bb[i][2]: continue
                pairs += 1; ar = clip_area(Q[i], Q[j])
                if ar > 1e-6: hits.append({"a": str(own[idx[i]]), "b": str(own[idx[j]]), "area_mm2": round(ar * 1e6, 3), "horizontal": bool(abs(nn[2]) > 1 - 1e-9),
                                           "planeNormal": [round(float(v), 6) for v in nn], "planeOffsetM": round(float(d[idx[i]]), 6), "triA": T[idx[i]].round(4).tolist()})
    return {"triangles": int(len(T)), "pairsClipped": pairs, "positiveAreaPairs": len(hits), "horizontalPairs": sum(h["horizontal"] for h in hits), "hits": hits[:40]}
COPL = {"LOD0": coplanar(0), "LOD1": coplanar(1)}
print("COPLANAR", json.dumps({k: {kk: v[kk] for kk in ("triangles", "positiveAreaPairs", "horizontalPairs")} for k, v in COPL.items()}))
# ---------------------------------------------------------------- collision proposals per piece (from LOD0), coverage of every LOD
PROX, MAP = [], []
for pid, piv, fn, role, lod1 in PIECES:
    P0 = BUILT[(pid, 0)]; rows = pt.derive(P0, "station165"); hulls = pt.Hulls(rows); parts, PT = pt.check(P0, rows, hulls, "station165", KEEP)
    short = pid.replace("SM_AGP006_Haven_", "")
    for r in rows:
        el = r["partIds"][0]; r["elementId"] = el; r["partIds"] = [pid]; old = r["id"]; r["id"] = r["name"] = "%s__%s" % (short, old); PT[r["id"]] = PT.pop(old)
        if old in hulls.planes: hulls.planes[r["id"]] = hulls.planes.pop(old); hulls.tris[r["id"]] = hulls.tris.pop(old)
    for p in parts: p["collisionIds"] = ["%s__%s" % (short, c) for c in p["collisionIds"]]
    lodcov = {}
    for L in (0, 1):
        if (pid, L) not in BUILT: continue
        PL = BUILT[(pid, L)]; solid = [e for e in PL.E if e["role"] == "solid"]
        S = pt.face_samples(np.asarray(PL.V), [PL.F[i] for e in solid for p in e["prims"] for i in range(p["f0"], p["f1"])], 2.0)
        dd = pt.outside_any(rows, hulls, S); lodcov["LOD%d" % L] = {"solidFaceSamples": int(len(S)), "outsideProxies": int((dd > 1e-3).sum()), "maxOutsideM": round(float(dd.max()), 4)}
    BUILT[(pid, "rows")] = (rows, hulls, PT); PROX += rows
    MAP.append({"part": pid, "elements": parts, "lodCoverage": lodcov})
    print("PIECE", pid, {k: len(BUILT[(pid, k)].F) for k in (0, 1) if (pid, k) in BUILT}, "proxies", len(rows), lodcov,
          "keepout", sum(sum(p["keepoutTriangleHits"].values()) for p in parts), [r["id"] for r in rows if any(r["keepoutHits"].values())])
GH = pt.Hulls(PROX)                                                                     # decoration proud distance against ALL pieces' proposals
for mp in MAP:
    P0 = BUILT[(mp["part"], 0)]; E = {e["id"]: e for e in P0.E}
    for el in mp["elements"]:
        if el["collisionRole"] != "decoration": continue
        pv_ = np.asarray(P0.V)[sorted({i for p in E[el["id"]]["prims"] for f in P0.F[p["f0"]:p["f1"]] for i in f})]
        el["maxProudOfSolidProxiesM"] = round(float(pt.outside_any(PROX, GH, pv_).max()), 3); el["proudMeasuredAgainst"] = "all proposals of this slice"
# ---------------------------------------------------------------- Blender objects, UVs, FBX export, review OBJ
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def RZ(p): return (p[1], -p[0], p[2])                    # exact -90 deg about Z (a float32 rotation matrix leaks 1-ulp jitter, MAIN-161)
cols = {}
for c in ("LOD0", "LOD1", "Collision", "Sockets"):
    cols[c] = bpy.data.collections.new("AGP006A_" + c); scn.collection.children.link(cols[c])
ROWS, OBJ = [], {}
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
        me.polygons.foreach_set("material_index", [keys.index(k) for k in P.M]); me.polygons.foreach_set("use_smooth", [False] * len(P.F))
        Vw = np.asarray(P.V); uvs = []                                                   # UV0: box projection in site metres, 4 m per unit
        for f in P.F:
            Q = Vw[list(f)]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q))); k = int(np.argmax(np.abs(n))); a, b = [(1, 2), (0, 2), (0, 1)][k]; sg = 1 if n[k] >= 0 else -1
            uvs += [(sg * q[a] / 4.0, q[b] / 4.0) for q in Q]
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for p in uvs for c in p])
        changed = me.validate(verbose=False); assert not changed, (on, "mesh.validate changed the mesh")
        ob = bpy.data.objects.new(on, me); ob.location = tuple(P.pivot); cols["LOD%d" % L].objects.link(ob); ob["sourceFrame"] = "station165"; ob["pivotSiteM"] = list(P.pivot); OBJ[on] = ob
        # export: exact quarter-turn copy at the origin + sockets
        ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
        tmp = bpy.data.objects.new(on + "__x", ex); scn.collection.objects.link(tmp); kids = []
        for sn, sk in P.sockets.items():                                                  # MAIN-172: socket local +X = facing (outward normal of the
            fr = RZ(sk["facingSite"]); yaw = math.atan2(fr[1], fr[0])                    # visible board side), +Z = up; NegY side is yawed 180 deg
            e = bpy.data.objects.new(sn, None); e.empty_display_size = .5; scn.collection.objects.link(e); e.parent = tmp; e.location = RZ(np.asarray(sk["siteM"]) - P.pivot)
            e.rotation_euler = (0.0, 0.0, yaw); kids.append(e); sk["fbxLocalYawDeg"] = round(math.degrees(yaw), 6)
            if L == 0:
                e2 = bpy.data.objects.new(sn, None); e2.empty_display_size = 1.0; cols["Sockets"].objects.link(e2); e2.location = sk["siteM"]
                e2.rotation_euler = (0.0, 0.0, math.atan2(sk["facingSite"][1], sk["facingSite"][0]))
        ob.name = on + "__src"; tmp.name = on
        for x in scn.objects: x.select_set(False)
        tmp.select_set(True)
        for k in kids: k.select_set(True)
        bpy.context.view_layer.objects.active = tmp; path = os.path.join(STAGE, "fbx", on + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                                 add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
        np.save(os.path.join(WORK, "verts_%s.npy" % on), np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).astype(np.float64))
        for k in kids: bpy.data.objects.remove(k, do_unlink=True)
        bpy.data.objects.remove(tmp, do_unlink=True); ob.name = on
        T = tris_of(P); objp = os.path.join(STAGE, "obj", on + ".obj")
        with open(objp, "w", encoding="utf-8") as f:
            f.write("# %s - review mesh, site-local Blender metres (station165), explicit triangles, no further matrix\n" % on)
            f.write("".join("v %.6f %.6f %.6f\n" % tuple(p) for t in T for p in t)); f.write("".join("f %d %d %d\n" % (3 * i + 1, 3 * i + 2, 3 * i + 3) for i in range(len(T))))
        U = np.stack([W[:, 1] * 100, W[:, 0] * 100, W[:, 2] * 100], 1)
        lods.append({"lod": L, "fbxFile": "fbx/%s.fbx" % on, "fbxSha256": sha(path), "reviewObjFile": "obj/%s.obj" % on, "reviewObjSha256": sha(objp),
                     "triangleCount": int(len(T)), "vertexCount": len(P.V), "materialSlots": [MATS[k][0] for k in keys],
                     "boundsSiteM": [np.asarray(P.V).min(0).round(4).tolist(), np.asarray(P.V).max(0).round(4).tolist()],
                     "boundsLocalUeCm": [U.min(0).round(2).tolist(), U.max(0).round(2).tolist()]})
    pv = BUILT[(pid, 0)].pivot; Mx = [[1, 0, 0, float(pv[0])], [0, 1, 0, float(pv[1])], [0, 0, 1, float(pv[2])], [0, 0, 0, 1]]
    ROWS.append({"id": pid, "siteId": "haven", "sourceFrame": "station165", "function": role, "pivotSiteM": pv.tolist(), "pivotUeCm": [float(pv[1] * 100), float(pv[0] * 100), float(pv[2] * 100)],
                 "sourceToSiteMatrix": Mx, "sourceToSiteMatrixNote": "row-major, column vectors: editable .blend object-local metres -> site metres (pure translation by the pivot; no rotation / scale)",
                 "fbxConvention": "raw FBX vertices in metres; UE local cm = 100 * (x, -y, z) + pivotUeCm (ART-GP-005/005B convention, UnitScaleFactor 100, model Lcl Rotation 0 0 180)",
                 "lods": lods, "materialSlots": [MATS[k][0] for k in slots0], "renderCollision": "NoCollision (no UCX, no auto convex)",
                 "sockets": {sn: {"siteM": list(sk["siteM"]), "facingSite": list(sk["facingSite"]), "ueLocalCm": [round((sk["siteM"][1] - pv[1]) * 100, 2), round((sk["siteM"][0] - pv[0]) * 100, 2), round((sk["siteM"][2] - pv[2]) * 100, 2)],
                                   "facingUe": [sk["facingSite"][1], sk["facingSite"][0], sk["facingSite"][2]], "fbxLocalRotationDeg": [0.0, 0.0, sk.get("fbxLocalYawDeg", 0.0)],
                                   "axes": "socket +X = facing (outward normal of the visible board side), +Z = up, +Y = Z x X (right-handed before the UE import flip)",
                                   "use": "runtime berth number / state text, depth-tested, drawn by engineering"} for sn, sk in BUILT[(pid, 0)].sockets.items()}})
    # proposals as visible meshes (source .blend)
    V, F = [], []
    for r in rows:
        for t in PT[r["id"]]: b0 = len(V); V += [tuple(p - pv) for p in t]; F.append((b0, b0 + 1, b0 + 2))
    cm = bpy.data.meshes.new(pid + "_CollisionProposal"); cm.from_pydata(V, [], F); co_ = bpy.data.objects.new(pid + "_CollisionProposal", cm); co_.location = tuple(pv); cols["Collision"].objects.link(co_)
# proposals OBJ (site metres) + Codex-format JSON
groups = [(r["id"], PT_) for pid, *_ in PIECES for r, PT_ in [(r, BUILT[(pid, "rows")][2][r["id"]]) for r in BUILT[(pid, "rows")][0]]]
prng = pt.write_obj_groups(os.path.join(STAGE, "data", "collision_proposals.obj"), groups, "ART-GP-006A collision proposals (box / exact convex hull triangles), site-local Blender metres, full float64, one 'o' group per proposal", full=True)
for r in PROX: r["triangleRangeInProposalsObj"] = prng[r["id"]]
json.dump(pt.public(PROX), open(os.path.join(STAGE, "data", "collision_proposals.json"), "w"), indent=1)
json.dump({"pieces": ROWS, "materials": SPEC, "collisionMap": MAP, "coplanarFloat64": COPL, "keepoutVolumes": {k: {"min": list(lo), "max": list(hi)} for k, (lo, hi) in KEEP.items()},
           "contract": {"path": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "revision": CT["revision"], "sha256": sha(CONTRACT)}},
          open(os.path.join(STAGE, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STAGE, "source", "ART-GP-006A_haven_near.blend"), compress=True)
print("AGP006A_BUILD_OK", len(ROWS), "pieces", sum(len(r["lods"]) for r in ROWS), "fbx", len(PROX), "proposals")
