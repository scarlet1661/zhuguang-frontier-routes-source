"""Builds the append library K01-HAB-H18-softgoods.blend from the solver rest shapes in sim/.

blender --python h18_build.py -- <package dir>

The library holds only the replacement objects, in the baseline's conventions (model_h03.py emit):
  object name   "H18 | Sleep | <label>"            mesh in ship cm with y = -ship Y
  one material per object, by the baseline's finish name, no nodes (the baseline finishes are bare names too)
  one UV layer "Surface", repeat in cm set by the UVs (Canvas1036 41.28, Twill1036 25.2, Ivory1036 30)
  closed, manifold, outward normals, positive volume; quads smooth, edges sharper than 0.65 rad marked sharp
Also writes changes-h18.json (rows in the baseline's "changes" form, the objects to delete, the material map).
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "H18"
ZONE = "Sleep"
CANVAS, TWILL, IVORY = "Canvas1036", "Twill1036", "Ivory1036"
TILE = 41.28
S0 = 247.45 + TILE * (0.5 - 2.0)          # plaid line of the baseline duvet UV, along the bed
T0 = -235.74 + TILE * (0.5 - 1.0)         # and across it
TWILL_TILE = 25.2                          # baseline pillow: 25.12 x 25.36 cm per repeat
IVORY_TILE = 30.0                          # model_hab1036.py emit(): scale 30 for Ivory1036

DUVET = dict(dropToSheet=0.05, clearOfSheet=0.12, bindingUpper=1.2, bindingLower=2.2, bindingThick=0.62, underTapeThick=0.50,
             ditch=0.36, seamLoft=0.8, loft=1.9, loftSpread=0.2, panelSigma=6.5, edgeRamp=(2.4, 9.0),
             swell=0.5, smoothPasses=2, hemPasses=14, hemBand=7, cells=32)
PILLOW = dict(smoothPasses=5, hemRows=4, hemExtra=0.09, mouthGap=1.0, lipSetBack=0.7, wall=0.26, sleeveRows=7,
              dent=dict(at=(0.06, -0.05), depth=1.3, radius=11.0), insert=dict(clear=0.35, inset=6))
SHEET = dict(casing=0.9, casingExtra=0.10)


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


# ---- grid helpers ----------------------------------------------------------------------------------------------
def bilinear(grid, fj, fi):
    """Sample grid[j, i, ...] at fractional rows fj (n,) and columns fi (m,) -> (n, m, ...)."""
    nj, ni = grid.shape[:2]
    fj, fi = np.clip(fj, 0, nj - 1), np.clip(fi, 0, ni - 1)
    j0, i0 = np.minimum(fj.astype(int), nj - 2), np.minimum(fi.astype(int), ni - 2)
    tj, ti = (fj - j0), (fi - i0)
    shape = (len(fj), len(fi)) + (1,) * (grid.ndim - 2)
    tj, ti = tj.reshape(-1, 1, *([1] * (grid.ndim - 2))), ti.reshape(1, -1, *([1] * (grid.ndim - 2)))
    a = grid[j0][:, i0]
    b = grid[j0][:, i0 + 1]
    c = grid[j0 + 1][:, i0]
    d = grid[j0 + 1][:, i0 + 1]
    return (a * (1 - ti) + b * ti) * (1 - tj) + (c * (1 - ti) + d * ti) * tj


def grid_normals(points):
    du = np.gradient(points, axis=1)
    dv = np.gradient(points, axis=0)
    n = np.cross(du, dv)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def smooth_grid(points, passes, keep=None):
    out = points.copy()
    for _ in range(passes):
        pad = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode="edge")
        mean = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4
        new = 0.5 * out + 0.5 * mean
        if keep is not None:
            new = np.where(keep[..., None], out, new)
        out = new
    return out


def finish(label, material, bm, uv_name="Surface"):
    """The baseline emit(): y -> -y, outward normals, positive volume, manifold; returns the object and its row."""
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    for face in bm.faces:
        face.smooth = len(face.verts) == 4
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle(0) < 0.65
    assert all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-7], label + " has collapsed faces"
    mesh = bpy.data.meshes.new(label)
    mesh.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
    bm.to_mesh(mesh)
    volume = bm.calc_volume(signed=True)
    bm.free()
    mesh.update()
    assert [l.name for l in mesh.uv_layers] == [uv_name], label
    obj = bpy.data.objects.new(f"{TAG} | {ZONE} | {label}", mesh)
    pts = np.array([(v.co.x, -v.co.y, v.co.z) for v in mesh.vertices])
    row = dict(object=obj.name, action="add", zone=ZONE, finish=material,
               triangles=sum(len(f.vertices) - 2 for f in mesh.polygons),
               boundsMin=[round(float(c), 4) for c in pts.min(0)], boundsMax=[round(float(c), 4) for c in pts.max(0)])
    return obj, row, volume


# ---- duvet -----------------------------------------------------------------------------------------------------
def build_duvet(package, sheet_tree):
    d = DUVET
    data = np.load(package / "sim/duvet.npz")
    sim, pattern, s_lines, t_lines = data["verts"].astype(float), data["pattern"].astype(float), data["s_lines"], data["t_lines"]
    keep = data["held"] >= 1.0
    # The free hem is relaxed along itself only (never inward, so the pattern edge keeps its place): the solver
    # leaves a crease of 20-30 degrees per cell where the hang turns into the corner cone.
    nt, ns = sim.shape[:2]
    ring = [(0, i) for i in range(ns)] + [(j, ns - 1) for j in range(1, nt)] + \
           [(nt - 1, i) for i in range(ns - 2, -1, -1)] + [(j, 0) for j in range(nt - 2, 0, -1)]
    rj, ri = np.array(ring).T
    free = ~keep[rj, ri]
    jj, ii = np.meshgrid(np.arange(nt), np.arange(ns), indexing="ij")
    depth = np.minimum(np.minimum(jj, nt - 1 - jj), np.minimum(ii, ns - 1 - ii))
    band = (depth >= 1) & (depth <= d["hemBand"]) & ~keep
    weight = np.where(band, 1.0 - (depth - 1) / d["hemBand"], 0.0)[..., None]      # fades out into the field
    for _ in range(d["hemPasses"]):
        hem = sim[rj, ri]
        relaxed = 0.5 * hem + 0.25 * (np.roll(hem, 1, axis=0) + np.roll(hem, -1, axis=0))
        sim[rj, ri] = np.where(free[:, None], relaxed, hem)
        pad = np.pad(sim, ((1, 1), (1, 1), (0, 0)), mode="edge")
        mean = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4
        sim = sim + 0.5 * weight * (mean - sim)
    keep[0, :] = keep[-1, :] = keep[:, 0] = keep[:, -1] = True      # the pattern edge keeps its length
    sim = smooth_grid(sim, d["smoothPasses"], keep=keep)
    cell = TILE / d["cells"]

    def pick(lines, origin, dense_from):
        lo, hi = lines[0], lines[-1]
        near = [0.0, 0.1, 0.31, 0.75, 1.15, 1.25, 2.15, 2.32, 2.9, 3.9, 5.2]
        values = [lo + x for x in near] + [hi - x for x in near]
        for value in lines:
            if value - lo < 6.0 or hi - value < 6.0:
                continue
            m = int(round((value - origin) / cell)) % d["cells"]
            if m <= 4 or m >= d["cells"] - 4 or m % 2 == 0 or value > dense_from:
                values.append(float(value))
        values = np.array(sorted(values))
        return values, np.interp(values, lines, np.arange(len(lines)))

    s_val, fi = pick(s_lines, S0, 317.0)
    t_val, fj = pick(t_lines, T0, -197.0)
    base = bilinear(sim, fj, fi)
    normal = bilinear(grid_normals(sim), fj, fi)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    pat = bilinear(pattern, fj, fi)
    nj, ni = base.shape[:2]

    # distance to the pattern edge (rounded rectangle; the corner radius is whatever the solver pattern used)
    S, T = np.meshgrid(s_val, t_val)
    r = float(json.loads((package / "sim/duvet.json").read_text(encoding="utf8"))["settings"]["corner"])
    cs, ct = (s_lines[0] + s_lines[-1]) / 2, (t_lines[0] + t_lines[-1]) / 2
    qx, qy = np.abs(S - cs) - ((s_lines[-1] - s_lines[0]) / 2 - r), np.abs(T - ct) - ((t_lines[-1] - t_lines[0]) / 2 - r)
    edge = np.where((qx > 0) & (qy > 0), r - np.maximum(qx, qy), r - np.maximum(qx, qy))   # squircle rings = pattern rings
    edge = np.maximum(edge, 0.0)

    # loft: quilted panels between the plaid lines, tied down along them; bound edge
    ps, pt = pat[..., 0], pat[..., 1]
    ds = np.abs((ps - S0 + TILE / 2) % TILE - TILE / 2)
    dt = np.abs((pt - T0 + TILE / 2) % TILE - TILE / 2)
    shape = (1 - np.exp(-(ds / d["panelSigma"]) ** 2)) * (1 - np.exp(-(dt / d["panelSigma"]) ** 2))
    rng = np.random.default_rng(1818)
    table = 1.0 + d["loftSpread"] * rng.uniform(-1, 1, (8, 8))
    panel = table[np.floor((pt - T0) / TILE).astype(int) % 8, np.floor((ps - S0) / TILE).astype(int) % 8]
    swell = d["swell"] * (np.sin((ps - 200) / 23.0 + (pt + 240) / 51.0) * np.sin((pt + 250) / 19.0 - (ps - 240) / 67.0))
    ramp = np.clip((edge - d["edgeRamp"][0]) / (d["edgeRamp"][1] - d["edgeRamp"][0]), 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    body = d["seamLoft"] + (d["loft"] * panel - d["seamLoft"]) * shape + swell * shape
    quilt = d["ditch"] + (body - d["ditch"]) * ramp
    upper = np.where(edge <= d["bindingUpper"] + 0.02, d["bindingThick"], np.where(edge <= d["bindingLower"] + 0.02, d["underTapeThick"], quilt))
    # rounded bound edge: both skins close on a half circle
    re = d["bindingThick"] / 2
    mid = -d["dropToSheet"] + re
    half = np.sqrt(np.clip(re * re - (re - np.minimum(edge, re)) ** 2, 0, None))
    top_off = np.where(edge < re, mid + half, upper - d["dropToSheet"])
    low_off = np.where(edge < re, mid - half, -d["dropToSheet"])
    top = base + normal * top_off[..., None]
    low = base + normal * low_off[..., None]
    # keep the underside clear of the sheet where the offset pressed it in
    lifted = 0
    for j in range(nj):
        for i in range(ni):
            near = sheet_tree.find_nearest(Vector(low[j, i]), 3.0)
            if near[0] is None:
                continue
            out = np.array(near[1])
            signed = float((low[j, i] - np.array(near[0])) @ out)
            if signed < d["clearOfSheet"]:
                shift = out * (d["clearOfSheet"] - signed)
                low[j, i] += shift
                top[j, i] += shift
                lifted += 1

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Surface")
    vt = [[bm.verts.new(top[j, i]) for i in range(ni)] for j in range(nj)]
    rim = lambda j, i: j in (0, nj - 1) or i in (0, ni - 1)
    vb = [[vt[j][i] if rim(j, i) else bm.verts.new(low[j, i]) for i in range(ni)] for j in range(nj)]
    # perimeter arc for the binding UV
    # Binding tape: its own UV strip. Across the tape the plaid's dark band lands on the upper fold and the
    # pin line on the under tape, at the cloth's true scale; along it the strip stays inside one plain cell of
    # the repeat (8 cm windows). The tape runs with the edge it binds and is mitred on the corner diagonal.
    binding = edge <= d["bindingLower"] + 0.02

    def face(quad, cells_ji):
        f = bm.faces.new(quad)
        tape = all(binding[j, i] for j, i in cells_ji)
        if tape:
            lengthwise = np.mean([qy[j, i] for j, i in cells_ji]) > np.mean([qx[j, i] for j, i in cells_ji])
            arcs = [float(pat[j, i, 0] if lengthwise else pat[j, i, 1]) for j, i in cells_ji]
            k = math.floor(min(arcs) / 8.0)
        for loop, (j, i) in zip(f.loops, cells_ji):
            if tape:
                a = arcs[cells_ji.index((j, i))]
                loop[uv].uv = (0.12 + (a - 8.0 * k) / TILE, 0.5 + (edge[j, i] - d["bindingUpper"] / 2) / TILE)   # 0.12..0.39: clear of the crossing lines
            else:
                loop[uv].uv = ((pat[j, i, 0] - 247.45) / TILE, (pat[j, i, 1] + 235.74) / TILE)

    for j in range(nj - 1):
        for i in range(ni - 1):
            cells_ji = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            face([vt[a][b] for a, b in cells_ji], cells_ji)
            face([vb[a][b] for a, b in cells_ji][::-1], cells_ji[::-1])
    obj, row, volume = finish("duvet", CANVAS, bm)
    row["support"] = "lies on H18 fitted sheet over part_00147; wall edge tucked under part_00153; aisle and foot edges hang free"
    info = dict(grid=[nj, ni], patternCm=[round(float(s_lines[-1] - s_lines[0]), 2), round(float(t_lines[-1] - t_lines[0]), 2)],
                patternCornerRadiusCm=r, loftCm=dict(max=round(float(upper.max()), 3), seam=d["seamLoft"], binding=d["bindingThick"]),
                undersideLiftedOffSheet=lifted, volumeCm3=round(volume, 1), settings=d)
    extra = dict(top=top, low=low, pattern=pat, edge=edge, base=base)
    return obj, row, info, extra



# ---- pillow ----------------------------------------------------------------------------------------------------
def build_pillow(package, sheet_tree):
    p = PILLOW
    data = np.load(package / "sim/pillow.npz")
    verts, pattern, index = data["verts"].astype(float), data["pattern"].astype(float), data["index"]
    settings = json.loads((package / "sim/pillow.json").read_text(encoding="utf8"))["settings"]
    w, l = settings["flat"]
    top = verts[index[0]].copy()               # [nb+1, na+1, 3]
    low = verts[index[1]].copy()
    pat = pattern[index[0]]
    nb, na = top.shape[0] - 1, top.shape[1] - 1
    centre = verts.mean(0)
    # The pressure bag settles with centimetre-scale dimples a filled pillow does not have: relax both skins and
    # the seam they share, keeping the large form. The underside is then put back on the sheet where it sank.
    loop = [(0, a) for a in range(na)] + [(b, na) for b in range(nb)] + [(nb, a) for a in range(na, 0, -1)] + [(b, 0) for b in range(nb, 0, -1)]
    lb, la = np.array([q[0] for q in loop]), np.array([q[1] for q in loop])
    seam_mask = np.zeros(top.shape[:2], dtype=bool)
    seam_mask[lb, la] = True
    for _ in range(p["smoothPasses"]):
        ring = top[lb, la]
        ring = 0.5 * ring + 0.25 * (np.roll(ring, 1, axis=0) + np.roll(ring, -1, axis=0))
        top[lb, la] = low[lb, la] = ring
        top = smooth_grid(top, 1, keep=seam_mask)
        low = smooth_grid(low, 1, keep=seam_mask)
    settled = 0
    for b in range(nb + 1):
        for a in range(na + 1):
            hit = sheet_tree.ray_cast(Vector((low[b, a, 0], low[b, a, 1], low[b, a, 2] + 6.0)), Vector((0, 0, -1)), 14.0)
            if hit[0] is not None and low[b, a, 2] < hit[0].z + 0.15:
                rise = hit[0].z + 0.15 - low[b, a, 2]
                low[b, a, 2] += rise
                if seam_mask[b, a]:
                    top[b, a, 2] += rise
                settled += 1
    # a shallow settled hollow where a head has lain (top skin only, smooth)
    dent = p["dent"]
    rr = np.hypot(pat[..., 0] - dent["at"][0] * w, pat[..., 1] - dent["at"][1] * l)
    top[..., 2] += -dent["depth"] * np.exp(-(rr / dent["radius"]) ** 2 / 2) + 0.22 * np.exp(-((rr - 1.9 * dent["radius"]) / (0.6 * dent["radius"])) ** 2 / 2)
    n_top, n_low = grid_normals(top), -grid_normals(low)
    # hem: doubled cloth over the last rows before the mouth, a stitched line where it starts
    hem = np.zeros(nb + 1)
    hem[nb - p["hemRows"]:] = p["hemExtra"]
    hem[nb - p["hemRows"]] = -0.05
    outer_top = top + n_top * hem[:, None, None]
    outer_low = low + n_low * hem[:, None, None]
    # mouth: the end seam opens into two lips; the upper one sits back a little
    a_frac = np.arange(na + 1) / na
    gap = p["mouthGap"] * np.sin(math.pi * a_frac) ** 0.6
    for back, share in ((0, 1.0), (1, 0.62), (2, 0.3), (3, 0.1)):
        outer_top[nb - back, :, 2] += 0.55 * gap * share
        outer_low[nb - back, :, 2] -= 0.45 * gap * share
        outer_top[nb - back, :, 1] -= p["lipSetBack"] * np.sin(math.pi * a_frac) * share
    floor_hits = 0
    for b in range(nb - 3, nb + 1):
        for a in range(na + 1):
            q = outer_low[b, a]
            hit = sheet_tree.ray_cast(Vector((q[0], q[1], q[2] + 6.0)), Vector((0, 0, -1)), 14.0)
            if hit[0] is not None and q[2] < hit[0].z + 0.12:
                outer_low[b, a, 2] = hit[0].z + 0.12
                floor_hits += 1
    # inner sleeve rows (inside face of the hem), then a closing wall behind the insert
    rows = [nb - k for k in range(p["sleeveRows"] + 1)]
    inner_top = {b: outer_top[b] - n_top[b] * (p["wall"] + hem[b]) for b in rows}      # the inside does not repeat the hem step
    inner_low = {b: outer_low[b] - n_low[b] * (p["wall"] + hem[b]) for b in rows}
    for b in rows:                               # where the bag is too flat for two walls, they lie together
        gap_here = np.linalg.norm(outer_top[b] - outer_low[b], axis=1)
        thin = gap_here < 2 * p["wall"] + 0.12
        mid_row = (outer_top[b] + outer_low[b]) / 2
        inner_top[b][thin] = mid_row[thin] + [0, 0, 0.03]
        inner_low[b][thin] = mid_row[thin] - [0, 0, 0.03]
    for b in rows:                               # the two mouth corners: one point, drawn in from the side seam
        for a, sign in ((0, 1), (na, -1)):
            mid = (outer_top[b][a] + outer_low[b][a]) / 2
            inward = np.array([centre[0] - mid[0], 0.0, 0.0])
            inward = inward / np.linalg.norm(inward) * (p["wall"] * 1.4)
            inner_top[b][a] = inner_low[b][a] = mid + inward

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Surface")
    V = {}

    def vert(key, co):
        if key not in V:
            V[key] = bm.verts.new(co)
        return V[key]

    def outer_key(side, b, a):
        seam = a in (0, na) or b == 0
        return ("o", 0 if seam else side, b, a)

    uvs = {}

    def put(key, co, tex):
        uvs[key] = tex
        return vert(key, co)

    def quad(keys):
        f = bm.faces.new([V[k] for k in keys])
        for loop, k in zip(f.loops, keys):
            loop[uv].uv = uvs[k]

    for side, grid in ((1, outer_top), (-1, outer_low)):
        for b in range(nb + 1):
            for a in range(na + 1):
                put(outer_key(side, b, a), grid[b, a], (pat[b, a, 0] / TWILL_TILE, pat[b, a, 1] / TWILL_TILE))
    for b in range(nb):
        for a in range(na):
            quad([outer_key(1, b, a), outer_key(1, b, a + 1), outer_key(1, b + 1, a + 1), outer_key(1, b + 1, a)])
            quad([outer_key(-1, b, a), outer_key(-1, b + 1, a), outer_key(-1, b + 1, a + 1), outer_key(-1, b, a + 1)])

    def inner_key(side, b, a):
        return ("i", 0 if a in (0, na) else side, b, a)

    for k, b in enumerate(rows):
        depth = (l / 2 - pat[b, 0, 1])                # along the pattern, from the mouth
        for side, grid in ((1, inner_top), (-1, inner_low)):
            for a in range(na + 1):
                put(inner_key(side, b, a), grid[b][a], (pat[b, a, 0] / TWILL_TILE, (l / 2 + depth + 0.3) / TWILL_TILE))
    for a in range(na):                               # lip faces
        quad([outer_key(1, nb, a + 1), outer_key(1, nb, a), inner_key(1, nb, a), inner_key(1, nb, a + 1)])
        quad([outer_key(-1, nb, a), outer_key(-1, nb, a + 1), inner_key(-1, nb, a + 1), inner_key(-1, nb, a)])
    for b0, b1 in zip(rows, rows[1:]):                # sleeve
        for a in range(na):
            quad([inner_key(1, b0, a + 1), inner_key(1, b0, a), inner_key(1, b1, a), inner_key(1, b1, a + 1)])
            quad([inner_key(-1, b0, a), inner_key(-1, b0, a + 1), inner_key(-1, b1, a + 1), inner_key(-1, b1, a)])
    last = rows[-1]
    for a in range(na):                               # closing wall
        ring = [inner_key(1, last, a), inner_key(1, last, a + 1), inner_key(-1, last, a + 1), inner_key(-1, last, a)]
        ring = [k for n, k in enumerate(ring) if k not in ring[:n]]
        quad(ring)
    case, case_row, case_volume = finish("pillowcase", TWILL, bm)
    case_row["support"] = "rests on H18 fitted sheet over part_00147; open end toward the aisle"

    # insert: only the end that shows in the mouth
    ins = p["insert"]
    a0, a1 = ins["inset"], na - ins["inset"]
    stations = [(1, 0.12), (2, 0.6), (3, 0.9), (4, 1.0), (5, 1.0), (6, 0.9)]      # sleeve row behind the lips, height share
    row_depth = np.array([l / 2 - pat[b, na // 2, 1] for b in rows])
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Surface")
    rings = []
    for k_row, share in stations:
        up, dn = inner_top[rows[k_row]], inner_low[rows[k_row]]
        mid = (up + dn) / 2
        sep = np.linalg.norm(up - dn, axis=1) / 2
        halfgap = np.maximum(sep - ins["clear"], sep * 0.4)       # always inside the sleeve
        direction = (up - dn) / np.maximum(np.linalg.norm(up - dn, axis=1, keepdims=True), 1e-6)
        ring_top = [bm.verts.new(mid[a] + direction[a] * halfgap[a] * share) for a in range(a0, a1 + 1)]
        ring_low = [bm.verts.new(mid[a] - direction[a] * halfgap[a] * share) for a in range(a0, a1 + 1)]
        rings.append(ring_top + ring_low[::-1])
    faces = []
    for ra, rb in zip(rings, rings[1:]):
        for k in range(len(ra)):
            faces.append(bm.faces.new([ra[k - 1], ra[k], rb[k], rb[k - 1]]))
    count = a1 - a0 + 1
    for ring in (rings[0], rings[-1]):
        for k in range(count - 1):
            faces.append(bm.faces.new([ring[k], ring[k + 1], ring[2 * count - 2 - k], ring[2 * count - 1 - k]]))
    around = np.concatenate([[0], np.cumsum([(rings[-1][k].co - rings[-1][k - 1].co).length for k in range(1, len(rings[-1]))])])
    station_of = {v: s for s, ring in enumerate(rings) for v in ring}
    place_of = {v: k for ring in rings for k, v in enumerate(ring)}
    for f in faces:
        ks = [place_of[loop.vert] for loop in f.loops]
        wrap = max(ks) - min(ks) > count                  # the face that closes the ring
        for loop in f.loops:
            k = place_of[loop.vert]
            u = around[k] + (around[-1] + 1.0 if wrap and k < count else 0.0)
            loop[uv].uv = (u / IVORY_TILE, row_depth[stations[station_of[loop.vert]][0]] / IVORY_TILE)
    insert, insert_row, insert_volume = finish("pillow insert", IVORY, bm)
    insert_row["support"] = "inside the open end of H18 pillowcase; only the end that can be seen is modelled"
    info = dict(grid=dict(na=na, nb=nb), flatPatternCm=[w, l], mouth=dict(gapCm=p["mouthGap"], rowsLiftedOffSheet=floor_hits), undersidePointsPutBackOnSheet=settled,
                caseVolumeCm3=round(case_volume, 1), insertVolumeCm3=round(insert_volume, 1), settings=p)
    return (case, case_row), (insert, insert_row), info


# ---- sheet -----------------------------------------------------------------------------------------------------
def build_sheet(package):
    data = np.load(package / "sim/sheet.npz")
    outer, inner, pattern, depth = data["outer"].astype(float), data["inner"].astype(float), data["pattern"], data["depth"]
    ny, nx = outer.shape[:2]
    skirt = float(depth.max())
    casing = np.clip((depth - (skirt - SHEET["casing"])) / SHEET["casing"], 0, 1)
    normal = outer - inner
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    outer = outer + normal * (SHEET["casingExtra"] * np.sin(casing * math.pi / 2) ** 2)[..., None]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Surface")
    rim = lambda j, i: j in (0, ny - 1) or i in (0, nx - 1)
    hem = (outer + inner) / 2
    vo = [[bm.verts.new(hem[j, i] if rim(j, i) else outer[j, i]) for i in range(nx)] for j in range(ny)]
    vi = [[vo[j][i] if rim(j, i) else bm.verts.new(inner[j, i]) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            cells = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            for grid, order in ((vo, cells), (vi, cells[::-1])):
                f = bm.faces.new([grid[a][b] for a, b in order])
                for loop, (a, b) in zip(f.loops, order):
                    loop[uv].uv = (pattern[a, b, 0] / IVORY_TILE, pattern[a, b, 1] / IVORY_TILE)
    obj, row, volume = finish("fitted sheet", IVORY, bm)
    row["support"] = "wraps part_00147 mattress (and its seam part_01411) down to Z 63.6, above the bed base rim"
    info = dict(grid=[ny, nx], skirtArcCm=round(skirt, 3), volumeCm3=round(volume, 1), settings=SHEET)
    return obj, row, info


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    sheet_outer = np.load(package / "sim/sheet.npz")["outer"]
    ny, nx = sheet_outer.shape[:2]
    quads = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    sheet_tree = BVHTree.FromPolygons(sheet_outer.reshape(-1, 3).tolist(), quads)
    coll = bpy.data.collections.new(f"{TAG} | soft goods")
    bpy.context.scene.collection.children.link(coll)
    sheet, sheet_row, sheet_info = build_sheet(package)
    (case, case_row), (insert, insert_row), pillow_info = build_pillow(package, sheet_tree)
    duvet, duvet_row, duvet_info, extra = build_duvet(package, sheet_tree)
    rows = [sheet_row, case_row, insert_row, duvet_row]
    for obj in (sheet, case, insert, duvet):
        coll.objects.link(obj)
        obj["h18_ticket"] = "ZG-K01-HAB-H18-SOFTGOODS"
    np.savez_compressed(package / "sim/duvet-built.npz", **extra)
    for mat in bpy.data.materials:
        mat.use_fake_user = False
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H18-softgoods.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    delete = ["H14 | Sleep | duvet", "H14 | Sleep | piped seam", "H14 | Sleep | pillow", "H14 | Sleep | piped seam.001"]
    old = {r["object"]: r for r in baseline["objects"]}
    record = dict(ticket="ZG-K01-HAB-H18-SOFTGOODS", author="Claude", installed=False,
                  library=out.name, librarySHA256=digest(out), collection=coll.name,
                  frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
                  baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"]),
                  append=[r["object"] for r in rows],
                  delete=[dict(object=name, finish=old[name]["materials"][0], triangles=old[name]["triangles"],
                               boundsMin=old[name]["boundsMin"], boundsMax=old[name]["boundsMax"]) for name in delete],
                  keep=["H14 | Sleep | gather", "H14 | Sleep | piped seam.002", "every other H14 | Sleep object (curtain hardware, books, drawer tracks)"],
                  materialMap={r["object"]: dict(finish=r["finish"], uvLayer="Surface",
                                                 repeatCm={CANVAS: TILE, TWILL: TWILL_TILE, IVORY: IVORY_TILE}[r["finish"]]) for r in rows},
                  changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(old[n]["triangles"] for n in delete)),
                  build=dict(sheet=sheet_info, pillow=pillow_info, duvet=duvet_info),
                  inputs={name: digest(package / name) for name in ("sim/sheet.npz", "sim/pillow.npz", "sim/duvet.npz")})
    record["triangles"]["delta"] = record["triangles"]["added"] - record["triangles"]["deleted"]
    (package / "changes-h18.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("H18 BUILD", [(r["object"], r["triangles"]) for r in rows], record["triangles"])


if __name__ == "__main__":
    main()
