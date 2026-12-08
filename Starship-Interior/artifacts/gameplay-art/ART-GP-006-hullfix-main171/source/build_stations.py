# ART-GP-006 r4 (Claude, MAIN-169): the r3 station massing concepts (启明港城 / 远望 / 麦穗) with UNCHANGED geometry, now every
# primitive belongs to a named element with a collision role (solid / decoration) and a proxy strategy (proxy_tools.py).
# Replaces r3's padded group boxes, five of which entered the protected original assembly (relay service_trusses /
# hangar_link / berth_sign, meadow hangar_link / berth_sign) and some of which left mesh uncovered (启明 lower pylons):
#   - every box / beam / panel gets its own exact OBB, cylinders / spheres their own convex hull, no padding
#   - each truss is one convex envelope along its own axis (the two relay service trusses are separate); the K-01 frontal
#     section cannot pass any braced panel (checked per truss), so the envelope removes no reachable space
#   - ring tubes are convex sectors (ring hole open); dishes use their own triangles as collision (bowl open, no air)
#   - the berth signs are per side: two posts, a cross bar and the sign board each have their own box
#   - glow strips, lamp lenses and number plates are decoration with a reason; their proud distance is measured
# Station-local Blender metres = contract station165 frame: X right, Y departure (+Y gate at 300 m), Z up, origin = ship
# reference point in the original hangar. Concept geometry only: not a production asset; nothing exported to Unreal.
# Usage: blender -b current-world.blend --python build_stations.py -- <out dir> <contract.json>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proxy_tools as pt
A_ = sys.argv[sys.argv.index("--") + 1:]; OUT = A_[0]; os.makedirs(OUT, exist_ok=True)
CONTRACT = json.loads(open(A_[1], "rb").read().decode("utf-8-sig"))
ORIG = {"haven": Vector((0, 0, 0)), "relay": Vector((0, 6000, 0)), "meadow": Vector((-4800, 3000, 0))}
def mat(name, base, rough=.55, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m
M = {"hull": mat("C_Hull", (.56, .57, .55)), "dark": mat("C_Dark", (.07, .075, .08), .6), "solar": mat("C_Solar", (.015, .025, .07), .22, .3),
     "rad": mat("C_Radiator", (.86, .87, .85), .35), "win": mat("C_Window", (.2, .18, .15), .4, 0, (1.0, .72, .42), 7.0),
     "amber": mat("C_Amber", (.8, .42, .1), .45), "red": mat("C_RedBand", (.62, .07, .05), .5), "green": mat("C_Green", (.22, .45, .16), .5),
     "glass": mat("C_FarmGlass", (.05, .08, .05), .15, 0, (.62, .9, .38), 2.2), "mirror": mat("C_Mirror", (.92, .92, .9), .04, 1.0),
     "beacon": mat("C_Beacon", (.3, .02, .02), .4, 0, (1.0, .08, .04), 40.0), "white_l": mat("C_Lamp", (.5, .5, .5), .4, 0, (1, .95, .85), 25.0),
     "rust": mat("C_Rust", (.36, .2, .1), .6), "door": mat("C_BayDoor", (.40, .41, .40), .5),
     "red_l": mat("C_ClosedLamp", (.3, .02, .02), .4, 0, (1.0, .1, .05), 6.0), "green_l": mat("C_Berth07", (.05, .3, .1), .4, 0, (.25, 1.0, .45), 14.0)}
class Part(pt.Tracked):
    def __init__(self): self.V, self.F, self.Mt = [], [], []; self.track_init()
    def add(self, V, F, m):
        b = len(self.V); self.V += [tuple(x) for x in V]; self.F += [tuple(i + b for i in f) for f in F]; self.Mt += [m] * len(F)
    def obj(self, name, coll):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); keys = sorted(set(self.Mt), key=list(M).index)
        for k in keys: me.materials.append(M[k])
        me.polygons.foreach_set("material_index", [keys.index(k) for k in self.Mt])
        for p in me.polygons: p.use_smooth = False
        ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob
