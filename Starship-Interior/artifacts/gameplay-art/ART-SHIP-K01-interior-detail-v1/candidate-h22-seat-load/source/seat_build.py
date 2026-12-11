"""Builds K01-HAB-H22-seat.blend, changes-h22-seat.json and loads/*.npz: the folding stool's seat cushion and its edge
strip as replacements of 'H23 | Table retained | mat_0023' and 'H14 | Dining | upholstery welt', with the same meshes
under a seated load.

blender --python seat_build.py -- <package dir>

Ship cm (+X nose, +Y starboard, Z up); the .blend stores y = -ship Y as the baseline does. Everything is fitted to
three neighbours that stay as they are (context/, seat_analyse.py):
  pan     'H23 | Table retained | mat_0233', top face Z 47.0
  piping  'H23 | Table retained | mat_0019', 76 seven-sided sections around the seat at Z 47.735..48.125
  the old cushion's own outline, crown height and UV mapping
The cushion is one closed shell: flat underside on the pan, a wall behind the strip, a groove that seats the piping,
the seam crease over it, the bulging side, the shoulder and the crown. The static library carries no shape keys; the
loaded pose has the same vertices in the same order and is written to loads/.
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

TICKET = "ZG-K01-HAB-H22-SEAT-LOAD"
TAG = "H22"
ZONE = "Folding seat"
OLD_CUSHION, OLD_WELT = "H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"
PAN, PIPING = "H23 | Table retained | mat_0233", "H23 | Table retained | mat_0019"
PAN_TOP = 47.0
GROOVE = .245                                   # radius about a piping section's centroid: its farthest inner corner is at .241
STEP = 1.3                                      # longest spacing of stations along the straight sides, cm
FACTORY = np.array([[0.03058, -0.0065], [0.0065, 0.03058]])   # old cushion, crown: uv = (x, y) @ FACTORY + OFFSET (fit, residual .0014)
OFFSET = np.array([-8.10067, -3.81725])
LOAD = dict(core=.8, topper=1.8, sitBones=dict(halfSpacing=6.2, y=165.5, radius=(5.2, 5.6)), thighs=dict(depth=1.25, halfSpacing=7.2, spread=.08, width=5.0, fromY=166.0, taper=.25),
            sideBulge=dict(base=.22, perCmOfEdgeSink=.30, band=(48.35, 53.2)), heldBelowZ=48.9, fullAboveZ=53.0)

rows, coll = [], None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def stations(pipe):
    """Piping sections -> stations (centre, outward normal) around the seat, the long chords subdivided."""
    centre = np.array([(pipe[:, 0].min() + pipe[:, 0].max()) / 2, (pipe[:, 1].min() + pipe[:, 1].max()) / 2])
    levels = np.round(pipe[:, 2], 2)
    weld = {}
    for p, z in zip(np.round(pipe, 3).tolist(), levels.tolist()):
        weld.setdefault(z, {})[tuple(p)] = p
    rings = []
    for z in sorted(weld):
        pts = np.array(list(weld[z].values()))
        rings.append(pts[np.argsort(np.arctan2(pts[:, 1] - centre[1], pts[:, 0] - centre[0]))])
    rings = np.array(rings)                                             # 7 x 76 x 3, bottom corner first
    assert rings.shape[0] == 7 and rings.shape[2] == 3, rings.shape
    mid = rings.mean(0)
    outer, inner = rings[3], (rings[2] + rings[4]) / 2                  # the corner at Z 47.93 is the outermost one
    inner_pair = np.where(np.linalg.norm(rings[2, :, :2] - centre, axis=1) < np.linalg.norm(outer[:, :2] - centre, axis=1), 1, -1)
    assert (inner_pair == 1).all()
    n = outer[:, :2] - inner[:, :2]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    local = np.stack([np.einsum("kji,ji->kj", rings[:, :, :2] - mid[None, :, :2], n), rings[:, :, 2] - mid[None, :, 2]], axis=2)   # 7 x 76 x (d, z)
    radius = np.linalg.norm(local, axis=2)
    c, normal, source = [], [], []
    count = len(mid)
    for j in range(count):
        a, b = mid[j], mid[(j + 1) % count]
        na, nb = n[j], n[(j + 1) % count]
        parts = max(1, int(math.ceil(np.linalg.norm(b - a) / STEP)))
        for k in range(parts):
            t = k / parts
            c.append(a + (b - a) * t)
            m = na + (nb - na) * t
            normal.append(m / np.linalg.norm(m))
            source.append(j if k == 0 else -1)
    return np.array(c), np.array(normal), dict(sections=count, sectionCorners=7, centroidZ=[round(float(mid[:, 2].min()), 4), round(float(mid[:, 2].max()), 4)],
                                                  cornerRadiusCm=[round(float(radius.min()), 4), round(float(radius.max()), 4)],
                                                  innerCornerRadiusCm=round(float(radius[[2, 4]].max()), 4), bottomCorner=[round(float(local[0, :, 0].mean()), 4), round(float(local[0, :, 1].mean()), 4)],
                                                  stations=len(c), centre=np.round(centre, 3).tolist())


def profile():
    """Cushion section in (d, z): d outward from the piping section's centroid, z absolute. From the pan up to the crown edge."""
    zc = 47.93
    pts = [(-GROOVE, PAN_TOP), (-GROOVE, 47.47)]
    kind = ["wall", "wall"]
    for deg in range(180, 99, -10):                                     # groove about the piping, from its inner side over its top
        a = math.radians(deg)
        pts.append((GROOVE * math.cos(a), zc + GROOVE * math.sin(a)))
        kind.append("groove")
    ax, az = pts[-1]
    rho = .10                                                           # seam crease: turns from 10 deg above horizontal up to 80 deg
    fx, fz = ax - rho * math.sin(math.radians(10)), az + rho * math.cos(math.radians(10))
    for deg in (-62.5, -45.0, -27.5, -10.0):
        a = math.radians(deg)
        pts.append((fx + rho * math.cos(a), fz + rho * math.sin(a)))
        kind.append("crease")
    ctrl = [pts[-1], (.19, 48.6), (.31, 49.3), (.37, 50.0), (.36, 50.75), (.21, 51.45), (-.07, 52.1), (-.50, 52.75), (-1.04, 53.3), (-1.69, 53.8), (-2.42, 54.1),
            (-3.13, 54.3), (-3.9, 54.43)]                               # the old cushion's own side and shoulder, level by level
    ctrl = np.array(ctrl)
    ext = np.concatenate([[2 * ctrl[0] - ctrl[1]], ctrl, [2 * ctrl[-1] - ctrl[-2]]])
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for t in ((.5, 1.0) if i else (.34, .67, 1.0)):
            q = .5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            pts.append((float(q[0]), float(q[1])))
            kind.append("side" if q[1] < 52.0 else "shoulder")
    return np.array(pts), kind


