# ART-GP-005 first batch (Claude): visual modules for the first surface port, 青禾地表港 (agri_surface), built against Codex's
# MAIN-155 graybox interface (ArtRequests "ART-GP-005 首港灰盒技术接口", WayfarerSurfacePort.cpp, read-only). Four kinds only:
# floor visual module, service-desk exterior, boarding / freight floor guidance, outer agricultural silhouettes. Every mesh is
# NoCollision visual dressing over Codex's runtime UBoxComponents; nothing here moves a waypoint, box or interaction anchor.
# Space: Blender X = UE +Y (boarding side), Y = UE +X (K-01 nose), Z up, metres; port-local origin = ship reference origin.
# FBX: Tools/convert_meshes.py convention (mesh rotated RZ, axis_forward -Y, up Z), so UE cm = 100 * (B.y, B.x, B.z).
# Usage: blender -b --factory-startup --python build_agp005.py -- <staging dir> <work dir>
import bpy, bmesh, sys, os, json, math, hashlib
import numpy as np
from collections import defaultdict
from mathutils import Vector, Matrix
_A = sys.argv[sys.argv.index("--") + 1:]                       # optional 3rd arg: texture dir (a fix batch reuses the delivered textures)
STAGE, WORK = [os.path.abspath(p) for p in _A[:2]]; TEX = os.path.abspath(_A[2]) if len(_A) > 2 else os.path.join(STAGE, "textures")
for d in ("fbx", "data", "source"): os.makedirs(os.path.join(STAGE, d), exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene
def U2B(X, Y, Z=0.0): return Vector((Y / 100.0, X / 100.0, Z / 100.0))
# ---------------------------------------------------------------- Codex interface (UE cm, port-local), copied verbatim
IFACE = {"floorZ": -165.5, "pad": {"center": [0, 0, -190.5], "half": [7000, 6000, 25]},
         "fences": {"North": {"center": [7000, 0, -65], "half": [25, 6000, 100]}, "South": {"center": [-7000, 0, -65], "half": [25, 6000, 100]},
                    "East": {"center": [0, 6000, -65], "half": [7000, 25, 100]}, "West": {"center": [0, -6000, -65], "half": [7000, 25, 100]}},
         "service": {"center": [520, 1200, -70], "half": [35, 40, 95]}, "serviceSample": [483, 1200, 10], "serviceNormal": [-1, 0, 0],
         "stand": [350, 1200, -165.5], "hullMin": [-1243.0001, -641.9717, -163.5], "hullMax": [1067.8, 641.9715, 411.2862],
         "approachStart": [-30000, 0, 12000], "approachAbove": [0, 0, 12000], "reservedBoardingY": [300, 3000], "roverHome": [0, 2800, -163.5]}
GZ = IFACE["floorZ"] / 100.0                                   # -1.655 m
PZ, LZ = GZ + .005, GZ + .006                                  # paint 5 mm, flush lamps 6 mm over the slab (envelope floor is 2 cm)
HMIN, HMAX = U2B(*IFACE["hullMin"]), U2B(*IFACE["hullMax"])
HX0, HX1, HY0, HY1 = HMIN.x, HMAX.x, HMIN.y, HMAX.y              # K-01 flight envelope footprint, x +-6.42, y -12.43..10.68
# K-01 parts that reach the slab (probe_k01_landed.py on the ext5 scene; matches Codex's walk evidence)
GEAR = {"fwd": [(1.41, 2.19), (3.93, 5.08)], "aft": [(3.31, 4.09), (-8.77, -7.62)]}
LIFT = [(5.62, 7.26), (-.95, .95)]                             # freight lift platform on the slab
STAIR_HEEL_Y = (3.26, 3.44)                                    # stair heel pads, x 4.08-5.52
# ---------------------------------------------------------------- materials (slot names are the UE material-instance names)
def lin(c): return tuple(((v / 255) / 12.92) if v / 255 <= .04045 else (((v / 255) + .055) / 1.055) ** 2.4 for v in c)
def img(name, data):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im
IM = {"bc": img("T_AGP005_Concrete_BC.png", False), "n": img("T_AGP005_Concrete_N.png", True), "orm": img("T_AGP005_Concrete_ORM.png", True),
      "pm": img("T_AGP005_PaintMask.png", True)}
SPEC = {}                                                      # slot -> parameters recorded for the install doc / manifest
def _nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); return nt, out
def _vm(nt, op, a, b=None, scale=None):
    n = nt.nodes.new("ShaderNodeVectorMath"); n.operation = op; nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, tuple): n.inputs[1].default_value = b
        else: nt.links.new(b, n.inputs[1])
    if scale is not None:
        if isinstance(scale, float): n.inputs["Scale"].default_value = scale
        else: nt.links.new(scale, n.inputs["Scale"])
    return n.outputs[0]
def _m(nt, op, a, b):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, float): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
def _tex(nt, im, vec=None):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Linear"
    if vec is not None: nt.links.new(vec, t.inputs["Vector"])
    return t
def _concrete_layers(nt):
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    bc, orm, nm = _tex(nt, IM["bc"], uv), _tex(nt, IM["orm"], uv), _tex(nt, IM["n"], uv)
    so = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(orm.outputs["Color"], so.inputs["Color"])
    sn = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(nm.outputs["Color"], sn.inputs["Color"])
    cn = nt.nodes.new("ShaderNodeCombineColor")                          # DirectX map -> Blender (OpenGL) preview: flip green
    nt.links.new(sn.outputs["Red"], cn.inputs["Red"]); nt.links.new(_m(nt, "SUBTRACT", 1.0, sn.outputs["Green"]), cn.inputs["Green"]); nt.links.new(sn.outputs["Blue"], cn.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(cn.outputs["Color"], nmap.inputs["Color"])
    return uv, bc.outputs["Color"], so.outputs["Green"], nmap.outputs["Normal"]
def mat_concrete(name):
    m = bpy.data.materials.new(name); nt, out = _nodes(m); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    uv, bc, rough, nrm = _concrete_layers(nt)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; sv = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vc.outputs["Color"], sv.inputs["Color"])
    f = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", sv.outputs["Red"], .30)), _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", sv.outputs["Green"], .55)))
    nt.links.new(_vm(nt, "SCALE", bc, scale=f), b.inputs["Base Color"]); nt.links.new(rough, b.inputs["Roughness"]); nt.links.new(nrm, b.inputs["Normal"])
    SPEC[name] = {"type": "textured concrete", "BaseColor": "T_AGP005_Concrete_BC (sRGB) on UV0", "Normal": "T_AGP005_Concrete_N (DirectX) on UV0",
                  "ORM": "T_AGP005_Concrete_ORM (linear; R AO, G roughness, B metallic) on UV0",
                  "vertexColour": "optional: BaseColor *= (1 - 0.30*VertexColor.R) * (1 - 0.55*VertexColor.G); R = grime, G = landing scorch"}
    return m
