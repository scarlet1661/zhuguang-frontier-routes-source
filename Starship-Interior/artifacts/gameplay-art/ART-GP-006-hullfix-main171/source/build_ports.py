# MAIN-165 concept (Claude): port DEPTH concepts for the two surface ports, built on the delivered ART-GP-005 / 005B source
# (opened read-only; the result is saved to a new file). The playable pad, fence, desk, guides and the near vista (farm /
# yard) stay exactly as delivered; only the far, flat vista layers (VistaHills / VistaRidges + VistaGround) are replaced by
#   agri (青禾, agri world, atmosphere): a terrace port - terraced fields climbing to ~420 m on the left, an escarpment
#     dropping ~95 m into a river valley on the right with a 100 m-pier viaduct, a grain-elevator complex with conveyor
#     galleries at the terrace edge, an ops tower, ridge wind turbines and a 1-2.2 km far range with aerial perspective;
#   mine (石脊, airless mining moon): an 8-bench, 160 m-deep open pit beside the pad, headframes, a conveyor gantry over the
#     pit, processing blocks, half-buried habitat domes, floodlight masts, crater-rim mountains, black sky, stars and the
#     optional ringed gas giant at the elevation the stellar geometry gives (10.6 deg disc, 32 deg high).
# New geometry keeps out of the K-01 approach (from y -300 at 120 m, vertical descent over the pad) - checked and reported.
# Renders the SAME cameras and light for "current" (delivered vista) and "concept". Blender preview, not Unreal; concept only.
# r4 (MAIN-169): same geometry; every structure primitive belongs to a named part with a collision role and proxy strategy
# (proxy_tools.py). Mode r4 builds, maps and checks only (no renders): per-part proxies (exact boxes / convex hulls, one
# envelope per braced truss, no group boxes), decoration reasons, and the terrain as its own triangulated collision surface
# in 4 x 4 grid chunks (FarRange in 8 sectors) with identical seam vertices - no height limit or perimeter wall.
# Usage: blender -b <port .blend> --python build_ports.py -- <agri|mine> <out dir> <samples> <percent> [sun=<el>] [ggel=<el>] [ggd=<deg>] [nohaze]
#        ... -- <agri|mine> <out dir> 0 0 r4 contract=<contract.json>
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proxy_tools as pt
a = sys.argv[sys.argv.index("--") + 1:]; KIND, OUT, SAMPLES, PCT = a[0], a[1], int(a[2]), int(a[3]); os.makedirs(OUT, exist_ok=True)
OPT = dict((f.split("=") + [""])[:2] for f in a[4:])                                    # flags: sun=<el> ggel=<el> ggd=<deg> nohaze
SUN_EL = float(OPT.get("sun") or (40.0 if KIND == "agri" else 28.0)); GG_EL = float(OPT.get("ggel") or 32.0); GG_D = float(OPT.get("ggd") or 10.6)
scn = bpy.context.scene; rng = np.random.default_rng(165 if KIND == "agri" else 1652)
C_NEW = bpy.data.collections.new("MAIN165_Depth"); scn.collection.children.link(C_NEW)
PAD_Z = -2.12                    # 1 cm under the delivered vista ground (-2.11), so the near farm fields / yard stay on top
# ---------------------------------------------------------------- noise / heightfield
def vnoise(x, y, seed, scale):
    r = np.random.default_rng(seed).random((257, 257)); r[256, :] = r[0, :]; r[:, 256] = r[:, 0]       # periodic lattice: no seam at the wrap
    X, Y = x / scale, y / scale; xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
    fx, fy = X - xi, Y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); xi %= 256; yi %= 256
    a_, b_, c_, d_ = r[xi, yi], r[xi + 1, yi], r[xi, yi + 1], r[xi + 1, yi + 1]
    return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy
def fbm(x, y, seed, scale, octv=5):
    s, amp, tot = 0, 1, 0
    for o in range(octv): s = s + amp * vnoise(x, y, seed + o, scale / 2 ** o); tot += amp; amp *= .5
    return s / tot
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def grid_mesh(name, X, Y, Z, mats):
    ny, nx = Z.shape; V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    i = np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]; F = np.stack([i, i + 1, i + nx + 1, i + nx], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist())
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); C_NEW.objects.link(ob); return ob
# ---------------------------------------------------------------- materials
def nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return nt, nt.nodes.new("ShaderNodeOutputMaterial")
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a_, b_): nt.links.new(a_, b_)
def mathn(nt, op, x, y=0.0):
    n = N(nt, "ShaderNodeMath", operation=op)
    for i, v in enumerate((x, y)):
        if isinstance(v, bpy.types.NodeSocket): L(nt, v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]
def mixc(nt, f, c1, c2):
    n = N(nt, "ShaderNodeMix", data_type="RGBA"); s = {k.identifier: k for k in n.inputs}
    for key, v in (("Factor_Float", f), ("A_Color", c1), ("B_Color", c2)):
        if isinstance(v, bpy.types.NodeSocket): L(nt, v, s[key])
        else: s[key].default_value = v if not isinstance(v, tuple) else (tuple(v) + (1.0,))[:4]
    return next(o for o in n.outputs if o.identifier == "Result_Color")
def ramp(nt, x, stops):
    n = N(nt, "ShaderNodeValToRGB"); L(nt, x, n.inputs[0]); el = n.color_ramp.elements
    while len(el) < len(stops): el.new(.5)
    for e, (p, c) in zip(el, stops): e.position = p; e.color = (*c, 1)
    return n.outputs[0]