def T3(v): return tuple(float(x) for x in v)
def frame(axis):
    ax = Vector(axis).normalized(); u = ax.orthogonal().normalized(); return ax, u, ax.cross(u)
def cyl(P, c, axis, r, h0, h1, m, seg=32, cap=True):
    P.begin("cyl"); ax, u, w = frame(axis); c = Vector(c)
    r0 = [c + ax * h0 + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]; r1 = [p + ax * (h1 - h0) for p in r0]
    F = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    if cap: F += [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    P.add(r0 + r1, F, m); P.end()
def torus(P, c, axis, R, r, m, seg=96, sseg=12):
    ax, u, w = frame(axis); c = Vector(c); P.begin("torus", c=T3(c), axis=T3(ax), e1=T3(u), R=R, r=r); V = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; d = u * math.cos(a) + w * math.sin(a)
        for j in range(sseg): b = 2 * math.pi * j / sseg; V.append(c + d * (R + r * math.cos(b)) + ax * (r * math.sin(b)))
    P.add(V, [(i * sseg + j, ((i + 1) % seg) * sseg + j, ((i + 1) % seg) * sseg + (j + 1) % sseg, i * sseg + (j + 1) % sseg) for i in range(seg) for j in range(sseg)], m); P.end()
def sphere(P, c, r, m, seg=24, rings=12):
    P.begin("sphere"); c = Vector(c); V = [c + Vector((0, 0, -r))]
    for j in range(1, rings):
        ph = -math.pi / 2 + math.pi * j / rings; V += [c + Vector((math.cos(ph) * math.cos(2 * math.pi * i / seg), math.cos(ph) * math.sin(2 * math.pi * i / seg), math.sin(ph))) * r for i in range(seg)]
    V.append(c + Vector((0, 0, r))); F = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rings - 2): F += [(1 + j * seg + i, 1 + j * seg + (i + 1) % seg, 1 + (j + 1) * seg + (i + 1) % seg, 1 + (j + 1) * seg + i) for i in range(seg)]
    t = len(V) - 1; F += [(1 + (rings - 2) * seg + i, 1 + (rings - 2) * seg + (i + 1) % seg, t) for i in range(seg)]; P.add(V, F, m); P.end()