def mat_paint(name, srgb):
    m = bpy.data.materials.new(name); nt, out = _nodes(m); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    uv, bc, rough, nrm = _concrete_layers(nt); tint = lin(srgb)
    pm = _tex(nt, IM["pm"], _vm(nt, "SCALE", uv, scale=2.0)); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(pm.outputs["Color"], sp.inputs["Color"])
    cx = nt.nodes.new("ShaderNodeCombineXYZ")
    for i in range(3): cx.inputs[i].default_value = tint[i]
    paint = _vm(nt, "SCALE", cx.outputs[0], scale=sp.outputs["Green"])
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; sv = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vc.outputs["Color"], sv.inputs["Color"])
    cov = _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, sp.outputs["Red"]), sv.outputs["Red"]))   # wear scaled by VC.R (MAIN-159)
    base = _vm(nt, "ADD", bc, _vm(nt, "SCALE", _vm(nt, "SUBTRACT", paint, bc), scale=cov))          # lerp(concrete, tint*grime, coverage)
    r = _m(nt, "ADD", rough, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", sp.outputs["Blue"], rough), cov))
    nt.links.new(base, b.inputs["Base Color"]); nt.links.new(r, b.inputs["Roughness"]); nt.links.new(nrm, b.inputs["Normal"])
    SPEC[name] = {"type": "floor paint over concrete", "tintLinear": [round(v, 4) for v in tint], "tintSRGB8": list(srgb),
                  "formula": "M = T_AGP005_PaintMask(UV0*2); W = VertexColor.R (wear weight; UE gives 1 where a mesh has no vertex colour); "
                             "C = 1 - (1 - M.R) * W; BaseColor = lerp(ConcreteBC(UV0), Tint*M.G, C); Roughness = lerp(ConcreteORM.G, M.B, C); Normal = ConcreteN(UV0)"}
    return m
def mat_flat(name, srgb, rough=.6, metal=0.0, note=None):
    m = bpy.data.materials.new(name); nt, out = _nodes(m); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    c = lin(srgb); b.inputs["Base Color"].default_value = c + (1,); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    SPEC[name] = {"type": "flat", "baseColorLinear": [round(v, 4) for v in c], "baseColorSRGB8": list(srgb), "roughness": rough, "metallic": metal}
    if note: SPEC[name]["note"] = note
    return m
def mat_unlit(name, lin_rgb, preview=3.0, note=None):
    m = bpy.data.materials.new(name); nt, out = _nodes(m); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(e.outputs[0], out.inputs[0])
    e.inputs["Color"].default_value = tuple(lin_rgb) + (1,); e.inputs["Strength"].default_value = preview
    SPEC[name] = {"type": "unlit (M_Label pipeline, Tint = Emission)", "emissionLinear": list(lin_rgb)}
    if note: SPEC[name]["note"] = note
    return m
def mat_screen(name):
    m = bpy.data.materials.new(name); nt, out = _nodes(m); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Base Color"].default_value = (.010, .022, .026, 1); b.inputs["Roughness"].default_value = .08
    b.inputs["Emission Color"].default_value = (.05, .30, .28, 1); b.inputs["Emission Strength"].default_value = .35
    SPEC[name] = {"type": "screen glass", "baseColorLinear": [.010, .022, .026], "roughness": .08, "emissionLinear": [.05, .30, .28], "emissionStrength": .35,
                  "note": "dark idle glow only; Codex may swap in its own runtime prompt / render target. No baked UI text or buttons."}
    return m
M = {}
M["Concrete"] = mat_concrete("MI_AGP005_Concrete")
M["Yellow"] = mat_paint("MI_AGP005_PaintYellow", (226, 172, 32)); M["White"] = mat_paint("MI_AGP005_PaintWhite", (222, 222, 214))
M["Teal"] = mat_paint("MI_AGP005_PaintTeal", (40, 182, 170)); M["Black"] = mat_paint("MI_AGP005_PaintBlack", (34, 34, 33))
M["LampAmber"] = mat_unlit("MI_AGP005_LampAmber", (.86, .42, .05), note="same values as MI_Ext_LampAmber; may point to it")
M["LampTeal"] = mat_unlit("MI_AGP005_LampTeal", (.08, .70, .62))
M["Steel"] = mat_flat("MI_AGP005_SteelGalv", (150, 152, 154), .42, 1.0)
M["RailYellow"] = mat_flat("MI_AGP005_RailYellow", (226, 172, 32), .5)
M["DeskBody"] = mat_flat("MI_AGP005_DeskBody", (58, 67, 72), .5)
M["DeskTrim"] = mat_flat("MI_AGP005_DeskTrim", (92, 95, 98), .38, .8)
M["Screen"] = mat_screen("MI_AGP005_DeskScreen")
M["Nameplate"] = mat_flat("MI_AGP005_Nameplate", (18, 52, 56), .55, note="blank plate for Codex's runtime text; may point to MI_Sign_PlatePetrol")
M["ServiceTeal"] = mat_flat("MI_AGP005_ServiceTeal", (40, 182, 170), .5, note="desk side service marks (MAIN-159); same hue as the walkway teal")
for k, c, r, mt in (("VGrass", (86, 98, 58), .95, 0), ("VSoil", (84, 66, 48), .97, 0), ("VCropGreen", (62, 96, 40), .9, 0), ("VCropYoung", (98, 122, 52), .9, 0),
                    ("VCropGold", (150, 128, 66), .9, 0), ("VRoad", (124, 120, 112), .95, 0), ("VGlass", (196, 212, 214), .12, 0), ("VFrame", (206, 208, 206), .45, .3),
                    ("VWall", (76, 90, 102), .6, .2), ("VRoof", (48, 50, 54), .55, .3), ("VDoor", (176, 122, 40), .5, 0), ("VSilo", (176, 178, 178), .4, .6),
                    ("VSock", (236, 112, 24), .7, 0), ("VHill", (84, 90, 60), .95, 0)):
    M[k] = mat_flat("MI_AGP005_" + k, c, r, mt)
# ---------------------------------------------------------------- geometry helpers
def _area2(p): return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))   # 2 x signed area, > 0 = CCW
def _clip(subj, clipper):
    """Sutherland-Hodgman: subject polygon clipped by a convex CCW polygon (2D)."""
    out = list(subj)
    for i in range(len(clipper)):
        a, b = clipper[i - 1], clipper[i]; inp, out = out, []
        if not inp: break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j - 1], inp[j]; sp, sq = side(p), side(q)
            if sq >= 0:
                if sp < 0: t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                out.append(q)
            elif sp >= 0: t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
def drop_down(bm, zs, tol=1e-4):
    """MAIN-159 P1: delete downward horizontal faces lying on a support plane (slab / ground): never visible, and they would sit
    coplanar on the floor or ground mesh."""
    kill = [f for f in bm.faces if f.normal.z < -.999 and any(abs(f.verts[0].co.z - z) < tol for z in zs)]
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY"); return len(kill)
def cull_hidden(bm, tol=1e-4):
    """MAIN-159 P1: delete horizontal faces completely covered by an opposite-facing coplanar face of the same mesh (back-to-back
    contacts of stacked parts, e.g. a body top under a cap, a post top under a rail): buried, never seen, but counted as overlaps."""
    groups = defaultdict(list)
    for f in bm.faces:
        if abs(f.normal.z) > .999: groups[round(f.verts[0].co.z / tol)].append(f)
    kill = set()
    for fs in groups.values():
        P = {}
        for f in fs: p = [(v.co.x, v.co.y) for v in f.verts]; P[f] = p if _area2(p) > 0 else p[::-1]
        BB = {f: (min(x for x, _ in p), max(x for x, _ in p), min(y for _, y in p), max(y for _, y in p)) for f, p in P.items()}
        for s_ in fs:
            As = _area2(P[s_]) / 2
            if As <= 1e-10: continue
            for b in fs:
                if b is s_ or (b.normal.z > 0) == (s_.normal.z > 0): continue
                bs, bb = BB[s_], BB[b]
                if bs[0] < bb[0] - 1e-6 or bs[1] > bb[1] + 1e-6 or bs[2] < bb[2] - 1e-6 or bs[3] > bb[3] + 1e-6: continue
                inter = _clip(P[s_], P[b])
                if len(inter) >= 3 and _area2(inter) / 2 >= As * (1 - 1e-3): kill.add(s_); break
    bmesh.ops.delete(bm, geom=list(kill), context="FACES_ONLY"); return len(kill)
