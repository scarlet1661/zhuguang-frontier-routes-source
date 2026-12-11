"""Measured checks of K01-HAB-H18-softgoods.blend against the readback and the baseline objects that stay.

blender --python h18_check.py -- <package dir>

Loads only the library and the copies in context/. Writes check.json; last line H18 CHECK PASSED or FAILED.
All lengths in cm, ship frame (+Y starboard). "crossings" are pairs of triangles of two meshes that cut each other.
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

ALLOWED = {"Canvas1036": 41.28, "Twill1036": 25.2, "Ivory1036": 30.0}
RIM_TOP = 62.62          # part_00146 bed base rim


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stats(values, digits=3):
    values = np.asarray(values, dtype=float)
    if not len(values):
        return None
    return dict(min=round(float(values.min()), digits), p05=round(float(np.percentile(values, 5)), digits),
                median=round(float(np.median(values)), digits), p95=round(float(np.percentile(values, 95)), digits),
                max=round(float(values.max()), digits), n=int(len(values)))


def tree(verts, tris):
    return BVHTree.FromPolygons(np.asarray(verts, dtype=float).tolist(), np.asarray(tris).tolist(), all_triangles=True)


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    library = package / "K01-HAB-H18-softgoods.blend"
    change = json.loads((package / "changes-h18.json").read_text(encoding="utf8"))
    fails, report = [], dict(library=library.name, librarySHA256=digest(library))
    if change["librarySHA256"] != report["librarySHA256"]:
        fails.append("changes-h18.json names another library file")

    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        inventory = dict(objects=list(src.objects), meshes=list(src.meshes), materials=list(src.materials), images=list(src.images),
                         collections=list(src.collections), node_groups=list(src.node_groups), cameras=list(src.cameras), lights=list(src.lights))
        dst.objects = list(src.objects)
    report["inventory"] = inventory
    print("inventory", json.dumps(inventory))
    expected = [f"H18 | Sleep | {n}" for n in ("fitted sheet", "pillowcase", "pillow insert", "duvet")]
    if sorted(inventory["objects"]) != sorted(expected) or inventory["images"] or inventory["node_groups"] or inventory["cameras"] or inventory["lights"]:
        fails.append("library holds something other than the four replacement objects")
    if sorted(inventory["materials"]) != sorted(set(r["finish"] for r in change["changes"])):
        fails.append("library materials differ from the material map")

    new, integrity = {}, {}
    for obj in dst.objects:
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        loose = sum(1 for v in bm.verts if not v.link_faces)
        open_edges = sum(1 for e in bm.edges if not e.is_manifold)
        volume = bm.calc_volume(signed=True)
        small = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
        bm.free()
        mesh.calc_loop_triangles()
        co = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        tris = np.array([t.vertices[:] for t in mesh.loop_triangles])
        uv = np.array([tuple(d.uv) for d in mesh.uv_layers[0].data])
        tri_loops = np.array([t.loops[:] for t in mesh.loop_triangles])
        p, q = co[tris], uv[tri_loops]
        area3 = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
        e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
        area2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
        ok = (area2 > 1e-9) & (area3 > 1e-6)
        scale = np.sqrt(area3[ok] / area2[ok])
        finish = mesh.materials[0].name
        identity = all(abs(a - b) < 1e-9 for row_a, row_b in zip(obj.matrix_world, np.eye(4)) for a, b in zip(row_a, row_b))
        row = dict(material=finish, materialHasNodes=bool(mesh.materials[0].use_nodes and mesh.materials[0].node_tree and len(mesh.materials[0].node_tree.nodes) > 0),
                   uvLayers=[l.name for l in mesh.uv_layers], vertices=len(co), triangles=len(tris), looseVertices=loose,
                   nonManifoldEdges=open_edges, volumeCm3=round(volume, 1), facesUnderTenMillionthCm2=small, identityTransform=identity,
                   boundsMin=co.min(0).round(3).tolist(), boundsMax=co.max(0).round(3).tolist(),
                   cmPerUvUnit=stats(scale, 2), declaredRepeatCm=ALLOWED.get(finish),
                   uvWithin10pctOfRepeat=round(float(np.mean(np.abs(scale / ALLOWED.get(finish, 1) - 1) < 0.10)), 4))
        integrity[obj.name] = row
        new[obj.name] = (co, tris, tree(co, tris))
        if len(mesh.materials) != 1 or finish not in ALLOWED or row["uvLayers"] != ["Surface"] or open_edges or loose or volume <= 0 or not identity:
            fails.append(f"{obj.name}: breaks the baseline emit() convention")
        listed = next(r for r in change["changes"] if r["object"] == obj.name)
        if listed["triangles"] != len(tris) or listed["finish"] != finish:
            fails.append(f"{obj.name}: changes-h18.json row differs from the mesh")
    report["integrity"] = integrity
    sheet, case, insert, duvet = (new[n] for n in expected)

    # ---- context ----
    back_meta = json.loads((package / "context/readback.json").read_text(encoding="utf8"))["parts"]
    back = np.load(package / "context/readback.npz")
    base_meta = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))["objects"]
    base = np.load(package / "context/baseline.npz")
    deleted = {d["object"] for d in change["delete"]}
    others = {}
    for ident, part in back_meta.items():
        if not part["retired"]:
            others[ident] = (back[ident + "_v"].astype(float), back[ident + "_t"])
    for row in base_meta:
        if row["object"].startswith(("H14 | ", "H03 | ")) and row["object"] not in deleted:
            others[row["object"]] = (base[row["key"] + "_v"].astype(float), base[row["key"] + "_t"])
    crossings = []
    for name, (co, tris, tr) in new.items():
        lo, hi = co.min(0), co.max(0)
        for other, (v, t) in others.items():
            if (v.max(0) < lo - 0.01).any() or (v.min(0) > hi + 0.01).any():
                continue
            hits = tr.overlap(tree(v, t))
            if hits:
                crossings.append([name, other, len(hits)])
                where = np.unique(np.round(co[tris[[h[0] for h in hits]]].mean(1)), axis=0)
                print("  crossing", name, other, len(hits), where[:12].tolist(), flush=True)
        for other in expected:
            if other > name:
                hits = tr.overlap(new[other][2])
                if hits:
                    crossings.append([name, other, len(hits)])
                    where = np.unique(np.round(co[tris[[h[0] for h in hits]]].mean(1)), axis=0)
                    print("  crossing", name, other, len(hits), where[:40].tolist(), flush=True)
    report["crossings"] = crossings
    report["testedAgainst"] = dict(readbackParts=sum(1 for k in others if k.startswith("part_")), baselineObjectsKept=sum(1 for k in others if not k.startswith("part_")))
    if crossings:
        fails.append(f"{len(crossings)} crossing pairs")

    def down(point, target, reach=30.0):
        hit = target.ray_cast(Vector((point[0], point[1], point[2] + 0.001)), Vector((0, 0, -1)), reach)
        return None if hit[0] is None else point[2] - hit[0].z

    # ---- sheet on the mattress ----
    mattress = tree(np.concatenate([others["part_00147"][0], others["part_01411"][0]]),
                    np.concatenate([others["part_00147"][1], others["part_01411"][1] + len(others["part_00147"][0])]))
    gaps = [mattress.find_nearest(Vector(p))[3] for p in sheet[0]]
    report["sheet"] = dict(vertexDistanceToMattress=stats(gaps), hemZ=round(float(sheet[0][:, 2].min()), 3), bedBaseRimTopZ=RIM_TOP,
                           hemAboveRim=round(float(sheet[0][:, 2].min() - RIM_TOP), 3),
                           gather=json.loads((package / "sim/sheet.json").read_text(encoding="utf8"))["maxGatherCm"])
    if max(gaps) > 1.2 or sheet[0][:, 2].min() < RIM_TOP:
        fails.append("sheet stands off the mattress or reaches the bed base rim")

    # ---- pillow on the sheet ----
    co = case[0]
    centre = co.mean(0)
    low = co[co[:, 2] < centre[2]]
    under = np.array([g for g in (down(p, sheet[2]) for p in low) if g is not None])
    footprint = (co[:, 0].max() - co[:, 0].min()) * (co[:, 1].max() - co[:, 1].min())
    old = {r["object"]: r for r in base_meta}
    report["pillow"] = dict(undersideGapToSheet=stats(under), shareOfUndersideWithin0p5=round(float(np.mean(under < 0.5)), 3),
                            heightAboveSheet=round(float(co[:, 2].max() - (co[:, 2].min())), 2), planCm=[round(float(co[:, 0].max() - co[:, 0].min()), 2), round(float(co[:, 1].max() - co[:, 1].min()), 2)],
                            baselinePillow=dict(boundsMin=old["H14 | Sleep | pillow"]["boundsMin"], boundsMax=old["H14 | Sleep | pillow"]["boundsMax"]),
                            boundsDeltaMin=(co.min(0) - old["H14 | Sleep | pillow"]["boundsMin"]).round(2).tolist(),
                            boundsDeltaMax=(co.max(0) - old["H14 | Sleep | pillow"]["boundsMax"]).round(2).tolist(),
                            insertInsideCaseBounds=bool((insert[0].min(0) >= co.min(0)).all() and (insert[0].max(0) <= co.max(0)).all()),
                            rest=json.loads((package / "sim/pillow.json").read_text(encoding="utf8"))["rest"])
    if under.min() < -0.02:
        fails.append("pillow underside below the sheet")

    # ---- duvet ----
    built = np.load(package / "sim/duvet-built.npz")
    top, lowskin, pat, edge, mid = built["top"], built["low"], built["pattern"], built["edge"], built["base"]
    flat_low = lowskin.reshape(-1, 3)
    on_top = np.array([down(p, sheet[2], 8.0) for p in flat_low], dtype=object)
    lying = np.array([g for g, p in zip(on_top, flat_low) if g is not None and p[2] > 79.5 and p[0] < 320 and p[1] < -195], dtype=float)
    # hang on the aisle side: horizontal gap between underside and the sheet on the mattress side
    aisle = flat_low[(flat_low[:, 2] < 74.0) & (flat_low[:, 0] < 318)]
    side_gap = []
    for p in aisle:
        hit = sheet[2].ray_cast(Vector((p[0], p[1], p[2])), Vector((0, -1, 0)), 20.0)
        if hit[0] is not None:
            side_gap.append(p[1] - hit[0].y)
    foot = flat_low[(flat_low[:, 2] < 74.0) & (flat_low[:, 1] < -196)]
    foot_gap = []
    for p in foot:
        hit = sheet[2].ray_cast(Vector((p[0], p[1], p[2])), Vector((-1, 0, 0)), 20.0)
        if hit[0] is not None:
            foot_gap.append(p[0] - hit[0].x)
    # hang direction: last rows before the aisle hem, away from the corners
    nj, ni = mid.shape[:2]
    cols = [i for i in range(ni) if 180 < pat[nj // 2, i, 0] < 305]
    hem_row, upper_row = nj - 1, max(j for j in range(nj) if edge[j, ni // 2] >= 6.0 and pat[j, ni // 2, 1] > -200)
    vec = mid[hem_row, cols] - mid[upper_row, cols]
    lean = np.degrees(np.arccos(np.clip(-vec[:, 2] / np.linalg.norm(vec, axis=1), -1, 1)))
    # stretch of the solved surface against its flat pattern
    def strain(axis):
        d3 = np.linalg.norm(np.diff(mid, axis=axis), axis=-1)
        d2 = np.linalg.norm(np.diff(pat, axis=axis), axis=-1)
        ok = d2 > 0.6
        return (d3[ok] / d2[ok] - 1) * 100
    # bend between neighbouring faces of the visible skin
    n = np.cross(np.diff(top, axis=1)[:-1], np.diff(top, axis=0)[:, :-1])
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    turn = np.degrees(np.arccos(np.clip(np.concatenate([(n[:, 1:] * n[:, :-1]).sum(-1).ravel(), (n[1:] * n[:-1]).sum(-1).ravel()]), -1, 1)))
    body = edge[:-1, :-1] > 3.0
    turn_body = np.degrees(np.arccos(np.clip(np.concatenate([((n[:, 1:] * n[:, :-1]).sum(-1))[body[:, 1:] & body[:, :-1]], ((n[1:] * n[:-1]).sum(-1))[body[1:] & body[:-1]]]), -1, 1)))
    pad = tree(*others["part_00153"])
    pad_gap = [pad.find_nearest(Vector(p))[3] for p in duvet[0][duvet[0][:, 1] < -270]]
    old_duvet = old["H14 | Sleep | duvet"]
    # plaid: where the pattern lines cross the middle of the bed
    row = nj // 3
    col = ni // 2
    frac_s = ((pat[row, :, 0] - 247.45) / 41.28) % 1
    frac_t = ((pat[:, col, 1] + 235.74) / 41.28) % 1
    stripes_x = [round(float(np.interp(0.5, frac_s[k:k + 2], top[row, k:k + 2, 0])), 2) for k in range(ni - 1) if frac_s[k] < 0.5 <= frac_s[k + 1]]
    stripes_y = [round(float(np.interp(0.5, frac_t[k:k + 2], top[k:k + 2, col, 1])), 2) for k in range(nj - 1) if frac_t[k] < 0.5 <= frac_t[k + 1] and top[k, col, 2] > 80]
    report["duvet"] = dict(undersideGapToSheetWhereLying=stats(lying), shareLyingWithin0p5=round(float(np.mean(lying < 0.5)), 3),
                           aisleHangGapToMattressSide=stats(side_gap), footHangGapToMattressEnd=stats(foot_gap),
                           aisleHangLeanFromVerticalDeg=stats(lean, 2), hemZ=dict(aisle=stats(mid[hem_row, cols, 2], 2), foot=stats(mid[nj // 6: nj * 2 // 3, -1, 2], 2)),
                           hemAboveBedBaseRim=round(float(duvet[0][:, 2].min() - RIM_TOP), 2),
                           thicknessCm=stats(np.linalg.norm(top - lowskin, axis=-1)[edge > 3.0]),
                           strainPercent=dict(alongBed=stats(strain(1), 2), acrossBed=stats(strain(0), 2)),
                           bendBetweenNeighbourFacesDeg=dict(wholeTop=stats(turn, 2), awayFromBinding=stats(turn_body, 2)),
                           clearanceUnderWallPad=stats(pad_gap),
                           baselineDuvet=dict(boundsMin=old_duvet["boundsMin"], boundsMax=old_duvet["boundsMax"]),
                           boundsDeltaMin=(duvet[0].min(0) - old_duvet["boundsMin"]).round(2).tolist(),
                           boundsDeltaMax=(duvet[0].max(0) - old_duvet["boundsMax"]).round(2).tolist(),
                           plaidLinesX=dict(new=stripes_x, baseline=[185.53, 226.81, 268.09, 309.37]),
                           plaidLinesY=dict(new=stripes_y, baseline=[-256.39, -215.09]),
                           rest=json.loads((package / "sim/duvet.json").read_text(encoding="utf8"))["rest"])
    if lying.min() < -0.02 or min(side_gap) < -0.02 or duvet[0][:, 2].min() < RIM_TOP:
        fails.append("duvet underside inside the sheet or resting on the bed base")

    # ---- curtain ----
    curtain = np.concatenate([others[k][0] for k in ("H14 | Sleep | gather", "H14 | Sleep | piped seam.002")])
    hem = curtain[curtain[:, 2] < curtain[:, 2].min() + 3.0]
    clear = {}
    for name in expected:
        tr = new[name][2]
        near = [tr.find_nearest(Vector(p))[3] for p in hem]
        below = [g for g in (down(p, tr, 60.0) for p in hem) if g is not None]
        clear[name] = dict(nearest=round(float(min(near)), 2), hemPointsWithThisBelow=len(below), leastHeightAbove=round(float(min(below)), 2) if below else None)
    report["curtain"] = dict(object="H14 | Sleep | gather (+ piped seam.002), kept", hemZ=[round(float(curtain[:, 2].min()), 2), round(float(hem[:, 2].max()), 2)],
                             planXY=[curtain[:, :2].min(0).round(2).tolist(), curtain[:, :2].max(0).round(2).tolist()], clearance=clear,
                             note="the curtain hangs from its track at Z 235; nothing of the bedding touches or carries it")
    if min(c["nearest"] for c in clear.values()) < 0.5:
        fails.append("bedding within 0.5 cm of the curtain")

    report["triangles"] = change["triangles"]
    report["fails"] = fails
    (package / "check.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("crossings", "sheet", "pillow", "duvet", "curtain", "triangles"):
        print(key, json.dumps(report[key], ensure_ascii=False))
    for name, row in integrity.items():
        print(name, json.dumps(row, ensure_ascii=False))
    print("H18 CHECK", "PASSED" if not fails else "FAILED " + "; ".join(fails))


if __name__ == "__main__":
    main()