def tnoise(nt, scale, detail=6, src=None):
    n = N(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    if src is not None: L(nt, src, n.inputs["Vector"])
    return n.outputs["Fac"]
HAZE = (.58, .68, .82) if KIND == "agri" and "nohaze" not in OPT else None
def finish(nt, out, color, rough=.85, haze_len=9000.0, emis=None):
    b = N(nt, "ShaderNodeBsdfPrincipled")
    if isinstance(color, bpy.types.NodeSocket): L(nt, color, b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emis: b.inputs["Emission Color"].default_value = (*emis[0], 1); b.inputs["Emission Strength"].default_value = emis[1]
    if not HAZE: L(nt, b.outputs[0], out.inputs[0]); return b
    # aerial perspective (agri world only): mix towards the sky colour by 1 - exp(-d / L) of the camera distance
    haze_len = haze_len * float(OPT.get("hazel") or 1.0)                                   # r1 aerial sheets: hazel=1.7 hazes=.45
    cd = N(nt, "ShaderNodeCameraData"); f = mathn(nt, "SUBTRACT", 1.0, mathn(nt, "EXPONENT", mathn(nt, "DIVIDE", cd.outputs["View Distance"], -haze_len)))
    em = N(nt, "ShaderNodeEmission"); em.inputs["Color"].default_value = (*HAZE, 1); em.inputs["Strength"].default_value = float(OPT.get("hazes") or .75)
    mx = N(nt, "ShaderNodeMixShader"); L(nt, f, mx.inputs[0]); L(nt, b.outputs[0], mx.inputs[1]); L(nt, em.outputs[0], mx.inputs[2]); L(nt, mx.outputs[0], out.inputs[0])
    return b
def flat(name, col, rough=.8, emis=None, haze_len=9000.0):
    m = bpy.data.materials.new(name); nt, out = nodes(m); finish(nt, out, col, rough, haze_len, emis); return m
def terrain_mat(name):
    m = bpy.data.materials.new(name); nt, out = nodes(m); geo = N(nt, "ShaderNodeNewGeometry")
    sep = N(nt, "ShaderNodeSeparateXYZ"); L(nt, geo.outputs["Position"], sep.inputs[0]); nz = N(nt, "ShaderNodeSeparateXYZ"); L(nt, geo.outputs["Normal"], nz.inputs[0])
    flatness = ramp(nt, nz.outputs["Z"], [(.86, (0, 0, 0)), (.95, (1, 1, 1))])                     # 1 on ledges, 0 on risers / slopes
    fsep = N(nt, "ShaderNodeSeparateColor"); L(nt, flatness, fsep.inputs[0])
    if KIND == "agri":
        strips = tnoise(nt, .012, 2, geo.outputs["Position"])                                   # each terrace level its own crop, patchy along it
        level = mathn(nt, "FLOOR", mathn(nt, "DIVIDE", sep.outputs["Z"], 9.0))
        rnd = mathn(nt, "FRACT", mathn(nt, "MULTIPLY", mathn(nt, "SINE", mathn(nt, "MULTIPLY", level, 12.9898)), 43758.5453))
        crop = ramp(nt, mathn(nt, "ADD", mathn(nt, "MULTIPLY", rnd, .65), mathn(nt, "MULTIPLY", strips, .35)),
                    [(.2, (.035, .075, .018)), (.38, (.07, .11, .025)), (.52, (.17, .14, .045)), (.66, (.05, .095, .02)), (.82, (.2, .16, .06))])
        col = mixc(nt, fsep.outputs[0], (.085, .062, .04), crop); finish(nt, out, col, .9, 12000.0)
    else:
        n1 = tnoise(nt, .02, 6, geo.outputs["Position"]); n2 = tnoise(nt, .25, 4, geo.outputs["Position"])
        rock = ramp(nt, mathn(nt, "ADD", mathn(nt, "MULTIPLY", n1, .7), mathn(nt, "MULTIPLY", n2, .3)), [(.3, (.09, .088, .085)), (.55, (.19, .185, .175)), (.75, (.27, .26, .245))])
        col = mixc(nt, fsep.outputs[0], (.07, .068, .066), rock); b = finish(nt, out, col, .97)
        bump = N(nt, "ShaderNodeBump"); bump.inputs["Strength"].default_value = .4; L(nt, tnoise(nt, 1.2, 8, geo.outputs["Position"]), bump.inputs["Height"]); L(nt, bump.outputs[0], b.inputs["Normal"])
    return m
def far_mat(name):
    m = bpy.data.materials.new(name); nt, out = nodes(m); geo = N(nt, "ShaderNodeNewGeometry"); sep = N(nt, "ShaderNodeSeparateXYZ"); L(nt, geo.outputs["Position"], sep.inputs[0])
    if KIND == "agri":
        col = ramp(nt, mathn(nt, "DIVIDE", sep.outputs["Z"], 2400.0), [(.0, (.045, .075, .025)), (.35, (.09, .09, .06)), (.62, (.16, .15, .13)), (.74, (.8, .82, .86))])
        finish(nt, out, col, .9, 10000.0)
    else:
        col = ramp(nt, tnoise(nt, .003, 5, geo.outputs["Position"]), [(.35, (.12, .115, .11)), (.7, (.24, .23, .22))]); finish(nt, out, col, .97)
    return m
MAT = {"hull": flat("P_Hull", (.55, .56, .54), .6), "dark": flat("P_Dark", (.08, .085, .09), .6), "silo": flat("P_Silo", (.7, .68, .62), .5),
       "rust": flat("P_Rust", (.38, .2, .1), .7), "amber": flat("P_Amber", (.8, .45, .1), .5), "glass": flat("P_Glass", (.1, .12, .12), .2, ((1, .78, .5), 3.0)),
       "water": flat("P_Water", (.05, .12, .14), .08), "lamp": flat("P_Lamp", (.4, .4, .4), .4, ((1, .92, .78), 30.0)), "white": flat("P_White", (.82, .83, .82), .45),
       "deck": flat("P_Concrete", (.42, .41, .39), .85), "beacon": flat("P_Beacon", (.3, .02, .02), .4, ((1, .08, .04), 30.0))}
# ---------------------------------------------------------------- mesh parts (same primitives as build_stations.py)
class Part(pt.Tracked):
    def __init__(self): self.V, self.F, self.Mt = [], [], []; self.track_init()
    def add(self, V, F, m): b = len(self.V); self.V += [tuple(x) for x in V]; self.F += [tuple(i + b for i in f) for f in F]; self.Mt += [m] * len(F)
    def obj(self, name):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); keys = sorted(set(self.Mt))
        for k in keys: me.materials.append(MAT[k])
        me.polygons.foreach_set("material_index", [keys.index(k) for k in self.Mt]); ob = bpy.data.objects.new(name, me); C_NEW.objects.link(ob); return ob
def T3(v): return tuple(float(x) for x in v)
def frame(axis): ax = Vector(axis).normalized(); u = ax.orthogonal().normalized(); return ax, u, ax.cross(u)
def cyl(P, c, axis, r, h0, h1, m, seg=24, cap=True):
    P.begin("cyl"); ax, u, w = frame(axis); c = Vector(c); r0 = [c + ax * h0 + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r1 = [p + ax * (h1 - h0) for p in r0]; F = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    if cap: F += [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    P.add(r0 + r1, F, m); P.end()
def box(P, c, hx, hy, hz, m, rot=Matrix.Identity(3)):
    c = Vector(c); P.begin("box", c=T3(c), axes=(T3(rot.col[0]), T3(rot.col[1]), T3(rot.col[2])), h=(hx, hy, hz))
    V = [c + rot @ Vector((sx * hx, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    P.add(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m); P.end()
def beam(P, a_, b_, w, m):
    a_, b_ = Vector(a_), Vector(b_); d = b_ - a_; ax, u, v = frame(d)
    P.begin("beam", c=T3((a_ + b_) / 2), axes=(T3(u), T3(v), T3(ax)), h=(w / 2, w / 2, d.length / 2)); box(P, (a_ + b_) / 2, w / 2, w / 2, d.length / 2, m, Matrix((u, v, ax)).transposed()); P.end()
def truss(P, a_, b_, s, rod, m, bay=None):
    a_, b_ = Vector(a_), Vector(b_); d = b_ - a_; ax, u, v = frame(d); n = max(1, int(d.length / (bay or s)))
    P.begin("truss", axes=(T3(ax), T3(u), T3(v)), s=s, rod=rod, bayLen=d.length / n)
    cs = [u * s / 2 + v * s / 2, -u * s / 2 + v * s / 2, -u * s / 2 - v * s / 2, u * s / 2 - v * s / 2]
    for k in cs: beam(P, a_ + k, b_ + k, rod, m)
    for i in range(n + 1):
        p = a_ + d * (i / n)
        for j in range(4): beam(P, p + cs[j], p + cs[(j + 1) % 4], rod * .7, m)
        if i < n: q = a_ + d * ((i + 1) / n); [beam(P, p + cs[j], q + cs[(j + 1) % 4], rod * .55, m) for j in range(4)]
    P.end()
def dome(P, c, r, m, seg=24, rings=6, squash=1.0):
    P.begin("dome"); c = Vector(c); V = []
    for j in range(rings + 1):
        ph = math.radians(88) * j / rings; V += [c + Vector((math.cos(2 * math.pi * i / seg) * r * math.cos(ph), math.sin(2 * math.pi * i / seg) * r * math.cos(ph), r * squash * math.sin(ph))) for i in range(seg)]
    F = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(rings) for i in range(seg)] + [tuple(range(rings * seg, (rings + 1) * seg))]
    P.add(V, F, m); P.end()
# ---------------------------------------------------------------- terrain + structures per port
H = {}
def height(X, Y):
    r = np.hypot(X, Y); th = np.arctan2(Y, X)
    if KIND == "agri":
        wr = sstep(0.05, .55, np.cos(th - math.radians(150))); wd = sstep(0.05, .55, np.cos(th - math.radians(5)))   # rise / drop sectors, flat between
        hill = (300 * sstep(380, 2400, r) ** 1.4 + 260 * sstep(2600, 4400, r)) * (.75 + .5 * fbm(X, Y, 3, 1400))
        terr = np.floor(hill / 16.0) * 16.0 + np.clip((hill % 16.0) - 12.0, 0, 4) * 4.0   # 12 m-of-rise ledge + steep 4->16 m riser per step
        valley = -95 * sstep(300, 430, r) + 380 * sstep(2300, 4400, r) * (.6 + .4 * fbm(X, Y, 9, 1800))
        z = PAD_Z + wr * terr + wd * valley + (1 - wr) * (1 - wd) * 30 * sstep(300, 1500, r) * fbm(X, Y, 13, 700)
        z = z + 6 * (fbm(X, Y, 11, 260) - .5) * sstep(280, 600, r)
        cx = 1050 + 160 * np.sin(Y / 420.0); z = z - 9 * np.exp(-((X - cx) / 38.0) ** 2) * wd                     # meandering river channel
        ridge = 1 - np.abs(2 * fbm(X, Y, 21, 3800) - 1)                                                         # far range (same function
        z = z + 560 * sstep(4400, 5200, r) + 1500 * sstep(4800, 8500, r) * ridge ** 1.4                           #  for grid and ring: no seam)
        return np.where(r < 260, PAD_Z, z)
    # mine: the pad becomes a mesa on the south-west (pit) side - ground drops 30 m just beyond the fence - so the pit reads from it
    dp = np.maximum(np.abs(X) - 60, np.abs(Y) - 70); ws = sstep(.3, .7, np.cos(th - math.radians(-135)))
    mesa = -30.0 * sstep(6, 28, dp) * ws
    PC = np.array([-330.0, -270.0]); rp = np.hypot(X - PC[0], Y - PC[1]); e = 240 - rp                 # open pit, 8 benches (22 m: 8 m face + 14 m ledge)
    k = np.clip(np.floor(e / 22.0), -1, 7); within = e - (k * 22.0); pit = -20.0 * (k + np.clip(within / 8.0, 0, 1))
    pit = np.where(e > 0, np.maximum(pit, -160.0), 0.0)
    rim = 700 * sstep(1600, 5200, r) * (.55 + .45 * fbm(X, Y, 5, 2600)) + 40 * fbm(X, Y, 7, 300) * sstep(260, 800, r)
    rim = rim + 300 * sstep(8000, 16000, r) * fbm(X, Y, 23, 3800)
    spoil = 26 * np.exp(-((np.hypot(X - 260, Y + 340)) / 150) ** 2) + 18 * np.exp(-((np.hypot(X - 60, Y + 520)) / 120) ** 2)
    z = PAD_Z + mesa + rim * (1 - ws * sstep(0, 30, dp) * sstep(900, 300, r)) + spoil * sstep(160, 260, r) + pit
    return np.where((dp < 6) | ((r < 170) & (ws < .01)), PAD_Z, z)
def build_terrain():
    g = np.geomspace(650, 4500, 140)[1:]; ax = np.concatenate([-g[::-1], np.linspace(-650, 650, 261), g])     # 5 m inside +/-650 m (pit benches), coarser out
    X, Y = np.meshgrid(ax, ax); Z = height(X, Y); H["grid"] = (X, Y, Z)
    grid_mesh("Depth_Terrain", X, Y, Z, [terrain_mat("P_Terrain")])
    ang = np.linspace(0, 2 * np.pi, 1081); rr = np.geomspace(4300, 18000, 70); A, Rr = np.meshgrid(ang, rr); FX, FY = Rr * np.cos(A), Rr * np.sin(A)
    grid_mesh("Depth_FarRange", FX, FY, height(FX, FY) - .5, [far_mat("P_Far")])          # same height function as the grid, 0.5 m under it
def ground_at(x, y): return float(height(np.array([[x]]), np.array([[y]]))[0, 0])
def agri_structures():
    P = Part(); Z = Vector((0, 0, 1))
    ex, ey = 150.0, 20.0; g = PAD_Z                                                         # grain elevator at the terrace edge
    P.el("silos")
    for i in range(3):
        for j in range(2): cyl(P, (ex + i * 14, ey + j * 14 - 7, g), Z, 6.5, 0, 44, "silo", 28); cyl(P, (ex + i * 14, ey + j * 14 - 7, g), Z, 6.7, 44, 45.5, "dark", 28)
    P.el("work_tower"); box(P, (ex - 13, ey, g + 31), 6, 6, 31, "silo"); box(P, (ex - 13, ey, g + 64), 7, 7, 3, "rust")
    P.el("work_tower_windows", "decoration", reason="window glazing on the tower wall (glow surface)", parent="work_tower")
    for k in range(6): box(P, (ex - 13, ey - 6.05, g + 8 + k * 9), 2.5, .05, 1.2, "glass")
    for k, (p0, p1) in enumerate((((ex - 13, ey, g + 58), (74, 26, g + 34)), ((ex - 13, ey, g + 52), (ex + 40, ey + 60, g + 30)))): P.el("gallery_%d" % (k + 1)); beam(P, p0, p1, 3.4, "rust")
    P.el("gallery_1_posts")                                                                   # r4: the supports had no proxy in r2/r3
    for t in (0.33, 0.66):
        p = Vector((ex - 13, ey, g + 58)).lerp(Vector((74, 26, g + 34)), t); beam(P, (p.x, p.y, g), (p.x, p.y, p.z - 1.7), 1.2, "dark")
    P.el("loading_tower"); box(P, (74, 26, g + 17), 3, 3, 17, "dark"); box(P, (74, 26, g + 36), 4, 4, 2.5, "rust")
    P.el("ops_tower"); box(P, (-75, -112, g + 15), 4, 4, 15, "hull"); box(P, (-75, -112, g + 33), 7, 7, 3.2, "glass"); box(P, (-75, -112, g + 37), 7.6, 7.6, .8, "dark")
    cyl(P, (-75, -112, g + 37.8), Z, .4, 0, 14, "dark", 8); box(P, (-75, -112, g + 52.3), .7, .7, .7, "beacon")
    P.el("sheds")
    for i, (x0, y0) in enumerate(((-200, -60), (-200, -30))):                              # stepped sheds, west of the farm
        for k in range(3): box(P, (x0 - k * 22, y0, g + 5 + k * 3), 10, 12, 5 + k * 3, ("hull", "silo", "rust")[k])
    # viaduct across the valley: deck 6 m wide, piers every 80 m down to the valley floor
    a0, a1 = Vector((330, 260, 0)), Vector((1500, 1300, 0)); n = int((a1 - a0).length / 80)
    P.el("viaduct_piers")
    for i in range(n + 1):
        p = a0.lerp(a1, i / n); zf = ground_at(p.x, p.y); dz = PAD_Z + 6 - zf
        if dz > 4: box(P, (p.x, p.y, zf + dz / 2), 4.5, 4.5, dz / 2, "deck"); box(P, (p.x, p.y, PAD_Z + 3.5), 7, 7, 1.5, "deck")
    ax = (a1 - a0).normalized(); side = Vector((0, 0, 1)).cross(ax).normalized()                # deck: width across, thickness up
    P.el("viaduct_deck"); box(P, (a0 + a1) / 2 + Vector((0, 0, PAD_Z + 7)), 6.0, 2.2, (a1 - a0).length / 2, "deck", Matrix((side, Vector((0, 0, 1)), ax)).transposed())
    # wind turbines on the left ridge
    for k, (x, y) in enumerate(((-1250, 900), (-1500, 650), (-1700, 300), (-1050, 1250), (-1800, -60))):
        z0 = ground_at(x, y); P.el("turbine_%d_tower" % k); cyl(P, (x, y, z0), Z, 2.2, 0, 92, "white", 12); box(P, (x, y - 3, z0 + 93), 2, 5, 2, "white")
        P.el("turbine_%d_blades" % k)                                                      # r4: three blade boxes, not a filled rotor disc
        for b in range(3):
            a_ = math.radians(b * 120 + 25 * k); d2 = Vector((math.cos(a_), 0, math.sin(a_))); beam(P, (x, y - 6, z0 + 93), Vector((x, y - 6, z0 + 93)) + d2 * 48, 1.6, "white")
    P.obj("Depth_Structures"); PARTS.append(P)
    rv = []                                                                                    # river on the valley floor
    X, Y, Zg = H["grid"]
    wm = bpy.data.meshes.new("Depth_River"); s = 5000
    wm.from_pydata([(-s, -s, PAD_Z - 99), (s, -s, PAD_Z - 99), (s, s, PAD_Z - 99), (-s, s, PAD_Z - 99)], [], [(0, 1, 2, 3)]); wm.materials.append(MAT["water"])
    C_NEW.objects.link(bpy.data.objects.new("Depth_River", wm))
def mine_structures():
    P = Part(); Z = Vector((0, 0, 1)); g = PAD_Z
    def headframe(k, x, y, h, yaw):
        R = Matrix.Rotation(yaw, 3, "Z"); base = Vector((x, y, ground_at(x, y)))
        P.el("headframe_%d_frame" % k)                                                     # r4: open tower = per-member boxes, not one 50 m box
        for sx in (-1, 1):
            for sy in (-1, 1): beam(P, base + R @ Vector((sx * 7, sy * 7, 0)), base + R @ Vector((sx * 3, sy * 3, h)), 1.4, "rust")
        for k_ in range(1, 5):
            zz = h * k_ / 5; s_ = 7 - 4 * k_ / 5
            for j in range(4):
                c0 = [(1, 1), (-1, 1), (-1, -1), (1, -1)][j]; c1 = [(1, 1), (-1, 1), (-1, -1), (1, -1)][(j + 1) % 4]
                beam(P, base + R @ Vector((c0[0] * s_, c0[1] * s_, zz)), base + R @ Vector((c1[0] * s_, c1[1] * s_, zz)), .8, "rust")
        P.el("headframe_%d_head" % k); box(P, base + Vector((0, 0, h + 3)), 5, 5, 3, "dark"); cyl(P, base + Vector((0, 0, h + 6)), R @ Vector((1, 0, 0)), 4.5, -1.2, 1.2, "hull", 20)
        P.el("headframe_%d_hoist" % k); beam(P, base + R @ Vector((14, 0, 0)), base + Vector((0, 0, h * .8)), 1.6, "rust"); box(P, base + R @ Vector((18, 0, 6)), 6, 6, 6, "hull", R)
        box(P, base + Vector((0, 0, h + 7.5)), .6, .6, .6, "beacon")
    headframe(1, -60, -235, 58, .6); headframe(2, -540, -110, 52, -.4)                    # just outside the pit edge, clear of the pad view
    P.el("gantry", how="fit"); truss(P, (-125, -15, g + 30), (-560, -470, g + 30), 6, .7, "rust", 9)   # gantry over the pit, from the yard side
    P.el("gantry_piers")
    for t in (0.0, 0.34, 0.67, 1.0):
        p = Vector((-125, -15, 0)).lerp(Vector((-560, -470, 0)), t); zf = ground_at(p.x, p.y); beam(P, (p.x, p.y, zf), (p.x, p.y, g + 27), 2.2, "dark")
    P.el("plant")
    for k, (x, y, hx, hy, hz) in enumerate(((150, -120, 24, 16, 14), (170, -150, 12, 10, 26), (200, -110, 10, 10, 9))):
        box(P, (x, y, ground_at(x, y) + hz), hx, hy, hz, ("hull", "dark", "rust")[k])
    P.el("tanks")                                                                             # r4: each tank its own hull (r3 box missed the base)
    for x, y in ((140, -168), (186, -168)): cyl(P, (x, y, ground_at(x, y)), Z, 6, 0, 18, "white", 20)
    for k, (x, y, r) in enumerate(((-150, 130, 16), (-118, 150, 11), (-180, 160, 9))):
        P.el("dome_%d" % k); dome(P, (x, y, ground_at(x, y) - 3), r, "white", 32, 7, .62)
        P.el("dome_%d_glazing" % k, "decoration", reason="glazing ring hugging the dome base, no separate structure (glow surface)", parent="dome_%d" % k); cyl(P, (x, y, ground_at(x, y) - 3), Z, r + .3, 0, 2.4, "glass", 32, False)
    P.el("flood_masts")
    for x, y in ((-120, -40), (-205, -300), (-470, -60), (-330, -505), (-120, -380)):
        z0 = ground_at(x, y); cyl(P, (x, y, z0), Z, .7, 0, 30, "dark", 8); box(P, (x, y, z0 + 30.8), 2.4, .6, .8, "lamp")
    P.el("antenna_mast"); cyl(P, (-240, 60, ground_at(-240, 60)), Z, 1.2, 0, 82, "dark", 10); box(P, (-240, 60, ground_at(-240, 60) + 83), .8, .8, .8, "beacon")
    P.el("haul_trucks")
    for x, y in ((-330, -270), (-300, -240)): box(P, (x, y, ground_at(x, y) + 3.5), 7, 4, 3.5, "amber")       # haul trucks ON the pit floor (r3 fix: r0 floated 30 m)
    P.obj("Depth_Structures"); PARTS.append(P)
# ---------------------------------------------------------------- sky, sun, cameras
def setup_sky(sun_az):
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: o.hide_render = True
    sun = Vector((math.sin(math.radians(sun_az)) * math.cos(math.radians(SUN_EL)), math.cos(math.radians(sun_az)) * math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL))))
    sd = bpy.data.lights.new("Depth_Sun", "SUN"); sd.angle = math.radians(1.11 if KIND == "agri" else .83); sd.color = (1, .82, .66)
    so = bpy.data.objects.new("Depth_Sun", sd); scn.collection.objects.link(so); so.rotation_euler = (-sun).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("Depth_World"); scn.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); wo = nt.nodes.new("ShaderNodeOutputWorld")
    if KIND == "agri":
        sd.energy = 1.9; sky = nt.nodes.new("ShaderNodeTexSky"); types = [e.identifier for e in sky.bl_rna.properties["sky_type"].enum_items]
        sky.sky_type = next(t for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING") if t in types)
        sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = (math.pi / 2 - math.radians(sun_az)) % (2 * math.pi)
        if hasattr(sky, "sun_size"): sky.sun_size = math.radians(1.11)
        bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = .18; nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], wo.inputs[0])
    else:
        sd.energy = 6.0; tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 160
        nm = nt.nodes.new("ShaderNodeVectorMath"); nm.operation = "NORMALIZE"; nt.links.new(tc.outputs["Generated"], nm.inputs[0]); nt.links.new(nm.outputs[0], vo.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .05; mr.inputs["From Max"].default_value = 0.0; nt.links.new(vo.outputs["Distance"], mr.inputs["Value"])
        sc = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sc.inputs[0])
        pw_ = nt.nodes.new("ShaderNodeMath"); pw_.operation = "POWER"; nt.links.new(sc.outputs[0], pw_.inputs[0]); pw_.inputs[1].default_value = 9.0
        m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(mr.outputs[0], m1.inputs[0]); nt.links.new(pw_.outputs[0], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; nt.links.new(m1.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = 40.0
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(m2.outputs[0], em.inputs["Strength"]); nt.links.new(em.outputs[0], wo.inputs[0])
    return sun
def gas_giant(az):                                                                      # proxy at 60 km with the exact angular size
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(GG_EL)), math.cos(math.radians(az)) * math.cos(math.radians(GG_EL)), math.sin(math.radians(GG_EL))))
    D_ = 60000.0; r = D_ * math.tan(math.radians(GG_D / 2)); c = d * D_
    m = bpy.data.materials.new("P_GasGiant"); nt, out = nodes(m); tc = N(nt, "ShaderNodeTexCoord"); sep = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Object"], sep.inputs[0])
    nz = tnoise(nt, 2.4, 6, tc.outputs["Object"]); v = mathn(nt, "ADD", mathn(nt, "MULTIPLY", sep.outputs["Z"], 3.2), mathn(nt, "MULTIPLY", nz, .32))
    col = ramp(nt, mathn(nt, "FRACT", v), [(0, (.52, .44, .32)), (.2, (.66, .58, .44)), (.4, (.40, .30, .19)), (.55, (.30, .36, .35)), (.75, (.58, .48, .34)), (1, (.52, .44, .32))])
    b = N(nt, "ShaderNodeBsdfPrincipled"); L(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .85; L(nt, b.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("gg"); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.0); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); ob = bpy.data.objects.new("Depth_GasGiant", me); C_NEW.objects.link(ob)
    tilt = Matrix.Rotation(math.radians(70), 4, "X") @ Matrix.Rotation(math.radians(-15), 4, "Y")
    ob.matrix_world = Matrix.Translation(c) @ (d.to_track_quat("Z", "Y").to_matrix().to_4x4()) @ tilt @ Matrix.Scale(r, 4)
    rm = bpy.data.materials.new("P_Ring"); nt, out = nodes(rm); tc = N(nt, "ShaderNodeTexCoord"); vl = N(nt, "ShaderNodeVectorMath", operation="LENGTH"); L(nt, tc.outputs["Object"], vl.inputs[0])
    dens = ramp(nt, mathn(nt, "SINE", mathn(nt, "MULTIPLY", vl.outputs["Value"], 31.0)), [(0, (.3, .3, .3)), (1, (.95, .95, .95))])
    sc = N(nt, "ShaderNodeSeparateColor"); L(nt, dens, sc.inputs[0]); df = N(nt, "ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (.78, .7, .58, 1)
    tr = N(nt, "ShaderNodeBsdfTransparent"); mx = N(nt, "ShaderNodeMixShader"); L(nt, mathn(nt, "MULTIPLY", sc.outputs[0], .9), mx.inputs[0]); L(nt, tr.outputs[0], mx.inputs[1]); L(nt, df.outputs[0], mx.inputs[2]); L(nt, mx.outputs[0], out.inputs[0])
    import bmesh as bm_; b2 = bm_.new(); vs = [b2.verts.new((math.cos(2 * math.pi * i / 192) * rr, math.sin(2 * math.pi * i / 192) * rr, 0)) for rr in (2.15, 1.38) for i in range(192)]
    for i in range(192): b2.faces.new((vs[i], vs[(i + 1) % 192], vs[192 + (i + 1) % 192], vs[192 + i]))
    rme = bpy.data.meshes.new("ring"); b2.to_mesh(rme); b2.free(); rme.materials.append(rm); ro = bpy.data.objects.new("Depth_Ring", rme); C_NEW.objects.link(ro)
    ro.matrix_world = Matrix.Translation(c) @ (d.to_track_quat("Z", "Y").to_matrix().to_4x4()) @ tilt @ Matrix.Scale(r, 4)    # ring normal = pole (object Z)
    return d
def keepout():                                                                          # approach corridor and descent column must stay clear
    hits = 0
    for o in C_NEW.objects:
        if o.type != "MESH" or o.name in ("Depth_Terrain", "Depth_FarRange", "Depth_River", "Depth_GasGiant", "Depth_Ring"): continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if (abs(p.x) < 30 and -320 < p.y < 30 and p.z < 140) or (abs(p.x) < 16 and abs(p.y) < 16): hits += 1
    X, Y, Z = H["grid"]; m = (np.abs(X) < 30) & (Y > -320) & (Y < 30); terr = float((Z[m] - PAD_Z).max())
    return hits, terr
# ---------------------------------------------------------------- build
PARTS = []
build_terrain(); (agri_structures if KIND == "agri" else mine_structures)()
SUN_AZ = -140.0 if KIND == "agri" else 70.0; sun = setup_sky(SUN_AZ)               # port-local azimuth is free (frame not defined yet)
gg = gas_giant(SUN_AZ - 180.0) if KIND == "mine" else None                             # giant opposite the sun, as in sky-geometry
if KIND == "mine":                                                                      # faint giant-shine from the giant's side
    fd = bpy.data.lights.new("Depth_GiantShine", "SUN"); fd.energy = .12; fd.color = (.9, .78, .6); fo = bpy.data.objects.new("Depth_GiantShine", fd); scn.collection.objects.link(fo)
    fo.rotation_euler = (-gg).to_track_quat("-Z", "Y").to_euler()
hits, terr = keepout()
# r3: 石脊 keeps the delivered rocky VistaRidges (they rise out of the new terrain and read better in the default north chase view);
# only the flat VistaGround is replaced there. 青禾 still replaces its smooth VistaHills + VistaGround.
OLD = [o for o in bpy.data.objects if o.name.startswith(("SM_AGP005_VistaHills", "SM_AGP005_VistaGround", "SM_AGP005B_VistaGround"))]
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.cycles.max_bounces = 4; scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Base Contrast"
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 900, PCT
def cam(name, eye, tgt, hfov):
    cd = bpy.data.cameras.new(name); cd.angle = math.radians(hfov); cd.clip_start = .1; cd.clip_end = 120000
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob); ob.location = eye; ob.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); return ob
EYE = PAD_Z + .45 + 1.7
if KIND == "agri":
    VIEWS = {"V1_stand": cam("V1", (24, -2, EYE), (180, 900, 120), 84), "V2_approach": cam("V2", (0, -430, 150), (130, 300, 10), 74),
             "V3_valley": cam("V3", (760, -420, 30), (70, 40, -20), 72)}             # low pass over the valley, looking back at the terrace