colA = bpy.data.collections.new("AGP005_Assets"); scn.collection.children.link(colA)
colR = bpy.data.collections.new("AGP005_AlignRef"); scn.collection.children.link(colR)
class Mesh:
    def __init__(s, name, slots, pivot=(0, 0, 0), uv_scale=.25, uv_origin=(-60, -70, 0), vcol=False, drop_z=(), cull=False):
        s.name, s.slots, s.bm = name, slots, bmesh.new(); s.pivot = Vector(pivot); s.uvs, s.uvo = uv_scale, Vector(uv_origin); s.smooth = set()
        s.vcol, s.vc = vcol, {}                                           # vcol: write a 'Col' wear-weight layer (R), default 1; s.vc: BMVert -> weight
        s.drop_z, s.cull = drop_z, cull                                   # MAIN-159 P1: no coplanar overlaps (see drop_down / cull_hidden)
    def mi(s, k): return s.slots.index(k)
    def poly(s, pts, z, k):
        pts = [p for i, p in enumerate(pts) if i == 0 or (abs(p[0] - pts[i - 1][0]) + abs(p[1] - pts[i - 1][1])) > 1e-6]
        if len(pts) > 2 and (abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1])) < 1e-6: pts = pts[:-1]
        if len(pts) < 3: return None
        a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if abs(a) < 1e-8: return None
        if a < 0: pts = pts[::-1]                                         # always face +Z
        f = s.bm.faces.new([s.bm.verts.new((x, y, z)) for x, y in pts]); f.material_index = s.mi(k); return f
    def box(s, x0, x1, y0, y1, z0, z1, k, bevel=0.0):
        r = bmesh.ops.create_cube(s.bm, size=1.0); vs = r["verts"]
        bmesh.ops.scale(s.bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=vs); bmesh.ops.translate(s.bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=vs)
        fs = {f for v in vs for f in v.link_faces}
        for f in fs: f.material_index = s.mi(k)
        if bevel > 0:
            es = list({e for f in fs for e in f.edges}); bmesh.ops.bevel(s.bm, geom=es + vs, offset=bevel, segments=1, affect="EDGES", profile=.5, clamp_overlap=True, material=s.mi(k))
        return fs
    def prism(s, pts, z0, z1, k):                                         # vertical extrusion of a convex/simple outline
        bot = [s.bm.verts.new((x, y, z0)) for x, y in pts]; top = [s.bm.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
        fs = [s.bm.faces.new(top), s.bm.faces.new(bot[::-1])] + [s.bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i])) for i in range(n)]
        for f in fs: f.material_index = s.mi(k)
        bmesh.ops.recalc_face_normals(s.bm, faces=fs); return fs
    def cyl(s, x, y, z0, z1, r0, r1, seg, k, smooth=False):
        r = bmesh.ops.create_cone(s.bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=z1 - z0); vs = r["verts"]
        bmesh.ops.translate(s.bm, vec=(x, y, (z0 + z1) / 2), verts=vs)
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = s.mi(k)
            if smooth and len(f.verts) == 4: f.smooth = True
    def finish(s):
        bm = s.bm; bm.normal_update()                                                     # new faces carry no normal until updated
        s.dropped = drop_down(bm, s.drop_z) if s.drop_z else 0; s.culled = cull_hidden(bm) if s.cull else 0
        uvl = bm.loops.layers.uv.new("UVMap"); bm.normal_update()
        for f in bm.faces:
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co - s.uvo
                l[uvl].uv = (p.x * s.uvs, p.y * s.uvs) if ax == 2 else (p.y * s.uvs, p.z * s.uvs) if ax == 0 else (p.x * s.uvs, p.z * s.uvs)
        bm.verts.index_update(); vw = {v.index: w for v, w in s.vc.items()}
        me = bpy.data.meshes.new(s.name); bm.to_mesh(me); bm.free()
        for k in s.slots: me.materials.append(M[k])
        if s.vcol:
            ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            for i in range(len(ca.data)): w = float(vw.get(i, 1.0)); ca.data[i].color = (w, w, w, 1.0)
        o = bpy.data.objects.new(s.name, me); colA.objects.link(o); o["pivot_blender"] = list(s.pivot); return o
def seg(m, p0, p1, w, z, k):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
    return m.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], z, k)
def rect(m, x0, x1, y0, y1, z, k): return m.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, k)
def outline(m, x0, x1, y0, y1, w, z, k, gaps=None):
    """Line of width w drawn inward from the outer rectangle; gaps = {side: [(a, b)]} cut intervals (side: s,n,w,e)."""
    gaps = gaps or {}
    def cut(lo, hi, side):
        iv = [(lo, hi)]
        for a, b in gaps.get(side, []):
            iv = [p for (u, v) in iv for p in ((u, min(v, a)), (max(u, b), v)) if p[1] - p[0] > 1e-6]
        return iv
    for a, b in cut(x0, x1, "s"): rect(m, a, b, y0, y0 + w, z, k)
    for a, b in cut(x0, x1, "n"): rect(m, a, b, y1 - w, y1, z, k)
    for a, b in cut(y0 + w, y1 - w, "w"): rect(m, x0, x0 + w, a, b, z, k)
    for a, b in cut(y0 + w, y1 - w, "e"): rect(m, x1 - w, x1, a, b, z, k)
def hatch(m, p0, p1, w, step, z, k0, k1):
    """Band from p0 to p1 of width w filled with 45-degree alternating stripes; pieces tile the band exactly."""
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; nx, ny = -uy, ux
    def P(t, side): t = min(max(t, 0.0), L); return (x0 + ux * t + nx * side * w / 2, y0 + uy * t + ny * side * w / 2)
    for i in range(-int(math.ceil(w / step)) - 1, int(math.ceil(L / step)) + 1):
        a0, a1 = i * step, (i + 1) * step
        m.poly([P(a0, -1), P(a1, -1), P(a1 + w, 1), P(a0 + w, 1)], z, k0 if i % 2 == 0 else k1)
def hatch_frame(m, x0, x1, y0, y1, w, step, z, k0, k1):
    hatch(m, (x0, y0 + w / 2), (x1, y0 + w / 2), w, step, z, k0, k1); hatch(m, (x0, y1 - w / 2), (x1, y1 - w / 2), w, step, z, k0, k1)
    hatch(m, (x0 + w / 2, y0 + w), (x0 + w / 2, y1 - w), w, step, z, k0, k1); hatch(m, (x1 - w / 2, y0 + w), (x1 - w / 2, y1 - w), w, step, z, k0, k1)
def cpoly(m, pts, ws, z, k):
    """Floor polygon whose vertices carry a wear weight (vertex colour R)."""
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if a < 0: pts, ws = pts[::-1], ws[::-1]                             # always face +Z
    vs = [m.bm.verts.new((x, y, z)) for x, y in pts]
    for v, w in zip(vs, ws): m.vc[v] = w
    f = m.bm.faces.new(vs); f.material_index = m.mi(k); return f
def chevron(m, ax, ay, dx, dy, arm, w, z, k, wheel=None, ns=6):
    """One continuous chevron, no overlapping parts (MAIN-159: the old two overlapping arm strips left a dark blot at the tip and
    would z-fight in UE). Mitred tip O, inner notch I, two arms of 2 rows x ns segments. Wear weight (vertex colour R): 0.15 down the
    arm centres, 0.35 across the tip, 1.0 on the edges; wheel = (lane centre y, track offset) adds full wear in the rover tracks."""
    A, d = Vector((ax, ay)), Vector((dx, dy)).normalized(); O, I = A + d * w * .7071, A - d * w * .7071
    def wt(p, base): return max(base, math.exp(-((abs(p.y - wheel[0]) - wheel[1]) / .15) ** 2)) if wheel else base
    for sgn in (1, -1):
        c, si = math.cos(math.radians(135 * sgn)), math.sin(math.radians(135 * sgn)); e = Vector((d.x * c - d.y * si, d.x * si + d.y * c))
        n = Vector((-e.y, e.x)); n = n if n.dot(d) > 0 else -n; E = A + e * arm
        def rows(s): o_, i_ = O.lerp(E + n * w / 2, s), I.lerp(E - n * w / 2, s); return (o_, (o_ + i_) / 2, i_)
        def W(s, j, p): return wt(p, (.35 if j != 1 else .15) if s == 0 else (1.0 if j != 1 else .15))
        for i in range(ns):
            s0, s1 = i / ns, (i + 1) / ns; r0, r1 = rows(s0), rows(s1)
            for j in (0, 1):
                cpoly(m, [r0[j][:], r1[j][:], r1[j + 1][:], r0[j + 1][:]], [W(s0, j, r0[j]), W(s1, j, r1[j]), W(s1, j + 1, r1[j + 1]), W(s0, j + 1, r0[j + 1])], z, k)
def disc(m, cx, cy, r, z, k, n=16, sx=1.0, sy=1.0): return m.poly([(cx + r * sx * math.cos(2 * math.pi * i / n), cy + r * sy * math.sin(2 * math.pi * i / n)) for i in range(n)], z, k)
def ring(m, cx, cy, r, w, z, k, n=32):
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; ro, ri = r, r - w
        m.poly([(cx + ri * math.cos(a0), cy + ri * math.sin(a0)), (cx + ro * math.cos(a0), cy + ro * math.sin(a0)), (cx + ro * math.cos(a1), cy + ro * math.sin(a1)), (cx + ri * math.cos(a1), cy + ri * math.sin(a1))], z, k)
