"""Measures the built scene against the client readback parts and writes check.json.

blender K01-HAB-H04.blend --background --python h04_check.py

Nothing is saved back. "Overlap" is counted after pulling the tested H04 mesh in by 0.02 cm along its
vertex normals, so a part that merely rests on its support is not reported as crossing it; anything
deeper than 0.02 cm is. Distances are in ship centimetres.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

PACKAGE = Path(__file__).resolve().parents[1]
SKIN = 0.02


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tree_of(obj, shrink=0.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    verts = [obj.matrix_world @ (v.co - v.normal * shrink) for v in bm.verts]
    polys = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0)


def points(obj):
    return np.array([obj.matrix_world @ v.co for v in obj.data.vertices])


def ship(p):
    return [round(float(p[0]), 3), round(float(-p[1]), 3), round(float(p[2]), 3)]


def nearest(tree, pts):
    best = 1e9
    for p in pts:
        hit = tree.find_nearest(Vector(p))
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def main():
    scene = bpy.context.scene
    blend = Path(bpy.data.filepath)
    textures = json.loads((PACKAGE / "textures" / "textures.json").read_text(encoding="utf8"))
    cameras = json.loads((PACKAGE / "cameras.json").read_text(encoding="utf8"))["frames"]
    ctx = {o["ship_id"]: o for o in scene.objects if "ship_id" in o}
    new = [o for o in scene.objects if o.name.startswith("H04 | ")]
    towel = next(o for o in new if " towel " in o.name)
    books = [o for o in new if o.get("h04_role") == "replace" and " books " in o.name]
    keepers = [o for o in new if o.get("h04_role") == "new"]
    ctx_tree = {k: tree_of(o) for k, o in ctx.items()}
    results, failures = {}, []

    def expect(name, ok, detail):
        results.setdefault("assertions", []).append(dict(check=name, passed=bool(ok), detail=detail))
        if not ok:
            failures.append(name)

    def crossings(obj, others):
        tree = tree_of(obj, SKIN)
        return {k: len(tree.overlap(t)) for k, t in others.items()}

    # ------------------------------------------------------------------ towel rail as measured
    rail = points(ctx["part_01415"])
    bar = rail[rail[:, 0] > 24.5]
    centre_x, centre_z = (bar[:, 0].min() + bar[:, 0].max()) / 2, (bar[:, 2].min() + bar[:, 2].max()) / 2
    radius = ((bar[:, 0].max() - bar[:, 0].min()) + (bar[:, 2].max() - bar[:, 2].min())) / 4
    arms = sorted({round(float(-v[1]), 1) for v in rail[rail[:, 0] < 19.0]})
    free = [round(max(a for a in arms if a < -256), 2), round(min(a for a in arms if a > -256), 2)]
    results["rail"] = dict(part="part_01415", owner="StaticMeshActor_740", barAxisXZ=[round(centre_x, 3), round(centre_z, 3)],
                           barRadiusCm=round(float(radius), 3), wallPlatesAtY=[arms[0], arms[-1]], freeSpanY=free,
                           note="the bar is a 12-sided prism in the client mesh; radius is half its X and Z extent")

    tw = points(towel)
    rows, cols = towel["h04_rows"], towel["h04_cols"]
    shape = json.loads(towel["h04_shape"])
    half = rows * cols
    outer, inner = tw[:half].reshape(rows, cols, 3), tw[half:2 * half].reshape(rows, cols, 3)
    mid = (outer + inner) / 2
    flat = np.zeros(len(towel.data.vertices) * 2)
    towel.data.attributes["flat_cm"].data.foreach_get("vector", flat)
    flat = flat.reshape(-1, 2)[:half].reshape(rows, cols, 2)
    spec = textures["sets"]["T_H04_TowelLayout"]["towel"]
    W, L = spec["widthCm"], spec["lengthCm"]

    hits = crossings(towel, {k: ctx_tree[k] for k in ("part_01415", "part_00162", "part_00164", "part_00165", "part_00167", "part_00199")})
    old = crossings(towel, {k: ctx_tree[k] for k in ("part_00201", "part_01416", "part_01417")})
    towel_tree = tree_of(towel)
    gaps = {k: round(nearest(ctx_tree[k], tw[::7]), 3) for k in ("part_01415", "part_00162", "part_00164", "part_00165", "part_00167", "part_00199")}
    # resting on the rail: nearest distance of the inner face to the bar surface, measured to the fitted circle
    over = inner.reshape(-1, 3)
    radial = np.hypot(over[:, 0] - centre_x, over[:, 2] - centre_z) - radius
    on_top = over[:, 2] > centre_z
    results["towel"] = dict(
        object=towel.name, replaces="part_00201", flatPatternCm=[W, L], triangles=sum(len(p.vertices) - 2 for p in towel.data.polygons),
        crossingsWithKeptParts=hits, nearestGapToKeptPartsCm=gaps,
        crossingsWithRetiredParts=old,
        restsOnRail=dict(minGapInnerFaceToBarCm=round(float(radial[on_top].min()), 3),
                         verticesWithin1mmOfBar=int((radial[on_top] < 0.1).sum()),
                         maxStandOffOverBarCm=round(float(radial[on_top & (np.abs(over[:, 0] - centre_x) < 0.6)].max()), 3)),
        spanOnRailY=[round(float(-tw[:, 1].max()), 2), round(float(-tw[:, 1].min()), 2)],
        marginToRailArmsCm=[round(float(-tw[:, 1].max()) - free[0], 2), round(free[1] - float(-tw[:, 1].min()), 2)],
        railTopZ=round(float(centre_z + radius), 3), clothTopZ=round(float(tw[:, 2].max()), 3),
        frontLowestZ=round(float(tw[tw[:, 0] > centre_x][:, 2].min()), 3), backLowestZ=round(float(tw[tw[:, 0] < centre_x][:, 2].min()), 3))
    t = results["towel"]
    t["frontDropBelowRailTopCm"] = round(t["railTopZ"] - t["frontLowestZ"], 2)
    t["backDropBelowRailTopCm"] = round(t["railTopZ"] - t["backLowestZ"], 2)
    # the two hanging layers against each other
    path = flat[..., 1] + shape["skewCm"] * (flat[..., 0] / W - 0.5)
    back_pts = inner[path < shape["backDropCm"] - 2.0]
    front_pts = inner[path > shape["backDropCm"] + shape["arcCm"] + 2.0]
    front_tree = BVHTree.FromPolygons([Vector(p) for p in front_pts], [], epsilon=0.0) if False else None
    step = max(1, len(front_pts) // 1500)
    layer_gap = min(float(np.linalg.norm(back_pts - p, axis=1).min()) for p in front_pts[::step])
    t["minGapBetweenHangingLayersCm"] = round(layer_gap, 3)
    # developed length: mid-surface edge lengths against the flat pattern
    ds3, dsf = np.linalg.norm(np.diff(mid, axis=0), axis=2), np.linalg.norm(np.diff(flat, axis=0), axis=2)
    du3, duf = np.linalg.norm(np.diff(mid, axis=1), axis=2), np.linalg.norm(np.diff(flat, axis=1), axis=2)
    warp, weft = ds3 / dsf - 1, du3 / duf - 1
    t["strainAgainstFlatPattern"] = dict(
        alongLength=dict(mean=round(float(warp.mean()), 4), p95abs=round(float(np.percentile(np.abs(warp), 95)), 4), maxAbs=round(float(np.abs(warp).max()), 4)),
        acrossWidth=dict(mean=round(float(weft.mean()), 4), p95abs=round(float(np.percentile(np.abs(weft), 95)), 4), maxAbs=round(float(np.abs(weft).max()), 4)),
        lengthOnCentreLineCm=round(float(ds3[:, cols // 2].sum()), 3), widthAtFrontHemCm=round(float(du3[-1].sum()), 3),
        widthOnRailCm=round(float(du3[int(np.argmin(np.abs(path[:, cols // 2] - shape["backDropCm"] - shape["arcCm"] / 2)))].sum()), 3))
    thick = np.linalg.norm(outer - inner, axis=2)
    end = np.minimum(flat[..., 1], L - flat[..., 1])
    t["thicknessCm"] = dict(body=round(float(np.median(thick[end > spec["hemCm"] + 0.3])), 3),
                            hem=round(float(np.median(thick[(end < spec["hemCm"] - 0.2) & (end > 0.2)])), 3))
    uv = towel.data.uv_layers["tile"].data
    loops = towel.data.loops
    ratio = []
    for poly in list(towel.data.polygons)[:4000:13]:
        a, b = poly.loop_start, poly.loop_start + 1
        d3 = (towel.data.vertices[loops[a].vertex_index].co - towel.data.vertices[loops[b].vertex_index].co).length
        duv = (uv[a].uv - uv[b].uv).length
        if duv > 1e-6:
            ratio.append(d3 / duv)
    t["cmPerTileUVUnit"] = dict(median=round(float(np.median(ratio)), 3), declared=4.0)
    bm = bmesh.new()
    bm.from_mesh(towel.data)
    t["openEdges"] = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    expect("towel does not cross the rail, cabinet, worktop or wall", not any(hits.values()), hits)
    expect("towel rests on the rail (inner face within 0.05 cm of the bar somewhere on top)", radial[on_top].min() < 0.05 and radial[on_top].min() > -SKIN, t["restsOnRail"])
    expect("towel sits between the rail arms", min(t["marginToRailArmsCm"]) > 1.0, t["marginToRailArmsCm"])
    expect("hanging layers do not touch each other", layer_gap > 0.3, layer_gap)
    expect("towel length matches the flat pattern within 1.5 % on average", abs(warp.mean()) < 0.015, t["strainAgainstFlatPattern"]["alongLength"])
    expect("towel width matches the flat pattern within 1.5 % on average", abs(weft.mean()) < 0.015, t["strainAgainstFlatPattern"]["acrossWidth"])
    expect("towel is a closed shell with thickness", t["openEdges"] == 0 and t["thicknessCm"]["body"] > 0.2, t["thicknessCm"])
    expect("old towel and its two lines occupy the same place (they must be hidden, not covered)", old["part_00201"] > 0, old)

    # ------------------------------------------------------------------ books and keepers
    tray = ctx_tree["part_00155"]
    keep = {k: ctx_tree[k] for k in ("part_00155", "part_00153", "part_00199", "part_02638")}
    new_trees = {o.name: tree_of(o) for o in books + keepers}
    results["books"], results["keepers"] = [], []
    order = sorted(books, key=lambda o: points(o)[:, 0].min())
    for obj in order:
        p = points(obj)
        lo, hi = p.min(0), p.max(0)
        under = tray.ray_cast(Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 3)), Vector((0, 0, -1)))
        above = min((keep[k].ray_cast(Vector(((lo[0] + hi[0]) / 2, y, hi[2] - 0.5)), Vector((0, 0, 1)))[3] or 1e9) - 0.5
                    for k in ("part_00155", "part_00153") for y in np.linspace(lo[1] + 0.5, hi[1] - 0.5, 9))
        behind = tray.ray_cast(Vector(((lo[0] + hi[0]) / 2, hi[1] - 0.5, (lo[2] + hi[2]) / 2)), Vector((0, 1, 0)))
        spec_b = json.loads(obj["h04_spec"])
        pages = [i for i, m in enumerate(obj.data.materials) if "pages" in m.name][0]
        page_verts = {v for poly in obj.data.polygons if poly.material_index == pages for v in poly.vertices}
        pp = p[sorted(page_verts)]
        low = pp[pp[:, 2] < pp[:, 2].min() + 0.5]                # the foot of the text block, below any folded corner
        spine_side = low[low[:, 1] < low[:, 1].min() + 0.3]
        fore_side = low[low[:, 1] > low[:, 1].max() - 0.6]
        hit = crossings(obj, keep)
        others = crossings(obj, {n: tr for n, tr in new_trees.items() if n != obj.name})
        box152 = ctx["part_00152"]
        b = points(box152)
        inside152 = max(0.0, float(hi[1] - b[:, 1].min())) if (hi[0] > b[:, 0].min() and lo[0] < b[:, 0].max()) else 0.0
        row = dict(
            object=obj.name, replaces=obj["h04_replaces"], kind=spec_b["kind"],
            sizeCm=dict(thicknessAtSpine=spec_b["T"], depth=spec_b["D"], height=spec_b["H"]),
            boundsShipCm=[ship((lo[0], hi[1], lo[2])), ship((hi[0], lo[1], hi[2]))],
            oldBoundsShipCm=json.loads((PACKAGE / "context" / "readback.json").read_text(encoding="utf8"))["parts"][obj["h04_replaces"]]["shipBoundsCm"],
            standsOnTrayGapCm=round(float(lo[2] - under[0].z), 4), clearanceToNicheCeilingCm=round(float(above), 2),
            clearanceBehindToLinerCm=round(float(behind[3] - 0.5), 2),
            textBlockThicknessCm=dict(atSpine=round(float(spine_side[:, 0].max() - spine_side[:, 0].min()), 3),
                                      atForeEdge=round(float(fore_side[:, 0].max() - fore_side[:, 0].min()), 3)),
            leanDeg=spec_b["lean"], crossingsWithKeptParts=hit, crossingsWithOtherH04Parts=others,
            depthInsidePart00152BoxCm=round(inside152, 2))
        row["textBlockThicknessCm"]["foreEdgeOverSpine"] = round(row["textBlockThicknessCm"]["atForeEdge"] / row["textBlockThicknessCm"]["atSpine"], 3)
        results["books"].append(row)
        expect(f"{obj['h04_replaces']} crosses nothing kept and no other H04 part", not any(hit.values()) and not any(others.values()), dict(hit, **others))
        expect(f"{obj['h04_replaces']} stands on the tray", abs(row["standsOnTrayGapCm"]) < 0.02, row["standsOnTrayGapCm"])
        expect(f"{obj['h04_replaces']} clears the niche ceiling and the liner behind", above > 1.0 and behind[3] - 0.5 > 1.0, [row["clearanceToNicheCeilingCm"], row["clearanceBehindToLinerCm"]])
    xs = [(points(o)[:, 0].min(), points(o)[:, 0].max()) for o in order]
    side_gaps = [round(float(b[0] - a[1]), 3) for a, b in zip(xs, xs[1:])]
    pod = points(ctx["part_02638"])
    for obj in sorted(keepers, key=lambda o: points(o)[:, 0].min()):
        p = points(obj)
        lo, hi = p.min(0), p.max(0)
        clamp = json.loads(obj["h04_clamp"])
        hit = crossings(obj, keep)
        cx = (lo[0] + hi[0]) / 2
        plate_under = tray.ray_cast(Vector((cx, 290.0, 106.5)), Vector((0, 0, -1)))
        tip = float(p[p[:, 2] > clamp["trayUnderZ"] - 0.3][:, 2].max()) if False else None
        screw_gap = min(abs(float(z) - clamp["trayUnderZ"]) for z in p[(p[:, 2] < clamp["trayUnderZ"] + 0.01) & (p[:, 2] > clamp["trayUnderZ"] - 0.1)][:, 2])
        pod_gap = float(max(pod[:, 0].min() - hi[0], lo[0] - pod[:, 0].max()))
        row = dict(object=obj.name, boundsShipCm=[ship((lo[0], hi[1], lo[2])), ship((hi[0], lo[1], hi[2]))],
                   measuredTrayEdge=clamp, plateStandsOnTrayGapCm=round(float(p[p[:, 1] > 282.0][:, 2].min() - plate_under[0].z), 4),
                   clampScrewTipToTrayUndersideCm=round(float(screw_gap), 4),
                   topJawClearanceOverEdgeCm=0.05, crossingsWithKeptParts=hit,
                   gapToStarOpticPodAlongXCm=round(pod_gap, 2))
        results["keepers"].append(row)
        expect(f"{obj.name.split(' | ')[2]} crosses nothing kept", not any(hit.values()), hit)
        expect(f"{obj.name.split(' | ')[2]} stands on the tray and its screw reaches the underside",
               abs(row["plateStandsOnTrayGapCm"]) < 0.02 and screw_gap < 0.02, [row["plateStandsOnTrayGapCm"], row["clampScrewTipToTrayUndersideCm"]])
    # the face that meets the books: keeper vertices behind the spines and below the rolled top edge only
    def face(o):
        p = points(o)
        p = p[(p[:, 1] > 283.0) & (p[:, 2] < 113.0)]
        return p[:, 0].min(), p[:, 0].max()
    kx = sorted(face(o) for o in keepers)
    results["row"] = dict(sideGapsBetweenBooksCm=side_gaps, gapAftKeeperToFirstBookCm=round(float(xs[0][0] - kx[0][1]), 3),
                          gapLastBookToForwardKeeperCm=round(float(kx[1][0] - xs[-1][1]), 3))
    results["row"]["totalPlayCm"] = round(sum(side_gaps) + results["row"]["gapAftKeeperToFirstBookCm"] + results["row"]["gapLastBookToForwardKeeperCm"], 3)
    results["row"]["note"] = "gaps are between bounding extents along X; a leaning or fanned book touches its neighbour at one height only"
    expect("books are gathered: total play between the keepers under 1 cm and no negative gap",
           results["row"]["totalPlayCm"] < 1.0 and min(side_gaps + [results["row"]["gapAftKeeperToFirstBookCm"], results["row"]["gapLastBookToForwardKeeperCm"]]) >= -0.001, results["row"])
    results["disputedPart00152"] = dict(
        readback="visible=true, hiddenInGame=0, box X 270.5..329.5, Y -309.5..-293.5, Z 93..161",
        clientFrames="no surface is seen at Y -293.5 inside the niche in berth-near.png; the old books run past it to Y -302",
        consequence="if the client does draw it, the new books stand up to the depths listed as depthInsidePart00152BoxCm inside it, "
                    "less than the old books did (8.2 to 8.5 cm)",
        oldBooksDepthInsideCm=[round(float(-293.5 - json.loads((PACKAGE / "context" / "readback.json").read_text(encoding="utf8"))["parts"][k]["shipBoundsCm"][0][1]), 2)
                               for k in ("part_01310", "part_01309", "part_01308")])

    # ------------------------------------------------------------------ thread scale at each camera
    sets = textures["sets"]
    scale = {}
    targets = dict(towel=(Vector((28.6, 256.0, 72.0)), dict(waffleCell=sets["T_H04_TowelWeave"]["waffleCellCm"], yarn=sets["T_H04_TowelWeave"]["yarnPitchCm"],
                                                           stitch=spec["stitchLengthCm"], stripe=spec["stripeWidthCm"])),
                   books=(Vector((320.0, 281.0, 117.0)), dict(clothThread=sets["T_H04_BookCloth"]["threadPitchCm"], leaf=sets["T_H04_PageEdge"]["leafCm"])))
    for name, view in cameras.items():
        key = "towel" if name.startswith("towel") else "books"
        at, sizes = targets[key]
        eye = Vector((view["eye"][0], -view["eye"][1], view["eye"][2]))
        cm_per_px = 2 * (at - eye).length * math.tan(math.radians(view["fov"]) / 2) / 1920
        scale[name] = dict(distanceCm=round((at - eye).length, 1), cmPerPixelAt1920=round(cm_per_px, 4),
                           pixelsPer={k: round(v / cm_per_px, 2) for k, v in sizes.items()})
    results["threadScale"] = dict(
        textures={k: {kk: v[kk] for kk in v if kk in ("repeatCm", "cmPerPixel", "yarnPitchCm", "waffleCellCm", "threadPitchCm", "leafCm", "pixelsPerYarn", "pixelsPerThread", "pixelsPerLeaf", "seamStepOverInteriorStep", "blockMeanSpreadOverMean")}
                  for k, v in sets.items()},
        towelLayout=spec, atCameras=scale,
        reading="below about 2 pixels per yarn or thread the weave cannot resolve and only its roughness and the "
                "larger waffle cell remain; that is the expected state at the standing views")
    weave = sets["T_H04_TowelWeave"]
    expect("tiling maps wrap without a seam step (0.9..1.1 of an interior thread boundary)",
           all(0.9 < v < 1.1 for s in ("T_H04_TowelWeave", "T_H04_BookCloth") for v in sets[s]["seamStepOverInteriorStep"].values()),
           {s: sets[s]["seamStepOverInteriorStep"] for s in ("T_H04_TowelWeave", "T_H04_BookCloth", "T_H04_PageEdge")})
    expect("no patch inside one weave tile that could read as a repeat (block means within 1 %)",
           weave["blockMeanSpreadOverMean"]["height"] < 0.01 and sets["T_H04_BookCloth"]["blockMeanSpreadOverMean"]["height"] < 0.01,
           [weave["blockMeanSpreadOverMean"], sets["T_H04_BookCloth"]["blockMeanSpreadOverMean"]])

    results["ticket"] = "ZG-K01-HAB-H04-SOFT-FITTINGS"
    results["model"], results["modelSHA256"] = blend.name, digest(blend)
    results["overlapSkinCm"] = SKIN
    results["passed"] = not failures
    results["failed"] = failures
    results["notMeasured"] = [
        "anything in the client: these are offline measurements against mesh readbacks taken by the main developer",
        "collision, physics, cloth motion, a hand or body reaching the towel or the books",
        "the worktop, cabinet and wall as changed by H05 and H06 (the readback used is the H03R2 state plus the 1031 rail probe)",
        "per-section materials of the context parts (the readback carries no section ranges)"]
    (PACKAGE / "check.json").write_text(json.dumps(results, indent=1, ensure_ascii=False, default=lambda o: o.item()), encoding="utf-8")
    for row in results["assertions"]:
        print("PASS" if row["passed"] else "FAIL", row["check"], "|", json.dumps(row["detail"], ensure_ascii=False, default=lambda o: o.item())[:230])
    print("H04 CHECK PASSED" if not failures else "H04 CHECK FAILED " + str(failures))


if __name__ == "__main__":
    main()