else:
    az1 = math.radians(-118); VIEWS = {"V1_stand": cam("V1", (-50, -55, EYE), (-50 + math.sin(az1) * 100, -55 + math.cos(az1) * 100, EYE + 10.5), 100),
                      "V2_approach": cam("V2", (0, -430, 150), (-200, -120, -40), 70), "V3_pit": cam("V3", (-57, -67, EYE), (-360, -320, -170), 84)}
meta = {"kind": KIND, "sunElevation_deg": SUN_EL, "sunAzimuth_deg_portLocal": SUN_AZ, "approachKeepOutVertexHits": hits, "terrainUnderApproachMax_m": round(terr, 2),
        "replacedVista": [o.name for o in OLD], "gasGiant": ({"elevation_deg": GG_EL, "angularDiameter_deg": GG_D} if gg is not None else None), "renders": []}
def r2_extras(ko):
    """r2 (Codex MAIN-167 feedback): in-game-like chase camera (current vs concept, K-01 proxy on the pad), SUGGESTED collision
    proxies for the new structures, TRIANGLE-level keep-out check (approach corridor + descent column) and OBJ export."""
    chases = {"chase": cam("R2c", (0, -36, 8.5), (0, 30, .5), 75)}
    if KIND == "mine":                                                               # r3: default chase looks north (yard); also turned to the pit
        pd_ = Vector((-330, -270, 0)).normalized(); chases["chasepit"] = cam("R2cp", tuple(-pd_ * 36 + Vector((0, 0, 8.5))), tuple(pd_ * 60 + Vector((0, 0, -3))), 75)
    for state in ("current", "concept"):
        for o in OLD: o.hide_render = (state == "concept")
        for o in C_NEW.objects: o.hide_render = (state == "current") and o.name not in ("Depth_GasGiant", "Depth_Ring")
        for ck, chase in chases.items():
            scn.camera = chase; scn.render.filepath = os.path.join(OUT, "%s_R2_%s_%s.png" % (KIND, ck, state)); bpy.ops.render.render(write_still=True); print("R2", KIND, ck, state)
    for o in OLD: o.hide_render = True
    for o in C_NEW.objects: o.hide_render = False
    Pz = []
    def ob(n, c, h, ax=(1, 0, 0), az=(0, 0, 1)): Pz.append({"name": n, "centre": [round(float(x), 3) for x in c], "half": [round(float(x), 3) for x in h], "axisX": list(ax), "axisZ": list(az)})
    g = PAD_Z
    def along(n, a_, b_, w, hgt):
        a_, b_ = Vector(a_), Vector(b_); d = (b_ - a_); X_ = d.normalized(); Z_ = (Vector((0, 0, 1)) - X_ * X_.z).normalized(); ob(n, (a_ + b_) / 2, (d.length / 2, w, hgt), tuple(X_), tuple(Z_))
    if KIND == "agri":
        ob("silos", (164, 20, g + 22.75), (20.6, 13.6, 22.8)); ob("work_tower", (137, 20, g + 33.5), (7.2, 7.2, 33.5)); ob("loading_tower", (74, 26, g + 19.3), (4.1, 4.1, 19.3))
        along("gallery_1", (137, 20, g + 58), (74, 26, g + 34), 1.8, 1.8); along("gallery_2", (137, 20, g + 52), (190, 80, g + 30), 1.8, 1.8)
        ob("ops_tower", (-75, -112, g + 26.2), (7.7, 7.7, 26.2)); ob("sheds", (-222, -45, g + 11), (32, 27, 11))
        a0, a1 = Vector((330, 260, 0)), Vector((1500, 1300, 0)); along("viaduct_deck", (a0.x, a0.y, g + 7), (a1.x, a1.y, g + 7), 6.2, 2.4)
        n_ = int((a1 - a0).length / 80)
        for i in range(n_ + 1):
            p = a0.lerp(a1, i / n_); zf = ground_at(p.x, p.y); dz = g + 6 - zf
            if dz > 4: ob("viaduct_pier_%02d" % i, (p.x, p.y, zf + dz / 2), (4.6, 4.6, dz / 2))
        for k, (x, y) in enumerate(((-1250, 900), (-1500, 650), (-1700, 300), (-1050, 1250), (-1800, -60))):
            z0 = ground_at(x, y); ob("turbine_tower_%d" % k, (x, y, z0 + 47), (2.4, 2.4, 47)); ob("turbine_rotor_%d" % k, (x, y - 6, z0 + 93), (49, 1.5, 49))
    else:                                                                            # r3: 石脊 structures (positions as mine_structures())
        for n_, (x, y, h) in (("headframe_1", (-60, -235, 58)), ("headframe_2", (-540, -110, 52))):
            z0 = ground_at(x, y); ob(n_, (x, y, z0 + (h + 9) / 2), (25, 25, (h + 9) / 2))
        along("gantry", (-125, -15, g + 30), (-560, -470, g + 30), 4, 4)
        for t in (0.0, 0.34, 0.67, 1.0):
            p = Vector((-125, -15, 0)).lerp(Vector((-560, -470, 0)), t); zf = ground_at(p.x, p.y); ob("gantry_pier_%d" % int(t * 100), (p.x, p.y, (zf + g + 27) / 2), (1.6, 1.6, (g + 27 - zf) / 2))
        for k, (x, y, hx, hy, hz) in enumerate(((150, -120, 24, 16, 14), (170, -150, 12, 10, 26), (200, -110, 10, 10, 9))): ob("plant_%d" % k, (x, y, ground_at(x, y) + hz), (hx + .5, hy + .5, hz))
        ob("tanks", (163, -168, ground_at(163, -168) + 9), (30, 7, 9))
        for k, (x, y, r) in enumerate(((-150, 130, 16), (-118, 150, 11), (-180, 160, 9))): ob("dome_%d" % k, (x, y, ground_at(x, y) - 3 + r * .31 + 1.2), (r + .5, r + .5, r * .31 + 1.2))
        for k, (x, y) in enumerate(((-120, -40), (-205, -300), (-470, -60), (-330, -505), (-120, -380))):
            z0 = ground_at(x, y); ob("flood_mast_%d" % k, (x, y, z0 + 15.8), (2.5, 1, 15.8))
        ob("antenna_mast", (-240, 60, ground_at(-240, 60) + 42), (1.5, 1.5, 42))
        for k, (x, y) in enumerate(((-330, -270), (-300, -240))): ob("haul_truck_%d" % k, (x, y, ground_at(x, y) + 3.5), (7.5, 4.5, 3.5))
    json.dump(Pz, open(os.path.join(OUT, "proxies_%s.json" % KIND), "w"), indent=1)
    V, F = [], []
    for p in Pz:
        X_ = Vector(p["axisX"]).normalized(); Z_ = Vector(p["axisZ"]).normalized(); Y_ = Z_.cross(X_); c = Vector(p["centre"]); h = p["half"]; b0 = len(V)
        V += [c + X_ * (sx * h[0]) + Y_ * (sy * h[1]) + Z_ * (sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        F += [tuple(b0 + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    pm = bpy.data.meshes.new("R2_proxies"); pm.from_pydata([tuple(v) for v in V], [], F); po = bpy.data.objects.new("R2_proxies", pm); scn.collection.objects.link(po)
    PMt = bpy.data.materials.new("Proxy_overlay"); PMt.use_nodes = True; nt = PMt.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial")
    e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (1.0, .12, .08, 1); e_.inputs[1].default_value = 1.2; t_ = nt.nodes.new("ShaderNodeBsdfTransparent")
    m_ = nt.nodes.new("ShaderNodeMixShader"); m_.inputs[0].default_value = .38; nt.links.new(t_.outputs[0], m_.inputs[1]); nt.links.new(e_.outputs[0], m_.inputs[2]); nt.links.new(m_.outputs[0], o_.inputs[0])
    pm.materials.append(PMt)
    scn.camera = bpy.data.objects["R1s"]; scn.render.filepath = os.path.join(OUT, "%s_R2_proxy_sketch.png" % KIND); bpy.ops.render.render(write_still=True); print("R2", KIND, "proxy")
    po.hide_render = True
    # triangle-level keep-out (only the new objects); boxes start 0.6 m above the pad top so ground at pad level is not counted
    def wt(o):
        me = o.data; me.calc_loop_triangles(); Mw = np.array(o.matrix_world); Vv = np.array([v.co[:] for v in me.vertices]) @ Mw[:3, :3].T + Mw[:3, 3]
        return Vv[np.array([t.vertices[:] for t in me.loop_triangles])]
    def tri_box_hits(T, c, h, eps=1e-6):
        h = np.asarray(h, float) - eps; v = T - np.asarray(c, float); hit = np.ones(len(T), bool)
        for k in range(3): hit &= (v[:, :, k].min(1) <= h[k]) & (v[:, :, k].max(1) >= -h[k])
        e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1]); hit &= np.abs((n * v[:, 0]).sum(1)) <= (np.abs(n) * h).sum(1)
        for ei in e:
            for k in range(3):
                ax = np.cross(ei, np.eye(3)[k]); p = np.einsum("nij,nj->ni", v, ax); r = (np.abs(ax) * h).sum(1); hit &= (p.min(1) <= r) & (p.max(1) >= -r)
        return int(hit.sum())
    z0_, z1_ = -1.05, 140.0
    BOX = {"approach_corridor": ((0, -145, (z0_ + z1_) / 2), (30, 175, (z1_ - z0_) / 2)), "descent_column": ((0, 0, (z0_ + z1_) / 2), (16, 16, (z1_ - z0_) / 2))}
    res = {}
    for o in [o for o in C_NEW.objects if o.type == "MESH" and o.name not in ("Depth_GasGiant", "Depth_Ring", "Depth_FarRange")] + [po]:
        T = wt(o); res[o.name] = {"triangles": int(len(T)), **{k: tri_box_hits(T, c, h) for k, (c, h) in BOX.items()}}
        if o.name in ("Depth_Structures", "R2_proxies"): write_obj_tris(os.path.join(OUT, "%s_%s.obj" % (KIND, o.name)), T, "%s %s, port-local metres as the delivered port .blend (X, Y ground plane, Z up; pad top -1.65)" % (KIND, o.name))
        if o.name == "Depth_Terrain":
            cen = T.mean(1); sel = np.hypot(cen[:, 0], cen[:, 1]) < 1500; write_obj_tris(os.path.join(OUT, "%s_Depth_Terrain_r1500.obj" % KIND), T[sel], "terrain triangles within 1.5 km, same frame")
    json.dump({"boxes": {k: {"centre": c, "half": h} for k, (c, h) in BOX.items()}, "results": res}, open(os.path.join(OUT, "%s_r2_keepout.json" % KIND), "w"), indent=1)
    print("R2_KEEPOUT", json.dumps(res))
def write_obj_tris(path, T, header):
    with open(path, "w") as f:
        f.write("# %s\n" % header)
        for t in T:
            for p in t: f.write("v %.3f %.3f %.3f\n" % tuple(p))
        for i in range(len(T)): f.write("f %d %d %d\n" % (3 * i + 1, 3 * i + 2, 3 * i + 3))
def round1():
    """ART-GP-006 round 1 sheets: K-01 + people for scale, plan in flat layer colours (A pad / collision as delivered,
    B near exterior <= 300 m, C mid terrain / facilities, D far landform >= 3 km), sketch / close / above / side-rear views,
    and a terrain profile through the pad for the section sheet."""
    for o in OLD: o.hide_render = True
    for o in C_NEW.objects: o.hide_render = False
    def flatm(n, rgb, glow=0.0):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .8
        if glow: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = glow
        return m
    K = flatm("K01_proxy", (.95, .42, .08)); HU = flatm("Human_proxy", (.95, .9, .2)); HU.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.95, .9, .2, 1)
    HU.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .6
    w_, l_, h_ = 6.4, 11.55, 2.87; V_ = [(-w_, -l_, -h_), (w_, -l_, -h_), (w_, l_ * .55, -h_), (-w_, l_ * .55, -h_), (-w_ * .8, -l_, h_), (w_ * .8, -l_, h_), (w_ * .5, l_ * .2, h_), (-w_ * .5, l_ * .2, h_), (0, l_, -h_ * .2)]
    F_ = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (3, 7, 4, 0), (2, 6, 8), (6, 7, 8), (7, 3, 8), (3, 2, 8)]
    me = bpy.data.meshes.new("k01"); me.from_pydata(V_, [], F_); me.materials.append(K); ko = bpy.data.objects.new("R1_K01", me); scn.collection.objects.link(ko); ko.location = (0, -.9, -1.65 + h_)
    for (hx, hy) in ((12.6, 3.0), (13.4, 2.4), (22, -4)):
        bpy.ops.mesh.primitive_cylinder_add(radius=.25, depth=1.4, location=(hx, hy, -1.65 + .7)); bpy.context.active_object.data.materials.append(HU)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=(hx, hy, -1.65 + 1.62)); bpy.context.active_object.data.materials.append(HU)
    if KIND == "agri":
        V1 = {"R1_sketch": cam("R1s", (-700, -950, 430), (160, 260, 0), 60), "R1_close": cam("R1c", (44, -40, 5), (10, 6, 1.5), 42),
              "R1_above": cam("R1a", (220, -320, 1450), (160, 160, 0), 60), "R1_siderear": cam("R1r", (950, 1150, 320), (40, 40, 0), 55)}
        OC, OS = (150.0, 100.0), 1600.0
    else:
        V1 = {"R1_sketch": cam("R1s", (500, -900, 420), (-220, -180, -40), 60), "R1_close": cam("R1c", (40, -45, 5), (8, 2, 1.5), 42),
              "R1_above": cam("R1a", (-150, -500, 1450), (-200, -150, 0), 60), "R1_siderear": cam("R1r", (-1000, 700, 320), (-150, -150, -40), 55)}
        OC, OS = (-150.0, -120.0), 1600.0
    for k, ob in V1.items():
        scn.camera = ob; scn.render.filepath = os.path.join(OUT, "%s_%s.png" % (KIND, k)); bpy.ops.render.render(write_still=True); print("R1", KIND, k)
    r2_extras(ko)
    # plan in flat layer colours
    LM = {"A": flatm("L_A", (.16, .3, .62), .25), "B": flatm("L_B", (.85, .45, .08), .25), "C": flatm("L_C", (.22, .4, .14), .2), "D": flatm("L_D", (.12, .5, .48), .2)}
    for l in [o for o in bpy.data.objects if o.type == "LIGHT" and not o.hide_render]: l.data.energy *= .45     # flat diagram: less sun, less sky
    if scn.world and scn.world.node_tree.nodes.get("Background"): scn.world.node_tree.nodes["Background"].inputs["Strength"].default_value *= .3
    for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]:
        n = o.name; me = o.data
        if n.startswith(("R1_", "Depth_GasGiant", "Depth_Ring")) or o.data.materials and o.data.materials[0] in (K, HU): continue
        if n.startswith(("SM_AGP005_", "SM_AGP005B_")) and "Vista" not in n: lay = "A"
        elif "Vista" in n: lay = None                                                     # r3: delivered vista split by distance like new structures
        elif n == "Depth_FarRange": lay = "D"
        elif n == "Depth_River": lay = "C"
        else: lay = None
        me.materials.clear()
        if lay: me.materials.append(LM[lay]); continue
        for L_ in ("B", "C", "D"): me.materials.append(LM[L_])
        cut = (300.0, 1e9) if (n == "Depth_Structures" or "Vista" in n) else (-1.0, 3000.0)   # structures / vista: B <= 300 m < C; terrain: C < 3 km <= D
        me.polygons.foreach_set("material_index", [0 if (o.matrix_world @ p.center).xy.length <= cut[0] else (1 if (o.matrix_world @ p.center).xy.length < cut[1] else 2) for p in me.polygons])
    oc = bpy.data.cameras.new("R1top"); oc.type = "ORTHO"; oc.ortho_scale = OS; oc.clip_start = 1; oc.clip_end = 20000; ot = bpy.data.objects.new("R1top", oc); scn.collection.objects.link(ot)
    ot.location = (OC[0], OC[1], 5000); ot.rotation_euler = (0, 0, 0); scn.camera = ot
    scn.render.filepath = os.path.join(OUT, "%s_R1_plan_layers.png" % KIND); bpy.ops.render.render(write_still=True); print("R1", KIND, "plan")
    # terrain profile through the pad: two half-lines (agri: rise side 150 deg / drop side 5 deg; mine: pit side -133 deg / yard side 45 deg)
    angs = (150.0, 5.0) if KIND == "agri" else (-133.0, 45.0)
    prof = {}
    for ang in angs:
        rr = np.arange(0, 9001, 10.0); X_ = rr * math.cos(math.radians(ang)); Y_ = rr * math.sin(math.radians(ang)); prof[str(ang)] = {"r_m": rr.tolist(), "z_m": height(X_, Y_).round(2).tolist()}
    refs = {o.name: [[round(x, 2) for x in (o.matrix_world @ Vector(c))] for c in (o.bound_box[0], o.bound_box[6])] for o in bpy.data.objects if o.name.startswith("REF_") and o.type == "MESH"}
    feats = []
    for o in C_NEW.objects:
        if o.name == "Depth_Structures":
            zs = [(o.matrix_world @ v.co) for v in o.data.vertices]
            for nm, (x, y, rad) in {"粮仓 / 工作塔": (150, 20, 40), "塔台": (-75, -112, 12), "高架桥": (900, 760, 700)}.items() if KIND == "agri" else \
                                  {"井架 1": (-60, -235, 20), "井架 2": (-540, -110, 20), "输送桥": (-340, -240, 330), "加工楼": (170, -130, 50)}.items():
                sel = [p for p in zs if math.hypot(p.x - x, p.y - y) < rad]
                if sel: feats.append({"name": nm, "x": x, "y": y, "r_m": round(math.hypot(x, y), 1), "zTop_m": round(max(p.z for p in sel), 1), "zBase_m": round(min(p.z for p in sel), 1)})
    json.dump({"kind": KIND, "ortho": {"centre": OC, "scale_m": OS, "resolution": [1600, 900], "note": "camera above looking down: image x = +X, image up = +Y"},
               "profile": prof, "profileAngles_deg": angs, "refBoxes": refs, "features": feats, "padTop_m": -1.65, "eye_m": 1.7,
               "layers": {"A": "delivered pad, fence, desk, guides (+ Codex's 6 UBox collision) - unchanged", "B": "near exterior within 300 m: delivered near vista + new near facilities",
                          "C": "mid terrain and facilities 300 m - 3 km", "D": "far landform beyond 3 km (LOD / proxy)"}},
              open(os.path.join(OUT, "%s_r1.json" % KIND), "w", encoding="utf-8"), ensure_ascii=False)