# ================================================================ 1. floor visual module (SM_AGP005_Floor)
PX, PY = 60.0, 70.0                                           # pad half extents (UE Y 6000, X 7000)
fl = Mesh("SM_AGP005_Floor", ["Concrete"]); bm = fl.bm
RIM, SLAB = .25, 4.0                                          # visual slab runs 25 cm past the pad box, under the outer half of the fence boxes
EX, EY = PX + RIM, PY + RIM
# Each 4 m cast slab is its own 4 x 4 patch of 1 m quads (vertices split at the joints), so every slab can take its own UV
# rotation (0/90/180/270 deg; the tile has joints on all four edges) and its own tone offset: the 4 m tile no longer repeats.
srng = np.random.default_rng(55); NI, NJ = int(2 * PX / SLAB), int(2 * PY / SLAB)
SLAB_ROT = srng.integers(0, 4, (NI, NJ)); SLAB_TONE = srng.uniform(0, .09, (NI, NJ)) + (srng.random((NI, NJ)) < .06) * .10
VX, VY, VS = [], [], []                                       # per-vertex position and slab id (-1 = rim)
def vtx(x, y, sid): VX.append(x); VY.append(y); VS.append(sid); return bm.verts.new((x, y, GZ))
for i in range(NI):
    for j in range(NJ):
        x0, y0 = -PX + i * SLAB, -PY + j * SLAB; g = [[vtx(x0 + a, y0 + b, i * NJ + j) for a in range(5)] for b in range(5)]
        for b in range(4):
            for a in range(4): bm.faces.new((g[b][a], g[b][a + 1], g[b + 1][a + 1], g[b + 1][a]))
rx = [-EX] + [float(v) for v in np.arange(-PX, PX + .5, 1.0)] + [EX]; ry = [float(v) for v in np.arange(-PY, PY + .5, 1.0)]
for (ya, yb) in ((-EY, -PY), (PY, EY)):                       # rim strips; vertices every 1 m like the slab edges (no T-junctions)
    r0, r1 = [vtx(x, ya, -1) for x in rx], [vtx(x, yb, -1) for x in rx]
    for k in range(len(rx) - 1): bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
for (xa, xb) in ((-EX, -PX), (PX, EX)):
    c0, c1 = [vtx(xa, y, -1) for y in ry], [vtx(xb, y, -1) for y in ry]
    for k in range(len(ry) - 1): bm.faces.new((c0[k], c1[k], c1[k + 1], c0[k + 1]))
NTOP = len(VX)
for (a, b) in (((-EX, -EY), (EX, -EY)), ((EX, -EY), (EX, EY)), ((EX, EY), (-EX, EY)), ((-EX, EY), (-EX, -EY))):   # 50 cm skirt = graybox thickness
    bm.faces.new([bm.verts.new((a[0], a[1], GZ)), bm.verts.new((a[0], a[1], GZ - .5)), bm.verts.new((b[0], b[1], GZ - .5)), bm.verts.new((b[0], b[1], GZ))])
def vnoise(X, Y, cell, seed):
    r = np.random.default_rng(seed).random((64, 64)); gx, gy = X / cell, Y / cell; ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int); fx, fy = gx - ix, gy - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); g = lambda a, b: r[(iy + b) % 64, (ix + a) % 64]
    return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
X, Y, SID = np.array(VX), np.array(VY), np.array(VS)
grime = .07 * vnoise(X + 500, Y + 500, 9.0, 1) + .04 * vnoise(X + 500, Y + 500, 3.0, 2)
grime += np.where(SID >= 0, SLAB_TONE.reshape(-1)[np.maximum(SID, 0)], .05)                  # per-slab tone (pour-to-pour variation)
lane = np.exp(-(Y / 1.5) ** 2) * np.clip((X - 6.0) / 2, 0, 1) * np.clip((31.0 - X) / 2, 0, 1); grime += .42 * lane * (.75 + .5 * vnoise(X, Y, 2.0, 3))
grime += .30 * np.exp(-(((X - 4.8) / 1.6) ** 2 + ((Y - 3.8) / 1.2) ** 2))                     # stair foot
grime += .22 * np.exp(-((Y - 3.6) / .9) ** 2) * np.clip((X - 4) / 1.5, 0, 1) * np.clip((12.6 - X) / 1.0, 0, 1)   # walk to the desk
grime += .34 * np.exp(-(((X - 12.0) / 1.2) ** 2 + ((Y - 4.0) / 1.0) ** 2))                    # in front of the service desk
for (gx0, gx1), (gy0, gy1) in (GEAR["fwd"], GEAR["aft"]):
    for sgn in (1, -1): grime += .26 * np.exp(-(((X - sgn * (gx0 + gx1) / 2) / 1.3) ** 2 + ((Y - (gy0 + gy1) / 2) / 1.6) ** 2))