def press(x, y, cx):
    """Sink of the seat face under a seated person, cm (positive down)."""
    s, t = LOAD["sitBones"], LOAD["thighs"]
    broad = LOAD["core"] * np.exp(-((x - cx) / 19.0) ** 2 - ((y - 170.0) / 17.0) ** 2)
    bones = sum(np.exp(-((x - cx - k * s["halfSpacing"]) / s["radius"][0]) ** 2 - ((y - s["y"]) / s["radius"][1]) ** 2) for k in (-1, 1))
    ahead = np.maximum(y - t["fromY"], 0.0)
    thighs = sum(np.exp(-((x - cx - k * (t["halfSpacing"] + t["spread"] * ahead)) / t["width"]) ** 2) for k in (-1, 1)) * smooth((y - t["fromY"] + 6) / 8.0) * (1 - t["taper"] * ahead / 28.0)
    local = ((LOAD["topper"] * bones) ** 3 + (t["depth"] * thighs) ** 3) ** (1 / 3)
    return broad + local


def emit(label, mat, layer_name, verts, faces, uv, more):
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(np.asarray(verts).tolist(), [], [tuple(int(i) for i in f) for f in faces])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0 and all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-10], label
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    mesh.update()
    layer = mesh.uv_layers.new(name=layer_name)
    for i, loop in enumerate(mesh.loops):
        layer.data[i].uv = (float(uv[loop.vertex_index][0]), float(uv[loop.vertex_index][1]))
    obj = bpy.data.objects.new(f"{TAG} | {ZONE} | {label}", mesh)
    coll.objects.link(obj)
    obj["h22_ticket"] = TICKET
    assert not mesh.shape_keys
    check = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
    assert np.allclose(check, verts, atol=1e-5), "vertex order changed"
    pts = np.asarray(verts)
    row = dict(object=obj.name, action="add", finish=mat, materialSlots=[mat], uvLayer=layer_name, shells=1, vertices=len(mesh.vertices),
               triangles=sum(len(f.vertices) - 2 for f in mesh.polygons), shapeKeys=0,
               boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist())
    row.update(more)
    rows.append(row)
    return obj


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    arrays = np.load(package / "context/baseline.npz")
    by_name = {r["object"]: r for r in baseline["objects"]}
    pipe = arrays[by_name[PIPING]["key"] + "_v"].astype(float)
    old = arrays[by_name[OLD_CUSHION]["key"] + "_v"].astype(float)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | folding seat under load")
    bpy.context.scene.collection.children.link(coll)
    (package / "loads").mkdir(exist_ok=True)

    c, n, fit = stations(pipe)
    cx, cy = fit["centre"]
    assert fit["innerCornerRadiusCm"] < GROOVE < fit["innerCornerRadiusCm"] + .01, fit
    N = len(c)
    prof, kind = profile()
    front = np.clip(n[:, 1], 0, 1) ** 2                                 # 1 on the edge under the knees (+Y, toward the table)
    centre = np.array([cx, cy])

    # ---- cushion: rings from the middle of the underside out, up the section and in to the crown --------------------------
    rings, tags = [], []

    def ring(d, z, scale=1.0, tag="", extra=None):
        xy = c[:, :2] + n * (d if extra is None else (d + extra))[..., None] if not np.isscalar(d) or extra is not None else c[:, :2] + n * d
        xy = centre + (xy - centre) * scale
        rings.append(np.concatenate([xy, np.broadcast_to(np.asarray(z, dtype=float), (N,))[:, None]], axis=1))
        tags.append(tag)
    for s in (.35, .7):
        ring(-GROOVE, PAN_TOP, s, "underside")
    for (d, z), tag in zip(prof, kind):
        lift = np.clip((z - 51.0) / 3.43, 0, 1) ** 2                    # waterfall front: the shoulder draws in and down toward the knees
        ring(np.full(N, d) - front * 1.1 * lift, z - front * .25 * lift, 1.0, tag)
    edge = rings[-1].copy()
    for s in (.9, .8, .7, .6, .5, .4, .3, .2, .1):
        xy = centre + (edge[:, :2] - centre) * s
        z = 54.43 + .12 * (1 - s * s) - (54.43 - edge[:, 2]) * s ** 4
        rings.append(np.concatenate([xy, z[:, None]], axis=1))
        tags.append("crown")
    R = len(rings)
    grid = np.array(rings)                                              # R x N x 3
    verts = np.concatenate([grid.reshape(-1, 3), [[cx, cy, PAN_TOP]], [[cx, cy, 54.55]]])
    low, high = R * N, R * N + 1
    faces = []
    for r in range(R - 1):
        for j in range(N):
            k = (j + 1) % N
            faces.append((r * N + j, r * N + k, (r + 1) * N + k, (r + 1) * N + j))
    for j in range(N):
        k = (j + 1) % N
        faces.append((low, k, j))
        faces.append((high, (R - 1) * N + j, (R - 1) * N + k))
    # UV: the old cushion's own mapping. Crown as the old fit; side, crease and wall unrolled outward along each station
    run = np.concatenate([np.zeros((1, N)), np.cumsum(np.linalg.norm(np.diff(grid[::-1], axis=0), axis=2), axis=0)])[::-1]   # surface distance from the innermost crown ring
    start = np.linalg.norm(grid[-1, :, :2] - centre, axis=1)
    direction = (edge[:, :2] - centre) / np.linalg.norm(edge[:, :2] - centre, axis=1, keepdims=True)
    flat = np.zeros((R, N, 2))
    first_wall = tags.index("wall")
    for r in range(R):
        reach = start + run[r]
        if tags[r] == "underside":                                      # hidden face: folded back under, at a fifth of its size
            reach = start + run[first_wall] + .2 * np.linalg.norm(grid[first_wall, :, :2] - grid[r, :, :2], axis=1)
        flat[r] = centre + direction * reach[:, None]
    flat = np.concatenate([flat.reshape(-1, 2), [centre + [0, 0]], [centre]])
    flat[low] = flat[0]
    uv = flat @ FACTORY + OFFSET

    # ---- loaded pose: same vertices ------------------------------------------------------------------------------------------
    normal = np.concatenate([np.tile(n, (R, 1)), np.zeros((2, 2))])
    tag_of = np.array([t for t in tags for _ in range(N)] + ["underside", "crown"])
    sink = press(verts[:, 0], verts[:, 1], cx)
    held = smooth((verts[:, 2] - LOAD["heldBelowZ"]) / (LOAD["fullAboveZ"] - LOAD["heldBelowZ"]))
    b = LOAD["sideBulge"]
    band = np.sin(np.pi * np.clip((verts[:, 2] - b["band"][0]) / (b["band"][1] - b["band"][0]), 0, 1)) ** 2
    edge_sink = np.concatenate([np.tile(press(edge[:, 0], edge[:, 1], cx), R), [0, 0]])
    bulge = (b["base"] + b["perCmOfEdgeSink"] * edge_sink) * band * np.isin(tag_of, ("side", "shoulder", "crease"))
    loaded = verts.copy()
    loaded[:, 2] -= sink * held
    loaded[:, :2] += normal * bulge[:, None]
    moved = np.linalg.norm(loaded - verts, axis=1)

    cushion = emit("seat cushion", "Satin1033", "Factory", verts, faces, uv, dict(
        zone="DiningFactory3", stockMaterial="mat_0023", replaces=OLD_CUSHION,
        zoneNote="zone, finish, stockMaterial and UV layer are those of the row it replaces: the client gives a module named DiningFactory3 the table's own slot 3 material (mat_0023), "
                 "so the cushion keeps its colour and weave; Satin1033 is only the baseline's one-slot fallback in the .blend",
        support=f"pan {PAN}, top face Z {PAN_TOP}", movesWith=None,
        contact=f"underside flat on the pan top Z {PAN_TOP} (gap 0); groove r {GROOVE} seats the piping {PIPING} (its inner corners at r {fit['innerCornerRadiusCm']}); wall behind the edge strip (gap 0)",
        action_="static; loaded pose in loads/seat-cushion.npz (same vertices, same order)", grid=dict(rings=R, stations=N, order="ring by ring from the underside outward and up to the crown, then the underside centre and the crown centre", ringKinds=tags),
        uv="'Factory': the old cushion's own mapping. Crown: (x, y) @ [[.03058, -.0065], [.0065, .03058]] + (-8.10067, -3.81725), i.e. 1 UV unit = 32 cm, weave turned 12 deg as before; "
           "shoulder, side, crease and wall unrolled outward along each station at the same density; one UV per vertex, no seam",
        measuredFrom=f"piping: {fit}; old cushion: X {old[:, 0].min():.3f}..{old[:, 0].max():.3f}, Y {old[:, 1].min():.3f}..{old[:, 1].max():.3f}, top Z {old[:, 2].max():.3f}",
        purpose="seat cushion of the folding stool"))
    np.savez_compressed(package / "loads/seat-cushion.npz", position=verts.astype(np.float64), loaded=loaded.astype(np.float64))

    # ---- edge strip: binding band between the pan and the piping -----------------------------------------------------------------
    bottom = fit["bottomCorner"]                                        # piping's lowest corner: (d, z - centroid z)
    top = 47.93 + bottom[1] - .004
    sect = [(-GROOVE, PAN_TOP), (.10, PAN_TOP), (.10, top - .075), (.055, top), (-GROOVE, top)]
    sv = np.array([np.concatenate([c[:, :2] + n * d, np.full((N, 1), z)], axis=1) for d, z in sect])       # 5 x N x 3
    S = len(sect)
    strip = sv.reshape(-1, 3)
    sf = [(i * N + j, i * N + (j + 1) % N, ((i + 1) % S) * N + (j + 1) % N, ((i + 1) % S) * N + j) for i in range(S) for j in range(N)]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([c[:, :2], c[:1, :2]]), axis=0), axis=1))])[:N]
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(sect)), axis=1))])[:S]
    suv = np.array([[(along[j] + around[i]) / (26 * math.sqrt(2)), (along[j] - around[i]) / (26 * math.sqrt(2))] for i in range(S) for j in range(N)])
    band_obj = emit("edge strip", "Twill1036", "Surface", strip, sf, suv, dict(
        zone="Dining", replaces=OLD_WELT, support=f"pan {PAN}, top face Z {PAN_TOP}", movesWith=None,
        contact=f"underside on the pan top Z {PAN_TOP} (gap 0), inner face on the cushion wall (gap 0), top face Z {round(top, 3)} under the piping's lowest corners (.004 below them)",
        action_="static; does not move under load (loads/edge-strip.npz: loaded = position)", grid=dict(sectionPoints=S, stations=N, order="section point by section point, each around the seat"),
        uv="'Surface' at the baseline Twill1036 scale (26 cm per unit), laid on the bias: U = (length + girth) / (26 * sqrt 2), V = (length - girth) / (26 * sqrt 2); "
           "seam where the band closes, at the first station",
        measuredFrom=f"pan top Z {PAN_TOP}, edge X 203.1..252.9, Y 152.3..194.5, corner radius 6.6; piping lowest corner at d {bottom[0]}, Z {round(47.93 + bottom[1], 3)}",
        purpose="binding band that closes the cover to the pan under the piping; replaces the H14 welt, which was drawn for a seat 52.4 x 41.2 cm and did not fit this 49.8 x 42.2 cm pan"))
    np.savez_compressed(package / "loads/edge-strip.npz", position=strip.astype(np.float64), loaded=strip.astype(np.float64))

    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H22-seat.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

    for r in rows:
        r["action"], r["motion"] = "add", r.pop("action_")
        assert r["finish"] in baseline["materials"] and r["object"] not in by_name
    delete = [dict(object=name, replacedBy=by.name, zone=by_name[name]["zone"], finish=by_name[name]["finish"], uvLayers=by_name[name]["uvLayers"], triangles=by_name[name]["triangles"],
                   boundsMin=by_name[name]["boundsMin"], boundsMax=by_name[name]["boundsMax"],
                   whole="the object is one closed shell and nothing else: deleted whole, no face kept" if name == OLD_CUSHION else "one closed ring: deleted whole")
              for name, by in ((OLD_CUSHION, cushion), (OLD_WELT, band_obj))]
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
        baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"]),
        append=[r["object"] for r in rows], delete=delete,
        keep=[dict(what=f"{PIPING} (white piping), {PAN} (pan and frame), 'H23 | Table retained | mat_0000', 'mat_0002', 'mat_0020', 'mat_0031'", why="neighbours: not edited; the new parts are fitted to them"),
              dict(what="H14 | Dining | seat rim, fold hinge(.001), pivot parts, locking links, legs, feet; H23 | Dining | link pins, cheeks, stiffener, rivets", why="neighbours: not edited; hinge points and seat height unchanged"),
              dict(what="backrest, the other tables, curtain, towel", why="out of scope: no H22 seat object is near them")],
        load=dict(files={"H22 | Folding seat | seat cushion": "loads/seat-cushion.npz", "H22 | Folding seat | edge strip": "loads/edge-strip.npz"},
                  arrays=dict(position="static, ship cm, in the library object's vertex order", loaded="full seated load, ship cm, same order"),
                  blend="p(t) = position + (loaded - position) * t, t 0..1; the check walks t in 21 steps up and 21 back",
                  model=LOAD, facing="the sitter faces +Y (the table); knees over the Y 194 edge, sit bones at Y 165.5, 6.2 cm either side of X " + str(cx),
                  softAndFirm="firm core: one broad dish, at most .8 cm; soft topper: the two sit-bone bowls (1.8 cm) running into the thigh troughs (1.25 cm, fading toward the knees); "
                              "combined by a cubic norm, so the troughs join the bowls instead of adding to them",
                  movedVertices=int((moved > 1e-6).sum()), largestMoveCm=round(float(moved.max()), 3), deepestSinkCm=round(float((verts[:, 2] - loaded[:, 2]).max()), 3),
                  largestSideBulgeCm=round(float(bulge.max()), 3), frontEdgeSinkCm=round(float((sink * held)[(tag_of == "shoulder") & (verts[:, 1] > 190)].max()), 3)),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows},
        finishesNotInBaselineFile=sorted({r["finish"] for r in rows} - set(baseline["materials"])),
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(d["triangles"] for d in delete)))
    (package / "changes-h22-seat.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("SEAT BUILD", len(rows), "objects", record["triangles"])
    for r in rows:
        print(" ", r["object"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])
    print(json.dumps(fit))
    print(json.dumps({k: v for k, v in record["load"].items() if k in ("movedVertices", "largestMoveCm", "deepestSinkCm", "largestSideBulgeCm", "frontEdgeSinkCm")}))
    print("profile", np.round(prof, 3).tolist())


if __name__ == "__main__":
    main()