def write_surface_obj(path, groups, header):
    """Indexed triangulated OBJ, one 'o' group per chunk (vertices shared inside a chunk, repeated with identical values on
    both sides of a seam). Returns {id: [first triangle, end)}."""
    rng_, t, vb = {}, 0, 1
    with open(path, "w", encoding="utf-8") as f:
        f.write("# %s\n" % header)
        for gid, Vg, Tg in groups:
            f.write("o %s\n" % gid); f.write("".join("v %.3f %.3f %.3f\n" % tuple(p) for p in Vg))
            f.write("".join("f %d %d %d\n" % (a_ + vb, b_ + vb, c_ + vb) for a_, b_, c_ in Tg)); vb += len(Vg); rng_[gid] = [t, t + len(Tg)]; t += len(Tg)
    return rng_
def r4():
    """MAIN-169: per-part collision map for the new port structures + the terrain as its own chunked collision surface."""
    CT = json.loads(open(OPT["contract"], "rb").read().decode("utf-8-sig")); P = PARTS[0]
    place = next(p for p in CT["places"] if p["id"] == {"agri": "agri_surface", "mine": "mine_surface"}[KIND])
    keep = {"%s_%d" % (v["kind"], i): (v["min"], v["max"]) for i, v in enumerate(place["newSolidExclusionVolumesBlenderM"])}
    keep["approach_corridor_r2"] = ((-30, -320, -1.05), (30, 30, 140.0)); keep["descent_column_r2"] = ((-16, -16, -1.05), (16, 16, 140.0))
    rows = pt.derive(P, "surface005"); hulls = pt.Hulls(rows); parts, PT = pt.check(P, rows, hulls, "surface005", keep)
    V = np.asarray(P.V, float)
    groups = [(e["id"], [[V[f[0]], V[f[i]], V[f[i + 1]]] for p in e["prims"] for f in P.F[p["f0"]:p["f1"]] for i in range(1, len(f) - 1)]) for e in P.E]
    rng_ = pt.write_obj_groups(os.path.join(OUT, "%s_structures.obj" % KIND), groups, "ART-GP-006 r4 %s new structures, port-local Blender metres (surface005: X, Y ground, Z up; pad top -1.655), one 'o' group per part" % KIND)
    prng = pt.write_obj_groups(os.path.join(OUT, "%s_proxies.obj" % KIND), [(r["id"], PT[r["id"]]) for r in rows], "ART-GP-006 r4 %s collision proposals (box / exact convex hull triangles), same frame, full float64 (MAIN-171 hull fix)" % KIND, full=True)
    for pr_ in parts: pr_["triangleRangeInStructuresObj"] = rng_[pr_["id"]]
    for r in rows: r["triangleRangeInProxiesObj"] = prng[r["id"]]
    SV = np.unique(np.concatenate([V[p["v0"]:p["v1"]] for e in P.E if e["role"] == "solid" for p in e["prims"]]), axis=0); dist = pt.outside_any(rows, hulls, SV)
    # ---- terrain: the visible triangles are the collision; 4 x 4 grid chunks (FarRange 8 angular sectors), seams share vertices
    surf_rows, surf_parts, sgroups = [], [], []
    for name, splits, pid in (("Depth_Terrain", (4, 4), "terrain_grid"), ("Depth_FarRange", (1, 8), "terrain_far_range"), ("Depth_River", (1, 1), "river_surface")):
        if name not in C_NEW.objects: continue                                             # 石脊 has no river
        o = C_NEW.objects[name]; me = o.data; me.calc_loop_triangles(); Mw = np.array(o.matrix_world)
        VV = np.array([v.co[:] for v in me.vertices]) @ Mw[:3, :3].T + Mw[:3, 3]; TT = np.array([t.vertices[:] for t in me.loop_triangles]); PI = np.array([t.polygon_index for t in me.loop_triangles])
        if name == "Depth_River": nx_, ny_ = 2, 2
        else: ny_, nx_ = (H["grid"][2].shape if name == "Depth_Terrain" else (70, 1081))
        row_, col_ = PI // (nx_ - 1), PI % (nx_ - 1); er = np.linspace(0, ny_ - 1, splits[0] + 1).astype(int); ec = np.linspace(0, nx_ - 1, splits[1] + 1).astype(int)
        ids, hitsum = [], {k: 0 for k in keep}
        for a_ in range(splits[0]):
            for b_ in range(splits[1]):
                sel = (row_ >= er[a_]) & (row_ < er[a_ + 1]) & (col_ >= ec[b_]) & (col_ < ec[b_ + 1]); Tg = TT[sel]
                if not len(Tg): continue
                u, inv = np.unique(Tg, return_inverse=True); gid = "%s_r%d_c%d" % (pid, a_, b_) if name != "Depth_River" else pid
                sgroups.append((gid, VV[u], inv.reshape(-1, 3))); ids.append(gid)
                for k, (lo, hi) in keep.items(): hitsum[k] += int(pt.tri_box_hits(VV[Tg], np.add(lo, hi) / 2, np.subtract(hi, lo) / 2).sum())
                surf_rows.append(dict(id=gid, name=gid, partIds=[pid], shape="triangleSurface", source="%s_surface.obj group '%s'" % (KIND, gid), triangles=int(len(Tg)), units="m",
                                      sourceFrame="surface005", ueHint="complex-as-simple landscape/static collision; identical triangles to the visible chunk"))
        surf_parts.append(dict(id=pid, collisionRole="surface", strategy="visible-triangles", collisionIds=ids, triangles=int(len(TT)), chunks=len(ids),
                               boundsSiteM=[pt._r(VV.min(0), 3), pt._r(VV.max(0), 3)], keepoutTriangleHits=hitsum,
                               note={"terrain_grid": "5 m cells within +-650 m, geometric spacing to 4.5 km; chunk seams are shared grid lines (identical vertices)",
                                     "terrain_far_range": "4.3-18 km ring 0.5 m under the grid where they overlap (concept trick); the production terrain slice merges both into one seamless chunked surface",
                                     "river_surface": "valley water plane (PAD_Z - 99 m), visible only where the valley floor dips below it"}[pid]))
    srng = write_surface_obj(os.path.join(OUT, "%s_surface.obj" % KIND), sgroups, "ART-GP-006 r4 %s terrain collision surface = visible terrain triangles, chunked; port-local Blender metres" % KIND)
    for r in surf_rows: r["triangleRangeInSurfaceObj"] = srng[r["id"]]
    s = {"place": place["id"], "structureTriangles": int(sum(len(T) for _, T in groups)), "parts": len(P.E) + len(surf_parts),
         "partsByRole": {"solid": sum(1 for e in P.E if e["role"] == "solid"), "surface": len(surf_parts), "decoration": sum(1 for e in P.E if e["role"] == "decoration")},
         "proxies": len(rows), "proxiesByShape": {k: sum(1 for r in rows if r["shape"] == k) for k in ("box", "convex", "triangleSurface")}, "surfaceChunks": len(surf_rows),
         "solidCoverage": {"faceSamples": sum(p["coverage"]["samples"] for p in parts if "coverage" in p), "outsideOwnProxies": sum(p["coverage"]["outsideOwnProxies"] for p in parts if "coverage" in p),
                           "maxOutsideM": max([p["coverage"]["maxOutsideM"] for p in parts if "coverage" in p] or [0])},
         "solidVerticesVsAllProxies": {"unique": int(len(SV)), **{str(t): int((dist > t).sum()) for t in (.001, .05, .25, 1.0)}, "maxM": round(float(dist.max()), 4)},
         "decorationMaxProudM": max([p["maxProudOfSolidProxiesM"] for p in parts if p["collisionRole"] == "decoration"] or [0]),
         "meshKeepoutTriangleHits": {k: sum(p["keepoutTriangleHits"][k] for p in parts) for k in keep},
         "surfaceKeepoutTriangleHits": {k: sum(p["keepoutTriangleHits"][k] for p in surf_parts) for k in keep},
         "proxyKeepoutHits": {k: [r["id"] for r in rows if r["keepoutHits"][k]] for k in keep},
         "openStructures": {r["id"]: r["openStructure"] for r in rows if "openStructure" in r}, "airShareNonExact": {r["id"]: r["airShare"] for r in rows if "airShare" in r},
         "notMapped": "delivered ART-GP-005/005B pieces (pad, fence, desk, guides, VistaFarm / VistaYard, mine VistaRidges) keep their delivered status and Codex's six UBox contacts"}
    json.dump(pt.public(rows) + surf_rows, open(os.path.join(OUT, "proxies_%s.json" % KIND), "w"), indent=1)
    json.dump({"site": place["id"], "sourceFrame": "surface005", "units": "m", "structuresObj": "%s_structures.obj" % KIND, "proxiesObj": "%s_proxies.obj" % KIND,
               "surfaceObj": "%s_surface.obj" % KIND, "proxies": "proxies_%s.json" % KIND, "keepoutVolumes": {k: {"min": list(lo), "max": list(hi)} for k, (lo, hi) in keep.items()},
               "summary": s, "parts": parts + surf_parts}, open(os.path.join(OUT, "%s_collision-map.json" % KIND), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("PORT_R4", KIND, json.dumps({k: s[k] for k in ("proxies", "surfaceChunks", "solidCoverage", "solidVerticesVsAllProxies", "decorationMaxProudM", "meshKeepoutTriangleHits",
                                                       "surfaceKeepoutTriangleHits", "proxyKeepoutHits")}))
if "r4" in OPT:
    r4(); print("PORT_R4_DONE"); raise SystemExit(0)
if "r1" in OPT:
    round1(); print("PORT_R1_DONE"); raise SystemExit(0)
for state in ("current", "concept"):
    for o in OLD: o.hide_render = (state == "concept")
    for o in C_NEW.objects:
        keep = o.name in ("Depth_GasGiant", "Depth_Ring")
        o.hide_render = (state == "current") and not keep
    for k, ob in VIEWS.items():
        scn.camera = ob; fp = os.path.join(OUT, "%s_%s_%s.png" % (KIND, state, k)); scn.render.filepath = fp; bpy.ops.render.render(write_still=True)
        meta["renders"].append(os.path.basename(fp)); print("PORT", KIND, state, k)
json.dump(meta, open(os.path.join(OUT, "%s_meta.json" % KIND), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for o in OLD: o.hide_render = True
for o in C_NEW.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "%s_depth_concept.blend" % KIND), compress=True, copy=True)
print("PORT_DONE", json.dumps({k: meta[k] for k in ("approachKeepOutVertexHits", "terrainUnderApproachMax_m")}))