grime += .12 * ((np.abs(X) < HX1) & (Y > HY0) & (Y < HY1)) * vnoise(X, Y, 1.5, 4)          # drips under the hull
dfence = np.clip(np.minimum(PX - np.abs(X), PY - np.abs(Y)), 0, None); grime += .32 * np.clip(1 - dfence / 2.5, 0, 1) * (.6 + .4 * vnoise(X, Y, 2.5, 5))
scorch = np.clip(1 - np.hypot(X / 7.5, (Y + 1.0) / 11.5), 0, 1) ** 1.4 * (.40 + .15 * vnoise(X, Y, 2.0, 6))
grime, scorch = np.clip(grime, 0, 1), np.clip(scorch, 0, 1)
FLOOR_STATS = {"grimeMax": round(float(grime.max()), 3), "grimeMean": round(float(grime.mean()), 3), "scorchMax": round(float(scorch.max()), 3)}
fo = fl.finish(); ca = fo.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
for k in range(NTOP): ca.data[k].color = (float(grime[k]), float(scorch[k]), 0.0, 1.0)
for k in range(NTOP, len(ca.data)): ca.data[k].color = (.25, 0, 0, 1)                         # skirt
uvd = fo.data.uv_layers["UVMap"].data                                                          # slab UVs: one tile per slab, rotated per slab
for p in fo.data.polygons:
    if abs(p.normal.z) < .5: continue
    c = p.center; i, j = int((c.x + PX) // SLAB), int((c.y + PY) // SLAB)
    if not (0 <= i < NI and 0 <= j < NJ): continue
    k = int(SLAB_ROT[i, j]); x0, y0 = -PX + i * SLAB, -PY + j * SLAB
    for li in p.loop_indices:
        v = fo.data.vertices[fo.data.loops[li].vertex_index].co; a, b = (v.x - x0) / SLAB, (v.y - y0) / SLAB
        a, b = ((a, b), (1 - b, a), (1 - a, 1 - b), (b, 1 - a))[k]; uvd[li].uv = (i + a, j + b)
FLOOR_STATS["slabs"] = NI * NJ; FLOOR_STATS["slabUvRotations"] = {str(r): int((SLAB_ROT == r).sum()) for r in range(4)}
# ================================================================ 2. pad markings (SM_AGP005_PadMarkings): landing box, gear, approach, lamps
pm = Mesh("SM_AGP005_PadMarkings", ["Yellow", "White", "LampAmber"], vcol=True)
BOX = (HX0 - 1.30, HX1 + 1.30, HY0 - 1.30, HY1 + 1.30)        # outer edge; 0.30 line -> inner edge = envelope + 1.0 m
WALK_Y = (3.0, 4.2)                                           # pedestrian walkway band (edges inside), see 4.
outline(pm, *BOX, .30, PZ, "Yellow", gaps={"e": [(WALK_Y[0] - .1, WALK_Y[1] + .1)]})
for (gx0, gx1), (gy0, gy1) in (GEAR["fwd"], GEAR["aft"]):
    for sgn in (1, -1):
        a, b = sorted((sgn * gx0, sgn * gx1)); outline(pm, a - .35, b + .35, gy0 - .35, gy1 + .35, .10, PZ, "White")
for ay in (-17.0, -21.5, -26.0): chevron(pm, 0, ay, 0, 1, 2.6, .35, PZ, "White")              # approach comes from aft (-UE X), nose to +UE X
rect(pm, -2.5, 2.5, BOX[3] + .55, BOX[3] + .85, PZ, "White")                                # nose stop bar
outline(pm, -PX + 1.35, PX - 1.35, -PY + 1.35, PY - 1.35, .15, PZ, "Yellow")                  # walk-limit line 1.2-1.35 m inside the fence
LAMPS = [(BOX[1] + .25, BOX[3] + .25), (BOX[0] - .25, BOX[3] + .25), (BOX[1] + .25, BOX[2] - .25), (BOX[0] - .25, BOX[2] - .25),
         (BOX[1] + .25, -7.0), (BOX[0] - .25, -7.0), (BOX[1] + .25, 6.8), (BOX[0] - .25, 6.8), (0, BOX[3] + .25), (0, BOX[2] - .25)]
for x, y in LAMPS: disc(pm, x, y, .11, LZ, "LampAmber", 12)
pm.finish()
# ================================================================ 3. freight guidance (SM_AGP005_CargoGuide): lift apron, rover lane, rover bay
cg = Mesh("SM_AGP005_CargoGuide", ["Yellow", "Black", "White"], vcol=True)
LANE = (BOX[1] + .08, 29.60, -1.60, 1.60)                     # x from just past the box line to the reserved-band end (UE Y 3000)
hatch_frame(cg, LIFT[0][0] - .22, BOX[1] - .36, LIFT[1][0] - .26, LIFT[1][1] + .26, .15, .15, PZ, "Yellow", "Black")
BAY = 26.40
rect(cg, LANE[0], BAY, LANE[3] - .15, LANE[3], PZ, "Yellow"); rect(cg, LANE[0], BAY, LANE[2], LANE[2] + .15, PZ, "Yellow")   # lane edges
for ax in (12.0, 16.0, 20.0, 24.0): chevron(cg, ax, 0, -1, 0, 1.0, .18, PZ, "White", wheel=(0.0, .67))   # toward the lift; rover wheels ~0.67 m off the lane centre
outline(cg, 8.55, 9.65, -.55, .55, .08, PZ, "White"); rect(cg, 8.63, 9.57, -.21, -.13, PZ, "White"); rect(cg, 8.63, 9.57, .13, .21, PZ, "White")   # crate glyph
hatch_frame(cg, BAY, LANE[1], LANE[2], LANE[3], .25, .25, PZ, "Yellow", "Black")
cg.finish()
# ================================================================ 4. boarding guidance (SM_AGP005_WalkGuide): stair foot -> service stand
wg = Mesh("SM_AGP005_WalkGuide", ["Teal", "White"], vcol=True)
SV = IFACE["service"]; DESK = (U2B(SV["center"][0] - SV["half"][0], SV["center"][1] - SV["half"][1], SV["center"][2] - SV["half"][2]),
                              U2B(SV["center"][0] + SV["half"][0], SV["center"][1] + SV["half"][1], SV["center"][2] + SV["half"][2]))
DX0, DY0, DX1, DY1 = DESK[0].x, DESK[0].y, DESK[1].x, DESK[1].y      # x 11.6..12.4, y 4.85..5.55
ST = U2B(*IFACE["stand"])                                             # (12.0, 3.5)
SB = (ST.x - .7, ST.x + .7)                                           # stand zone: last 1.4 m of the walkway, centred on Codex's stand x
W0 = 3.90
rect(wg, W0, SB[1], WALK_Y[0], WALK_Y[0] + .1, PZ, "Teal"); rect(wg, W0, SB[1], WALK_Y[1] - .1, WALK_Y[1], PZ, "Teal")        # edges
rect(wg, W0, W0 + .1, WALK_Y[0] + .1, WALK_Y[1] - .1, PZ, "Teal"); rect(wg, SB[1] - .1, SB[1], WALK_Y[0] + .1, WALK_Y[1] - .1, PZ, "Teal")   # end caps
rect(wg, SB[0] - .03, SB[0] + .03, WALK_Y[0] + .1, WALK_Y[1] - .1, PZ, "Teal")                                             # stand-zone line
for fx in (5.8, 7.6, 9.4): chevron(wg, fx, (WALK_Y[0] + WALK_Y[1]) / 2, 1, 0, .38, .08, PZ, "White")                     # walk direction
ring(wg, ST.x, ST.y, .30, .06, PZ, "White"); disc(wg, ST.x, ST.y, .09, PZ, "White", 16)                                   # stand here, facing the desk (+UE X)
wg.finish()
# ================================================================ 5. perimeter fence (SM_AGP005_Fence): inside Codex's four 50 cm x 200 cm boxes
fe = Mesh("SM_AGP005_Fence", ["Concrete", "Steel", "RailYellow"], drop_z=(GZ,), cull=True)
KH, KB, KT = .45, .40, .24                                    # precast kerb: height, base width, top width
TOP = IFACE["fences"]["North"]["center"][2] / 100 + IFACE["fences"]["North"]["half"][2] / 100 - .02     # 0.33 (box top 0.35)
def kerb_run(axis, c, a0, a1):
    t = a0
    while t < a1 - 1e-6:
        b = min(t + 4.0, a1); lo, hi = t + .01, b - .01
        prof = [(-KB / 2, GZ), (KB / 2, GZ), (KT / 2, GZ + KH), (-KT / 2, GZ + KH)]
        if axis == "x": pts = [(lo, c + p[0]) for p in prof] + [(hi, c + p[0]) for p in prof]; vs = [fe.bm.verts.new((u, v, p[1])) for (u, v), p in zip(pts, prof + prof)]
        else: pts = [(c + p[0], lo) for p in prof] + [(c + p[0], hi) for p in prof]; vs = [fe.bm.verts.new((u, v, p[1])) for (u, v), p in zip(pts, prof + prof)]
        A, B = vs[:4], vs[4:]; fs = [fe.bm.faces.new(A), fe.bm.faces.new(B[::-1])] + [fe.bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i])) for i in range(4)]
        for f in fs: f.material_index = fe.mi("Concrete")
        bmesh.ops.recalc_face_normals(fe.bm, faces=fs); t = b
def rails(axis, c, a0, a1, ext):
    """ext +1: run through the corners (+-UE X sides); ext -1: stop at the crossing rail's face (+-UE Y sides) - no corner overlap."""
    for z0, z1, k, h in ((TOP - .06, TOP, "RailYellow", .03), (GZ + 1.12, GZ + 1.17, "Steel", .025), (GZ + .78, GZ + .82, "Steel", .02)):
        if axis == "x": fe.box(a0 - ext * h, a1 + ext * h, c - h, c + h, z0, z1, k)
        else: fe.box(c - h, c + h, a0 - ext * h, a1 + ext * h, z0, z1, k)
PW = .03                                                      # posts as wide as the top rail: their tops sit fully under it
for s in (1, -1):
    kerb_run("x", s * PY, -PX - KB / 2, PX + KB / 2); kerb_run("y", s * PX, -PY + KB / 2, PY - KB / 2)
    rails("x", s * PY, -PX, PX, 1); rails("y", s * PX, -PY, PY, -1)
    for x in np.arange(-PX, PX + .01, 2.0): fe.box(x - PW, x + PW, s * PY - PW, s * PY + PW, GZ + KH, TOP - .06, "Steel")
    for y in np.arange(-PY + 2, PY - 1.99, 2.0): fe.box(s * PX - PW, s * PX + PW, y - PW, y + PW, GZ + KH, TOP - .06, "Steel")
fe.finish()
# ================================================================ 6. service desk (SM_AGP005_ServiceDesk): exactly inside the 70 x 80 x 190 cm box
DP = Vector(((DX0 + DX1) / 2, (DY0 + DY1) / 2, GZ))           # pivot: base centre of Codex's box at slab level
dk = Mesh("SM_AGP005_ServiceDesk", ["DeskBody", "DeskTrim", "Screen", "Nameplate", "RailYellow", "LampTeal", "ServiceTeal"], pivot=DP, uv_scale=1.0, uv_origin=(0, 0, 0),
          drop_z=(GZ,), cull=True)