def box(P, c, hx, hy, hz, m, rot=Matrix.Identity(3)):
    c = Vector(c); P.begin("box", c=T3(c), axes=(T3(rot.col[0]), T3(rot.col[1]), T3(rot.col[2])), h=(hx, hy, hz))
    V = [c + rot @ Vector((sx * hx, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    P.add(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m); P.end()
def beam(P, a, b, w, m):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; ax, u, v = frame(d)
    P.begin("beam", c=T3((a + b) / 2), axes=(T3(u), T3(v), T3(ax)), h=(w / 2, w / 2, L / 2)); box(P, (a + b) / 2, w / 2, w / 2, L / 2, m, Matrix((u, v, ax)).transposed()); P.end()
def truss(P, a, b, s, rod, m, bay=None):
    a, b = Vector(a), Vector(b); d = b - a; ax, u, v = frame(d); L = d.length; bay = bay or s; n = max(1, int(L / bay))
    P.begin("truss", axes=(T3(ax), T3(u), T3(v)), s=s, rod=rod, bayLen=L / n)
    cs = [u * s / 2 + v * s / 2, -u * s / 2 + v * s / 2, -u * s / 2 - v * s / 2, u * s / 2 - v * s / 2]
    for k in cs: beam(P, a + k, b + k, rod, m)
    for i in range(n + 1):
        p = a + d * (i / n)
        for j in range(4): beam(P, p + cs[j], p + cs[(j + 1) % 4], rod * .7, m)
        if i < n:
            q = a + d * ((i + 1) / n)
            for j in range(4): beam(P, p + cs[j], q + cs[(j + 1) % 4], rod * .55, m)
    P.end()
def dish(P, c, axis, R, depth, m, seg=48, rings=10, n_ang=8, r_cuts=(0, 3, 6, 10)):
    ax, u, w = frame(axis); c = Vector(c); V = [c]
    for j in range(1, rings + 1):
        rr = R * j / rings; h = depth * (rr / R) ** 2; V += [c + ax * h + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * rr for i in range(seg)]
    F = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)] + [(1 + (j - 1) * seg + i, 1 + j * seg + i, 1 + j * seg + (i + 1) % seg, 1 + (j - 1) * seg + (i + 1) % seg) for j in range(1, rings) for i in range(seg)]
    n = len(V); per = seg // n_ang; patches = []                                    # r4: convex shell patches (front + back skin)
    def vid(j, i): return 0 if j == 0 else 1 + (j - 1) * seg + i % seg
    for k in range(n_ang):
        for j0, j1 in zip(r_cuts[:-1], r_cuts[1:]):
            ids = sorted({vid(j, i) for j in range(j0, j1 + 1) for i in range(k * per, (k + 1) * per + 1)}); patches.append(ids + [x + n for x in ids])
    P.begin("dish", patches=patches); P.add(V, F, m); P.add([p - ax * .6 for p in V], [f[::-1] for f in F], m); P.end()       # back skin
def panel(P, c, u, v, hu, hv, t, m):
    u, v = Vector(u).normalized(), Vector(v).normalized(); w = u.cross(v)
    P.begin("panel", c=T3(c), axes=(T3(u), T3(v), T3(w)), h=(hu, hv, t / 2)); box(P, c, hu, hv, t / 2, m, Matrix((u, v, w)).transposed()); P.end()
X3, Y3, Z3 = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# ---------------------------------------------------------------- superstructures (geometry exactly as r3)
def berth_sign(P):                                                                 # roof frame + green berth sign over both mouths, per side
    for s, tag in ((-1, "N"), (1, "P")):
        P.el("berth_sign_%s_posts" % tag)
        for sx in (-11, 11): beam(P, (sx, s * 45.5, 28.6), (sx, s * 45.5, 38.5), 1.2, "dark")   # stand on the roof, above the module box (z 28.48)
        P.el("berth_sign_%s_bar" % tag); beam(P, (-11, s * 45.5, 38.5), (11, s * 45.5, 38.5), 1.2, "dark")
        P.el("berth_sign_%s_board" % tag); box(P, (0, s * 46.2, 35.5), 9, .3, 2.2, "green_l")   # lit board: a solid panel, digits drawn at runtime
def relay(P):
    S = Vector((170, 15, 0)); Z = Vector((0, 0, 1))
    P.el("mast", how="fit"); truss(P, S + Z * -200, S + Z * 420, 10, 1.1, "hull", 12)
    P.el("mast_pods")
    for zc, r in ((60, 9), (240, 8)): sphere(P, S + Z * zc, r, "hull", 24, 12); torus(P, S + Z * zc, Z, r + .3, .8, "red", 32, 6)
    P.el("mast_beacons")
    for zc in (420, -200, 240, 60): sphere(P, S + Z * (zc + 6), 2.2, "beacon", 10, 5)
    P.el("mast_bands")
    for zc in (100, 200, 300): cyl(P, S, Z, 7.5, zc, zc + 4, "red", 4)
    for k, (zc, R, dv) in enumerate(((310, 56, (.75, -.35, .55)), (175, 32, (-.6, .55, .3)), (-150, 20, (.2, .8, -.4)))):
        d = Vector(dv).normalized(); base = S + Z * zc
        P.el("dish_%d_arm" % k); beam(P, base, base + d * 14, 2.5, "dark")
        P.el("dish_%d" % k, how="surface-mesh"); dish(P, base + d * 14, d, R, R * .32, "rad")   # concave shell: its own triangles, bowl open
        P.el("dish_%d_feed" % k); beam(P, base + d * 14, base + d * (14 + R * .8), 1.2, "dark"); sphere(P, base + d * (14 + R * .8), 1.6, "dark", 10, 5)
    P.el("radiator_fan")
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2; d = Vector((math.cos(a), math.sin(a), 0))
        panel(P, S + Z * (72 + 10 * (i % 2)) + d * 38, d, Z, 30, 24, .5, "rad")
    P.el("ring_antenna", how="sectors", n=24); torus(P, S + Z * 395, Z, 60, 1.2, "hull", 96, 6)
    P.el("ring_antenna_spokes")
    for i in range(6):
        a = 2 * math.pi * i / 6; beam(P, S + Z * 395, S + Z * 395 + Vector((math.cos(a), math.sin(a), 0)) * 60, .8, "dark")
    Cm = Vector((120, -95, 40))
    P.el("service_module"); box(P, Cm, 22, 14, 10, "hull"); box(P, Cm + Vector((0, 0, 14)), 16, 12, 4, "hull")
    P.el("service_module_windows", "decoration", reason="lit window strips on the module wall (glow surface; proud distance measured in the map)", parent="service_module")
    for k in range(3): box(P, Cm + Vector((0, -14.3, -5 + k * 5)), 18, .3, .7, "win")
    P.el("service_module_tanks")
    for s_ in (-1, 1): cyl(P, Cm + Vector((s_ * 28, 0, 0)), Vector((1, 0, 0)), 7, -4, 4, "red" if s_ < 0 else "hull", 24)
    P.el("service_truss_to_mast", how="fit"); truss(P, Cm + Vector((22, 0, 0)), Vector((165, 10, 40)), 6, .7, "dark")
    P.el("service_truss_to_hangar", how="fit"); truss(P, Cm + Vector((0, 14, -10)), Vector((120, -56, 34)), 5, .6, "dark")
    P.el("hangar_link", how="fit"); truss(P, (132.5, 15, 0), (160, 15, 0), 6, .7, "dark")     # starts outside the module box (x 131.91)
    berth_sign(P)
def meadow(P):
    S = Vector((165, 15, 0)); Z = Vector((0, 0, 1)); Y = Vector((0, 1, 0))
    P.el("hub"); cyl(P, S, Z, 9, -120, 150, "hull", 32)
    P.el("hub_beacon"); sphere(P, S + Z * 152, 4, "beacon", 10, 5)
    P.el("hangar_link", how="fit"); truss(P, (132.5, 15, 0), (156, 15, 0), 6, .7, "dark")     # starts outside the module box (x 131.91)
    for k, (zc, xc, r, hl) in enumerate(((100, 265, 44, 100), (-55, 245, 30, 66))):
        C = Vector((xc, 15, zc))
        P.el("greenhouse_%d_drum" % k); cyl(P, C, Y, r, -hl, hl, "hull", 48)
        P.el("greenhouse_%d_glazing" % k, "decoration", reason="glazing bands wrapped on the drum skin, no separate structure (glow surface)", parent="greenhouse_%d_drum" % k)
        for j in range(-3, 4): cyl(P, C, Y, r + .3, j * hl / 3.6 - hl / 13, j * hl / 3.6 + hl / 13, "glass", 48, False)
        P.el("greenhouse_%d_ends" % k)
        for e in (-1, 1): cyl(P, C, Y, r + 2, e * hl - 3, e * hl + 3, "green", 48); cyl(P, C, Y, 12, e * (hl + 3), e * (hl + 11), "dark", 24)
        P.el("greenhouse_%d_mirrors" % k)
        for e in (-1, 1):
            panel(P, C + Y * e * (hl + 19) + Vector((0, 0, r + 4)), Vector((1, 0, 0)), Vector((0, e * .55, 1)), r + 8, 26, .5, "mirror")
            beam(P, C + Y * e * (hl + 11), C + Y * e * (hl + 19) + Vector((0, 0, 20)), 2, "dark")
        P.el("greenhouse_%d_spokes" % k)
        for dy in (-45, 45): beam(P, Vector((S.x + 9, 15 + dy, zc)), Vector((C.x - r, 15 + dy, zc)), 3, "dark")
    P.el("tanks")
    for i in range(5): sphere(P, S + Vector((22 * math.cos(i * 1.25), 22 * math.sin(i * 1.25), -95 - 6 * (i % 2))), 11, "hull" if i % 2 else "green", 18, 9)
    P.el("solar")
    for k in range(3): panel(P, S + Z * 130 + Vector((0, -60 - 40 * k, 0)), (0, 1, 0), (1, 0, .2), 18, 16, .6, "solar")
    beam(P, S + Z * 130, S + Z * 130 + Vector((0, -150, 0)), 2.4, "dark")
    Hc = Vector((150, -85, -40))
    P.el("habitation")
    for k in range(4): box(P, Hc + Vector((k * 6, 0, k * 14)), 26 - k * 3, 16, 6, "hull")
    P.el("habitation_windows", "decoration", reason="lit window strips on the block walls (glow surface)", parent="habitation")
    for k in range(4):
        for s_ in (-1, 1): box(P, Hc + Vector((k * 6, 0, k * 14)) + Vector((0, s_ * 16.3, 1)), 22 - k * 3, .3, 1.3, "win")
    P.el("habitation_link", how="fit"); truss(P, Hc + Vector((26, 0, 20)), S + Vector((-9, 0, -20)), 5, .6, "dark")
    Cs = Vector((205, 105, -10))
    P.el("storage_rack"); box(P, Cs + Vector((0, 0, -16)), 30, 18, 1.2, "dark")
    for x in (-30, 30):
        for y in (-18, 18): beam(P, Cs + Vector((x, y, -16)), Cs + Vector((x, y, 22)), 1.4, "dark")
    P.el("storage_containers")
    for i in range(5):
        for j in range(2):
            for l in range(3): box(P, Cs + Vector((-24 + i * 12, -8 + j * 16, -12 + l * 8)), 5.6, 6.5, 3.6, ("amber", "green", "hull", "rust")[(i + j + l) % 4])
    P.el("storage_arm"); beam(P, Cs + Vector((30, 18, 22)), Cs + Vector((-10, 60, 34)), 2.2, "amber")
    P.el("storage_link", how="fit"); truss(P, Cs + Vector((-30, -18, 0)), S + Vector((9, 9, -10)), 5, .6, "dark")
    berth_sign(P)
def haven_city(P):
    """启明 as a port city: the player's hangar is berth 07 of a dock wall of ~30 decorative hangar bays, repair cradle,
    container deck with cranes, tank farm and a twin-truss spine to a distant 520 m habitat ring (geometry as r1-r3)."""
    Z = Vector((0, 0, 1)); Y = Vector((0, 1, 0)); X = Vector((1, 0, 0))
    BW, BD, BH = 29.0, 52.0, 16.0
    def bay(cx, cz):
        tag = "x%03d_z%+04d" % (cx, cz)
        P.el("bay_" + tag); box(P, (cx, 0, cz), BW, BD, BH, "hull"); hw = (BW - 5) / 2
        for s, st in ((-1, "N"), (1, "P")):
            P.el("bay_%s_door%s" % (tag, st), how="fit", axes=(X3, Y3, Z3))
            for sx in (-1, 1): box(P, (cx + sx * (hw + .3), s * (BD + .3), cz - 2), hw - .3, .35, BH - 6, "door")
            box(P, (cx, s * (BD + .3), cz - 2), .3, .5, BH - 6, "dark")
            box(P, (cx, s * (BD + .55), cz - 2 - (BH - 6) + 1.2), BW - 5, .2, 1.0, "amber")
            P.el("bay_%s_lamp%s" % (tag, st), "decoration", reason="red 'closed' lamp lens on the bay wall (glow)", parent="bay_" + tag)
            box(P, (cx + BW - 4, s * (BD + .5), cz + BH - 4), .8, .2, .8, "red_l")
            P.el("bay_%s_plate%s" % (tag, st), "decoration", reason="blank bay-number plate on the wall face (lettering surface)", parent="bay_" + tag)
            box(P, (cx - BW + 3, s * (BD + .5), cz + BH - 3), 2, .25, 1.2, "amber")
    cols = [0, 64, 128, 192, 256]; up = [52, 88, 124, 160]; down = [-44, -80, -116]
    for cx in cols:
        for cz in up + down:
            if cx == 0 and cz in (-116,): continue
            bay(cx, cz)
    for cx in (192, 256): bay(cx, 8)
    P.el("deck_slabs")
    for cz in (34, 70, 106, 142, -26, -62, -98): box(P, (128, 0, cz), 162, 48, .8, "dark")
    for s, st in ((-1, "N"), (1, "P")):
        P.el("berth07_sign_" + st); box(P, (0, s * 52.7, 37.4), 9, .3, 1.4, "green_l")
        P.el("berth07_guides_" + st, "decoration", reason="green guide light bars under the slab edges (glow)", parent="deck_slabs")
        box(P, (0, s * 48.2, 33.0), 30, .3, .25, "green_l"); box(P, (0, s * 48.2, -25.0), 30, .3, .25, "green_l")
    P.el("pylons")
    for cx in (-32, 32, 96, 160, 224, 288):
        for sy in (-40, 40): box(P, (cx, sy, 108), 2.2, 2.2, 72, "dark"); box(P, (cx, sy, -84), 2.2, 2.2, 56, "dark")
    P.el("crane_deck"); box(P, (128, 0, 181), 165, 56, 3, "hull")
    P.el("containers")
    for i in range(10):
        for j in range(3):
            box(P, (20 + i * 24, -30 + j * 30, 188 + (i * j) % 3 * 2.6), 6, 1.3, 2.6 * (1 + (i + j) % 3), ("amber", "hull", "dark", "green")[(i + 2 * j) % 4])
    P.el("gantry_cranes")
    for cx in (60, 200):
        for s in (-1, 1): beam(P, (cx - 30, s * 50, 184), (cx - 30, s * 50, 214), 2, "amber"); beam(P, (cx + 30, s * 50, 184), (cx + 30, s * 50, 214), 2, "amber")
        beam(P, (cx - 30, -50, 214), (cx - 30, 50, 214), 2.4, "amber"); beam(P, (cx + 30, -50, 214), (cx + 30, 50, 214), 2.4, "amber"); beam(P, (cx - 30, 0, 214), (cx + 30, 0, 214), 2, "amber")
    P.el("tanks")
    for i in range(7): sphere(P, (40 + i * 34, (i % 2) * 30 - 15, -162 - (i % 3) * 8), 14, "hull", 18, 9)
    P.el("tank_supports")
    for i in range(7): beam(P, (40 + i * 34, (i % 2) * 30 - 15, -150), (40 + i * 34, (i % 2) * 30 - 15, -134), 3, "dark")
    C = Vector((380, -30, 40))
    P.el("cradle_freighter"); box(P, C, 16, 46, 11, "rust")
    P.el("cradle_frame")
    for sx in (-1, 1):
        for sy in (-1, 0, 1): beam(P, C + Vector((sx * 24, sy * 40, -26)), C + Vector((sx * 24, sy * 40, 26)), 2, "dark")
        beam(P, C + Vector((sx * 24, -40, 26)), C + Vector((sx * 24, 40, 26)), 2, "dark"); beam(P, C + Vector((sx * 24, -40, -26)), C + Vector((sx * 24, 40, -26)), 2, "dark")
    for sy in (-1, 0, 1): beam(P, C + Vector((-24, sy * 40, 26)), C + Vector((24, sy * 40, 26)), 2, "dark")
    P.el("cradle_lamps")                                                              # lamp heads stand ~6 m off the frame: solid, not decoration
    for k in range(4): sphere(P, C + Vector((-24 + 16 * k, -46, 26)), 1.4, "white_l", 8, 4)
    P.el("cradle_link", how="fit"); truss(P, (300, -30, 40), (356, -30, 40), 8, .9, "dark")
    H = Vector((1050, 0, 140)); R = 260.0
    for dz, tg in ((-14, "lower"), (14, "upper")):
        P.el("spine_" + tg, how="fit"); truss(P, (290, 0, 30 + dz), (H.x - R - 20, 0, H.z + dz), 10, 1.1, "hull", 14)
    P.el("ring", how="sectors", n=32); torus(P, H, Y, R, 20, "hull", 128, 14); torus(P, H, Y, R + 20.4, 2.2, "win", 128, 6)
    for k in (-1, 1): torus(P, H + Y * (k * 19), Y, R, 3.2, "win", 128, 6)
    P.el("ring_hub"); cyl(P, H, Y, 34, -30, 30, "hull", 40); cyl(P, H, Y, 35, -4, 4, "amber", 40)
    P.el("ring_spokes")
    for i in range(6):
        a = 2 * math.pi * i / 6 + .26; d = Vector((math.cos(a), 0, math.sin(a))); beam(P, H + d * 34, H + d * (R - 18), 7, "dark")
    P.el("ring_habitat")
    for i in range(24):
        a = 2 * math.pi * i / 24; d = Vector((math.cos(a), 0, math.sin(a))); box(P, H + d * (R + 24), 10, 16, 5, "hull", Matrix((Y.cross(d), Y, d)).transposed())
    P.el("ring_habitat_windows", "decoration", reason="lit window plates on the habitat blocks (glow surface)", parent="ring_habitat")
    for i in range(24):
        a = 2 * math.pi * i / 24; d = Vector((math.cos(a), 0, math.sin(a))); box(P, H + d * (R + 29.3), 8, 14, .3, "win", Matrix((Y.cross(d), Y, d)).transposed())
    P.el("ring_mast", how="fit"); truss(P, H + Vector((R + 20, 0, 0)), H + Vector((R + 120, 0, 0)), 8, .8, "dark")
    P.el("ring_mast_beacon"); sphere(P, H + Vector((R + 126, 0, 0)), 3, "beacon", 10, 5)
    P.el("wall_beacons")
    for cx in (-29, 285):
        for cz in (176, -132): sphere(P, (cx, -52, cz), 2.2, "beacon", 10, 5); sphere(P, (cx, 52, cz), 2.2, "beacon", 10, 5)
BUILD = {"haven_city": haven_city, "relay": relay, "meadow": meadow}
PLACE = {"haven_city": "haven", "relay": "relay", "meadow": "meadow"}
CORR = {"transit_+Y_0.7km": ((-32, 48, -10), (32, 700, 32)), "transit_-Y_0.7km": ((-32, -700, -10), (32, -48, 32))}   # r1-r3 authoring corridors
def proxy_object(rows, PT, coll, name):
    V, F = [], []
    for r in rows:
        for t in PT[r["id"]]: b0 = len(V); V += [tuple(p) for p in t]; F.append((b0, b0 + 1, b0 + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o
summary = {}
src = [o for o in bpy.data.objects if o.get("path", "").startswith("OrbitalWorld/")]
for sid, fn in BUILD.items():
    for c in list(bpy.data.collections):
        if c.name.startswith(("Module_", "Super_", "Proxy_")): bpy.data.collections.remove(c)
    cm = bpy.data.collections.new("Module_" + sid); cs = bpy.data.collections.new("Super_" + sid); cp_ = bpy.data.collections.new("Proxy_" + sid)
    for c in (cm, cs, cp_): bpy.context.scene.collection.children.link(c)
    mid = "haven" if sid == "haven_city" else sid
    for o in src:
        if o["path"].startswith("OrbitalWorld/%s/" % mid):
            n = o.copy(); n.data = o.data; cm.objects.link(n); n.matrix_world = Matrix.Translation(-ORIG[mid]) @ o.matrix_world
    P = Part(); fn(P); sup = P.obj("Super_" + sid, cs)
    place = next(p for p in CONTRACT["places"] if p["id"] == PLACE[sid])
    keep = {v["kind"]: (v["min"], v["max"]) for v in place["newSolidExclusionVolumesBlenderM"]}; keep.update(CORR)
    rows = pt.derive(P, "station165"); hulls = pt.Hulls(rows); parts, PT = pt.check(P, rows, hulls, "station165", keep)
    V = np.asarray(P.V, float)
    groups = [(e["id"], [[V[f[0]], V[f[i]], V[f[i + 1]]] for p in e["prims"] for f in P.F[p["f0"]:p["f1"]] for i in range(1, len(f) - 1)]) for e in P.E]
    rng = pt.write_obj_groups(os.path.join(OUT, "%s_mesh.obj" % sid), groups, "ART-GP-006 r4 %s concept mesh, site-local Blender metres (station165: X right, Y departure, Z up), one 'o' group per part" % sid)
    prng = pt.write_obj_groups(os.path.join(OUT, "%s_proxies.obj" % sid), [(r["id"], PT[r["id"]]) for r in rows], "ART-GP-006 r4 %s collision proposals (box / exact convex hull triangles), same frame, full float64 (MAIN-171 hull fix)" % sid, full=True)
    for pr_ in parts: pr_["triangleRangeInMeshObj"] = rng[pr_["id"]]
    for r in rows: r["triangleRangeInProxiesObj"] = prng[r["id"]]
    solid_ids = {e["id"] for e in P.E if e["role"] == "solid"}                       # Codex-style: unique solid vertices vs all proxies
    SV = np.unique(np.concatenate([V[p["v0"]:p["v1"]] for e in P.E if e["id"] in solid_ids for p in e["prims"]]), axis=0)
    dist = pt.outside_any(rows, hulls, SV)
    s = {"place": PLACE[sid], "meshTriangles": int(sum(len(T) for _, T in groups)), "parts": len(P.E),
         "partsByRole": {k: sum(1 for e in P.E if e["role"] == k) for k in ("solid", "surface", "decoration")},
         "proxies": len(rows), "proxiesByShape": {k: sum(1 for r in rows if r["shape"] == k) for k in ("box", "convex")},
         "solidCoverage": {"faceSamples": sum(p["coverage"]["samples"] for p in parts if "coverage" in p), "outsideOwnProxies": sum(p["coverage"]["outsideOwnProxies"] for p in parts if "coverage" in p),
                           "maxOutsideM": max([p["coverage"]["maxOutsideM"] for p in parts if "coverage" in p] or [0])},
         "solidVerticesVsAllProxies": {"unique": int(len(SV)), **{str(t): int((dist > t).sum()) for t in (.001, .05, .25, 1.0)}, "maxM": round(float(dist.max()), 4)},
         "decorationMaxProudM": max([p["maxProudOfSolidProxiesM"] for p in parts if p["collisionRole"] == "decoration"] or [0]),
         "meshKeepoutTriangleHits": {k: sum(p["keepoutTriangleHits"][k] for p in parts) for k in keep},
         "proxyKeepoutHits": {k: [r["id"] for r in rows if r["keepoutHits"][k]] for k in keep},
         "openStructures": {r["id"]: r["openStructure"] for r in rows if "openStructure" in r},
         "airShareNonExact": {r["id"]: r["airShare"] for r in rows if "airShare" in r}}
    summary[sid] = s
    json.dump(pt.public(rows), open(os.path.join(OUT, "proxies_%s.json" % sid), "w"), indent=1)
    json.dump({"site": PLACE[sid], "sourceFrame": "station165", "units": "m", "meshObj": "%s_mesh.obj" % sid, "proxiesObj": "%s_proxies.obj" % sid,
               "proxies": "proxies_%s.json" % sid, "keepoutVolumes": {k: {"min": list(lo), "max": list(hi)} for k, (lo, hi) in keep.items()},
               "summary": s, "parts": parts}, open(os.path.join(OUT, "%s_collision-map.json" % sid), "w"), indent=1, ensure_ascii=False)
    proxy_object(rows, PT, cp_, "Proxy_" + sid)
    bpy.data.libraries.write(os.path.join(OUT, "station_%s.blend" % sid), {cm, cs, cp_}, fake_user=True, compress=True)
    print("STATION", sid, json.dumps({k: s[k] for k in ("proxies", "solidCoverage", "solidVerticesVsAllProxies", "decorationMaxProudM", "meshKeepoutTriangleHits", "proxyKeepoutHits")}))
json.dump(summary, open(os.path.join(OUT, "stations.json"), "w"), indent=1)