F = DY0 - DP.y                                                # local front plane (-0.35); box is local x +-0.40, y +-0.35, z 0.005..1.905
def L(x0, x1, y0, y1, z0, z1, k, bev=0.0): return dk.box(DP.x + x0, DP.x + x1, DP.y + y0, DP.y + y1, GZ + z0, GZ + z1, k, bev)
def side_marks(band_y, plate_y, plate_z):
    """MAIN-159: service identification on both desk sides (the side is what a player sees first walking from the stairs): a teal
    band along the front edge, and a plate with the floor stand-marker symbol (ring + dot) over an arrow pointing round to the
    service face (-UE X). Band 4 mm, plate 3 mm, glyph 3.5 mm proud of the 0.39 m side face, all inside Codex's box (local x +-0.40).
    No text and no controls."""
    for sx in (-1, 1):
        L(min(sx * .390, sx * .394), max(sx * .390, sx * .394), band_y[0], band_y[1], .20, 1.80, "ServiceTeal")
        L(min(sx * .390, sx * .393), max(sx * .390, sx * .393), plate_y[0], plate_y[1], plate_z[0], plate_z[1], "Nameplate")
        gx = DP.x + sx * .3935; cy = DP.y + (plate_y[0] + plate_y[1]) / 2; zr = GZ + plate_z[1] - .14
        def vp(pts, k):                                               # flat polygon on the side plate, facing sx
            vs = [dk.bm.verts.new((gx, y, z)) for y, z in pts]; f = dk.bm.faces.new(vs); f.material_index = dk.mi(k); f.normal_update()
            if f.normal.x * sx < 0: f.normal_flip()
        for i in range(32):                                           # ring: the same symbol as the stand marker on the floor
            a0, a1 = 2 * math.pi * i / 32, 2 * math.pi * (i + 1) / 32
            vp([(cy + .059 * math.cos(a0), zr + .059 * math.sin(a0)), (cy + .075 * math.cos(a0), zr + .075 * math.sin(a0)),
                (cy + .075 * math.cos(a1), zr + .075 * math.sin(a1)), (cy + .059 * math.cos(a1), zr + .059 * math.sin(a1))], "ServiceTeal")
        vp([(cy + .022 * math.cos(2 * math.pi * i / 20), zr + .022 * math.sin(2 * math.pi * i / 20)) for i in range(20)], "ServiceTeal")
        za = GZ + plate_z[0] + .07; tip = cy - .085                  # arrow toward the front (-y), where the screen and the stand marker are
        vp([(tip, za), (tip + .05, za + .035), (tip + .05, za - .035)], "ServiceTeal")
        vp([(tip + .05, za - .01), (tip + .13, za - .01), (tip + .13, za + .01), (tip + .05, za + .01)], "ServiceTeal")
L(-.37, .37, F + .03, .32, 0, .10, "DeskTrim")                                   # plinth, set back under the body
L(-.35, .35, F + .025, F + .03, .02, .08, "RailYellow")                         # kick stripe on the plinth front
L(-.39, .39, F + .012, .335, .10, 1.89, "DeskBody", .010)                        # one-piece body, front 12 mm behind the box face
L(-.33, .33, F + .008, F + .012, .18, .94, "DeskTrim")                           # lower service panel (closed, no controls)
for zz in (.30, .56): L(-.29, .29, F + .006, F + .008, zz, zz + .012, "DeskBody")  # panel seams
L(-.38, .38, F + .0, F + .012, 1.06, 1.10, "DeskTrim", .003)                      # ledge under the screen
for x0, x1, z0, z1 in ((-.31, .31, 1.31, 1.35), (-.31, .31, 1.79, 1.83), (-.31, -.29, 1.35, 1.79), (.29, .31, 1.35, 1.79)):
    L(x0, x1, F + .004, F + .012, z0, z1, "DeskTrim")                            # screen bezel frame, 8 mm proud
L(-.29, .29, F + .010, F + .012, 1.35, 1.79, "Screen")                           # screen glass, 6 mm behind the bezel; E sample z 1.755 lands on it
L(-.33, .33, F + .0, F + .012, 1.825, 1.885, "Nameplate")                        # blank 66 x 6 cm plate for runtime text, front = box face
L(-.40, .40, F + .0, .35, 1.89, 1.905, "DeskTrim")                               # cap = box top
L(.24, .28, F + .008, F + .012, 1.21, 1.23, "LampTeal")                          # small status lamp under the screen
for x0 in (-.395, .390): L(x0, x0 + .005, -.15, .20, .40, .80, "DeskTrim")       # side vent panels (moved low for the service marks)
side_marks((F + .02, F + .08), (-.06, .22), (1.18, 1.54))
L(-.05, .05, .335, .35, 0, .98, "DeskTrim")                                      # rear conduit to the slab
deskO = dk.finish()
SOCKETS = {"SOCKET_Nameplate": (0, F - .002, 1.855), "SOCKET_Screen": (0, F - .002, 1.57), "SOCKET_ServiceSampleRef": (0, U2B(*IFACE["serviceSample"]).y - DP.y, U2B(*IFACE["serviceSample"]).z - GZ)}
# ================================================================ 7. outer agricultural silhouettes (outside the fence)
vg = Mesh("SM_AGP005_VistaGround", ["VGrass", "VSoil", "VCropGreen", "VCropYoung", "VCropGold", "VRoad"], uv_scale=.05, uv_origin=(0, 0, 0))
GG = GZ - .45                                                 # 5 cm above the slab bottom, so the 50 cm skirt shows as a raised pad
rect(vg, -2500, 2500, -2500, 2500, GG, "VGrass")
rect(vg, 82.0, 900.0, -3.0, 3.0, GG + .02, "VRoad")             # farm road from the depot
rr = np.random.default_rng(31); FIELDS = 0
def blocked(cx, cy):
    if abs(cx) < 95 and abs(cy) < 105: return True                                   # port verge
    if -165 < cx < -65 and -60 < cy < 60: return True                                 # greenhouse range A
    if -55 < cx < 75 and 95 < cy < 175: return True                                   # greenhouse range B
    if 75 < cx < 125 and -105 < cy < -55: return True                                 # silos
    if -120 < cx < -70 and 80 < cy < 125: return True                                 # water tower
    if 80 < cx < 900 and -35 < cy < 35: return True                                   # road corridor
    return math.hypot(cx, cy) > 760
for bx in range(-13, 13):
    for by in range(-13, 13):
        cx, cy = bx * 60 + 30, by * 60 + 30
        if blocked(cx, cy): continue
        x0, x1, y0, y1 = cx - 27, cx + 27, cy - 27, cy + 27; rect(vg, x0, x1, y0, y1, GG + .01, "VSoil"); FIELDS += 1
        crop = ("VCropGreen", "VCropYoung", "VCropGold")[rr.integers(0, 3)]; alt = ("VCropYoung", "VCropGreen", "VCropGreen")[rr.integers(0, 3)]
        along_x = rr.random() < .5; n = 9
        for i in range(n):
            a0 = -27 + i * 6.0 + .5; a1 = a0 + 5.0; k = crop if i % 3 else alt
            if along_x: rect(vg, x0, x1, cy + a0, cy + a1, GG + .02, k)
            else: rect(vg, cx + a0, cx + a1, y0, y1, GG + .02, k)
vg.finish()
vf = Mesh("SM_AGP005_VistaFarm", ["VGlass", "VFrame", "VWall", "VRoof", "VDoor", "VSilo", "VSock"], uv_scale=1.0, uv_origin=(0, 0, 0), drop_z=(GG,), cull=True)
def vault(m, cx, cy, length, r, along, ribs):
    seg = 12; arc = [(r * math.cos(math.pi * k / seg), r * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    def P(u, a, h): return (cx + u, cy + a, GG + h) if along else (cx + a, cy + u, GG + h)     # along=True: vault axis along y
    A = [m.bm.verts.new(P(px, -length / 2, pz)) for px, pz in arc]; B = [m.bm.verts.new(P(px, length / 2, pz)) for px, pz in arc]
    fs = []
    for k in range(seg):
        f = m.bm.faces.new((A[k], A[k + 1], B[k + 1], B[k])); f.material_index = m.mi("VGlass"); fs.append(f)
    for vs in (A, B):
        f = m.bm.faces.new(vs); f.material_index = m.mi("VFrame"); fs.append(f)
    f = m.bm.faces.new((A[0], A[-1], B[-1], B[0])); f.material_index = m.mi("VFrame"); fs.append(f)     # floor closes the shell
    bmesh.ops.recalc_face_normals(m.bm, faces=fs)
    for i in range(ribs + 1):                                         # ribs: one continuous arched band each (no overlapping boxes, MAIN-159)
        a = min(max(-length / 2 + length * i / ribs, -length / 2 + .16), length / 2 - .16); a0, a1 = a - .15, a + .15   # 30 cm: still reads from the approach
        rin, rout = r + .005, r + .15                                  # 5 mm off the glass: no coincident faces
        ring_ = lambda rr, aa: [m.bm.verts.new(P(rr * math.cos(math.pi * k / seg), aa, rr * math.sin(math.pi * k / seg))) for k in range(seg + 1)]
        vi0, vi1, vo0, vo1 = ring_(rin, a0), ring_(rin, a1), ring_(rout, a0), ring_(rout, a1); rf = []
        for k in range(seg):
            rf += [m.bm.faces.new((vo0[k], vo0[k + 1], vo1[k + 1], vo1[k])), m.bm.faces.new((vi0[k], vi1[k], vi1[k + 1], vi0[k + 1])),
                   m.bm.faces.new((vi0[k], vi0[k + 1], vo0[k + 1], vo0[k])), m.bm.faces.new((vi1[k], vo1[k], vo1[k + 1], vi1[k + 1]))]
        rf += [m.bm.faces.new((vi0[0], vo0[0], vo1[0], vi1[0])), m.bm.faces.new((vi0[seg], vi1[seg], vo1[seg], vo0[seg]))]   # feet (dropped later)
        for f in rf: f.material_index = m.mi("VFrame")
        bmesh.ops.recalc_face_normals(m.bm, faces=rf)
for i in range(5): vault(vf, -86 - i * 15.0, (i % 2) * 6.0, 90, 6.5, True, 9)                 # range A: port side, along the pad
for i in range(4): vault(vf, -25 + i * 15.0, 135, 60, 6.0, True, 6)                            # range B: beyond the nose
vf.box(66, 82, -12, 12, GG, GG + 6.0, "VWall"); vf.box(65.6, 82.4, -12.4, 12.4, GG + 6.0, GG + 6.4, "VRoof")   # cooperative depot, doors face the pad
for y0, y1 in ((-9.0, -3.5), (3.5, 9.0)): vf.box(65.9, 66.0, y0, y1, GG, GG + 4.4, "VDoor")
vf.box(65.9, 66.0, -1.0, 1.0, GG, GG + 2.3, "VRoof")
for (x, y) in ((92, -72), (99, -72), (106, -72), (92, -80)):                                   # silos
    vf.cyl(x, y, GG, GG + 16, 3.2, 3.2, 24, "VSilo", True); vf.cyl(x, y, GG + 16, GG + 18.6, 3.2, .45, 24, "VSilo")
for dx, dy in ((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6)): vf.box(-96 + dx - .2, -96 + dx + .2, 102 + dy - .2, 102 + dy + .2, GG, GG + 18, "VSilo")   # water tower legs
vf.cyl(-96, 102, GG + 18, GG + 23, 4.0, 4.0, 24, "VSilo", True); vf.cyl(-96, 102, GG + 23, GG + 24.2, 4.0, .5, 24, "VSilo")
WS = (-64.0, 75.0)                                            # windsock mast, outside the fence corner
vf.box(WS[0] - .1, WS[0] + .1, WS[1] - .1, WS[1] + .1, GG, GG + 7.2, "VSilo")
sk = bmesh.ops.create_cone(vf.bm, cap_ends=True, segments=12, radius1=.42, radius2=.16, depth=2.2)
bmesh.ops.rotate(vf.bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(80), 3, "Y"), verts=sk["verts"]); bmesh.ops.translate(vf.bm, vec=(WS[0] + 1.2, WS[1], GG + 6.85), verts=sk["verts"])
for f in {f for v in sk["verts"] for f in v.link_faces}: f.material_index = vf.mi("VSock")
vf.finish()
vh = Mesh("SM_AGP005_VistaHills", ["VHill"], uv_scale=.02, uv_origin=(0, 0, 0)); hr = np.random.default_rng(77)
for k in range(28):
    a = 2 * math.pi * k / 28 + hr.uniform(-.06, .06); r = hr.uniform(950, 1250); s = hr.uniform(150, 260); h = hr.uniform(40, 72)
    b = bmesh.ops.create_uvsphere(vh.bm, u_segments=20, v_segments=10, radius=1.0); vs = b["verts"]
    bmesh.ops.scale(vh.bm, vec=(s, s * hr.uniform(.6, 1.1), h), verts=vs); bmesh.ops.rotate(vh.bm, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "Z"), verts=vs)
    bmesh.ops.translate(vh.bm, vec=(r * math.cos(a), r * math.sin(a), GG - 2.0), verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.smooth = True; f.material_index = 0
vh.finish()
# ================================================================ alignment reference (not exported, not rendered)
def ref_box(name, c, h):
    lo, hi = U2B(c[0] - h[0], c[1] - h[1], c[2] - h[2]), U2B(c[0] + h[0], c[1] + h[1], c[2] + h[2])
    bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=hi - lo, verts=r["verts"]); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=r["verts"])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); colR.objects.link(o); o.display_type = "WIRE"; o.hide_render = True; return o
ref_box("REF_SurfacePad", IFACE["pad"]["center"], IFACE["pad"]["half"])
for k, v in IFACE["fences"].items(): ref_box("REF_SurfaceFence" + k, v["center"], v["half"])
ref_box("REF_SurfaceService", IFACE["service"]["center"], IFACE["service"]["half"])
hc = [(a + b) / 2 for a, b in zip(IFACE["hullMin"], IFACE["hullMax"])]; hh = [(b - a) / 2 for a, b in zip(IFACE["hullMin"], IFACE["hullMax"])]
ref_box("REF_K01_FlightEnvelope", hc, hh)
ref_box("REF_BoardingReserve", [(HY0 * 100 + HY1 * 100) / 2 - 0, 1650, -164.5], [(HY1 - HY0) * 50 + 130, 1350, 1])
for nm, p in (("REF_ServiceSample", IFACE["serviceSample"]), ("REF_StandPoint", IFACE["stand"]), ("REF_RoverHome", IFACE["roverHome"])):
    e = bpy.data.objects.new(nm, None); e.empty_display_type = "SPHERE"; e.empty_display_size = .1; e.location = U2B(*p); colR.objects.link(e)
cu = bpy.data.curves.new("REF_ApproachPath", "CURVE"); sp = cu.splines.new("POLY"); sp.points.add(2)
for i, p in enumerate((IFACE["approachStart"], IFACE["approachAbove"], [0, 0, 0])): sp.points[i].co = tuple(U2B(*p)) + (1,)
o = bpy.data.objects.new("REF_ApproachPath", cu); colR.objects.link(o); o.hide_render = True
# ================================================================ checks against the interface (Blender world coords)
def world_verts(o): return np.array([o.matrix_world @ v.co for v in o.data.vertices])
OBJ = {o.name: o for o in colA.objects}
CHK = {}
R_SWEEP = math.sqrt(1243.0001 ** 2 + 641.9717 ** 2 + 411.2862 ** 2) / 100      # code's rotation-sweep radius about the reference point
FLAT = ("SM_AGP005_Floor", "SM_AGP005_PadMarkings", "SM_AGP005_CargoGuide", "SM_AGP005_WalkGuide")
for n in FLAT[1:]:
    V = world_verts(OBJ[n]); CHK[n] = {"zMin": round(float(V[:, 2].min()), 4), "zMax": round(float(V[:, 2].max()), 4),
                                       "maxHeightOverSlab_mm": round(float((V[:, 2].max() - GZ) * 1000), 2), "belowEnvelopeFloor": bool(V[:, 2].max() < HMIN.z),
                                       "insideSlab": bool((np.abs(V[:, 0]) <= PX).all() and (np.abs(V[:, 1]) <= PY).all())}
V = world_verts(OBJ["SM_AGP005_Floor"]); CHK["SM_AGP005_Floor"] = {"topZ": round(float(V[:, 2].max()), 5), "bottomZ": round(float(V[:, 2].min()), 5),
                                                                  "x": [float(V[:, 0].min()), float(V[:, 0].max())], "y": [float(V[:, 1].min()), float(V[:, 1].max())],
                                                                  "note": "top = Codex pad top (-165.5 cm); 25 cm rim past the pad box lies under the outer half of the fence boxes"}
V = world_verts(OBJ["SM_AGP005_Fence"]); inside = (np.abs(V[:, 0]) < PX - .25) & (np.abs(V[:, 1]) < PY - .25)
def in_fence_boxes(p):
    for v in IFACE["fences"].values():
        lo = U2B(v["center"][0] - v["half"][0], v["center"][1] - v["half"][1], v["center"][2] - v["half"][2]); hi = U2B(v["center"][0] + v["half"][0], v["center"][1] + v["half"][1], v["center"][2] + v["half"][2])
        if all(min(lo[i], GZ if i == 2 else lo[i]) - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)): return True   # kerbs stand on the slab, 5 mm under the box
    return False
outside = [p for p in V if not in_fence_boxes(p)]
CHK["SM_AGP005_Fence"] = {"verticesInsideWalkableArea": int(inside.sum()), "verticesOutsideFenceBoxes": len(outside),
                          "outsideNote": "only the kerb ends at the four outer corners (<= 20 cm, outer side, unreachable)" if outside else "",
                          "outsideMaxExcess_m": round(max((max(0, abs(p[0]) - 60.25) + max(0, abs(p[1]) - 70.25) + max(0, p[2] - .35) + max(0, GZ - .005 - p[2]) for p in outside), default=0), 4),
                          "topZ": round(float(V[:, 2].max()), 4), "boxTopZ": .35}
V = world_verts(OBJ["SM_AGP005_ServiceDesk"])
CHK["SM_AGP005_ServiceDesk"] = {"insideCollisionBox": bool(((V[:, 0] >= DX0 - 1e-5) & (V[:, 0] <= DX1 + 1e-5) & (V[:, 1] >= DY0 - 1e-5) & (V[:, 1] <= DY1 + 1e-5) & (V[:, 2] >= GZ - 1e-5) & (V[:, 2] <= DESK[1].z + 1e-5)).all()),
                                "visualMin": [round(float(c), 4) for c in V.min(0)], "visualMax": [round(float(c), 4) for c in V.max(0)],
                                "boxMin": [round(c, 4) for c in DESK[0]], "boxMax": [round(c, 4) for c in DESK[1]],
                                "frontFaceGapToBox_mm": round(float((V[:, 1].min() - DY0) * 1000), 2),
                                "sampleToScreen_mm": round(float((DY0 - U2B(*IFACE["serviceSample"]).y) * 1000), 1),
                                "sampleHeightInScreen": bool(1.35 <= U2B(*IFACE["serviceSample"]).z - GZ <= 1.79)}
def seg_dist(P, A, B):
    A, B = np.array(A), np.array(B); d = B - A; t = np.clip(((P - A) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - (A + t[:, None] * d), axis=1)
APP = [tuple(U2B(*IFACE["approachStart"])), tuple(U2B(*IFACE["approachAbove"])), (0, 0, 0)]
for n in ("SM_AGP005_VistaGround", "SM_AGP005_VistaFarm", "SM_AGP005_VistaHills"):
    V = world_verts(OBJ[n]); tall = V[V[:, 2] > GZ + .05] if n == "SM_AGP005_VistaGround" else V
    inside_fence = ((np.abs(tall[:, 0]) < PX + .25) & (np.abs(tall[:, 1]) < PY + .25)).sum() if len(tall) else 0
    dmin = float(min(seg_dist(V, APP[0], APP[1]).min(), seg_dist(V, APP[1], APP[2]).min()))
    CHK[n] = {"verticesAboveGroundInsideFence": int(inside_fence), "maxZ": round(float(V[:, 2].max()), 2), "minDistToApproachAndDescent_m": round(dmin, 1),
              "sweepRadius_m": round(R_SWEEP, 2), "clear": bool(inside_fence == 0 and dmin > R_SWEEP + 10)}
solid = []
for n in ("SM_AGP005_Fence", "SM_AGP005_ServiceDesk", "SM_AGP005_VistaFarm", "SM_AGP005_VistaHills"):
    V = world_verts(OBJ[n]); solid.append(V[V[:, 2] > HMIN.z])
S = np.concatenate(solid)
CHK["envelopeColumn"] = {"verticesInEnvelopeFootprintPlus1m": int(((S[:, 0] > HX0 - 1) & (S[:, 0] < HX1 + 1) & (S[:, 1] > HY0 - 1) & (S[:, 1] < HY1 + 1)).sum()),
                         "minHorizontalDistToEnvelope_m": round(float(np.min(np.hypot(np.clip(np.maximum(HX0 - S[:, 0], S[:, 0] - HX1), 0, None), np.clip(np.maximum(HY0 - S[:, 1], S[:, 1] - HY1), 0, None)))), 2)}
res = (S[:, 0] >= 3.0) & (S[:, 0] <= 30.0) & (S[:, 1] > HY0 - 1.3) & (S[:, 1] < HY1 + 1.3)
deskV = world_verts(OBJ["SM_AGP005_ServiceDesk"]); deskV = deskV[deskV[:, 2] > HMIN.z]
rd = (deskV[:, 0] >= 3.0) & (deskV[:, 0] <= 30.0) & (deskV[:, 1] > HY0 - 1.3) & (deskV[:, 1] < HY1 + 1.3)
CHK["boardingReserve"] = {"band_ueY_cm": IFACE["reservedBoardingY"], "solidVerticesInBand": int(res.sum()), "ofWhichServiceDesk": int(rd.sum()),
                          "note": "only Codex's own service box (520,1200) stands in the band; our desk stays inside that box"}
CHK["floorVertexColour"] = FLOOR_STATS; CHK["vistaFieldBlocks"] = FIELDS
CHK["hiddenFaceCleanup"] = {m_.name: {"droppedOnSupport": m_.dropped, "culledBuried": m_.culled} for m_ in (fe, dk, vf)}
# ================================================================ export (one FBX per piece) + manifest rows
def RZ(p): return Vector((p[1], -p[0], p[2]))   # exact -90 deg about Z; a float32 Matrix.Rotation(-pi/2) leaks cos = -4.4e-8 (1-ulp jitter, MAIN-161 P3)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
ROWS = []
for o in list(colA.objects):
    piv = Vector(o["pivot_blender"]); me = o.data.copy(); me.name = o.name
    for v in me.vertices: v.co = RZ(v.co - piv)
    tmp = bpy.data.objects.new(o.name + "__x", me); scn.collection.objects.link(tmp); kids = []
    if o.name == "SM_AGP005_ServiceDesk":
        for sn, p in SOCKETS.items():
            e = bpy.data.objects.new(sn, None); e.empty_display_size = .05; scn.collection.objects.link(e); e.parent = tmp; e.location = RZ(p); kids.append(e)
    on = o.name; o.name = on + "__src"; tmp.name = on
    bpy.context.view_layer.update()
    for x in scn.objects: x.select_set(False)
    tmp.select_set(True)
    for k in kids: k.select_set(True)
    bpy.context.view_layer.objects.active = tmp
    path = os.path.join(STAGE, "fbx", on + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                             colors_type="LINEAR", add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
    W = np.array([v.co[:] for v in me.vertices]); U = np.stack([W[:, 0] * 100, -W[:, 1] * 100, W[:, 2] * 100], 1)       # FBX (rotated) -> UE cm
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    row = {"name": on, "fbx": "fbx/%s.fbx" % on, "sha256": sha(path), "pivot_ue_cm": [round(piv.y * 100, 3), round(piv.x * 100, 3), round(piv.z * 100, 3)],
           "rotation_ue": [0, 0, 0], "scale": [1, 1, 1], "boundsMinLocal_ue_cm": U.min(0).round(2).tolist(), "boundsMaxLocal_ue_cm": U.max(0).round(2).tolist(),
           "triangles": tris, "vertices": len(me.vertices), "slots": [m.name for m in me.materials], "collision": "NoCollision (no UCX, no auto convex)",
           "vertexColour": "Col: R grime, G scorch (linear)" if on == "SM_AGP005_Floor" else None}
    if kids: row["sockets_ue_local_cm"] = {k.name: [round(k.location.x * 100, 2), round(-k.location.y * 100, 2), round(k.location.z * 100, 2)] for k in kids}
    ROWS.append(row)
    for k in kids: bpy.data.objects.remove(k, do_unlink=True)
    bpy.data.objects.remove(tmp, do_unlink=True); o.name = on
    os.makedirs(WORK, exist_ok=True); np.save(os.path.join(WORK, "verts_" + on + ".npy"), W)               # for the FBX read-back check
json.dump({"interface_ue_cm": IFACE, "checks": CHK, "pieces": ROWS, "materials": SPEC}, open(os.path.join(STAGE, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.context.preferences.filepaths.save_version = 0                                                    # no .blend1 next to the deliverable
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STAGE, "source", "ART-GP-005_port.blend"), compress=True)
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
print("AGP005_BUILD_OK", json.dumps(CHK, ensure_ascii=False))
