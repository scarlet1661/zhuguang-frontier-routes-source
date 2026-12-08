"""CPU-only inspection of the K-01 folded bedside shelf in ship centimetres. Run with Blender -b."""
import json
import hashlib
import importlib
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-shelf-fold-a"
OPTICS = STUDY / "shelf-and-ceiling-a"
PILLOW_EYE = np.array([142., -232., 105.])
CREW_EYE = np.array([230., -130., 160.])
BASE_SCREEN = np.array([230., -177.72, 176.76])
SHIFT = np.array([80., -88., 0.])


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raw_fbx(path, rows):
    import fbx2json
    doc, _ = importlib.reload(fbx2json).parse(str(path), use_namedtuple=True)
    objects = next(e for e in doc.elems if e.id == b"Objects")
    for geometry in objects.elems:
        if geometry.id != b"Geometry":
            continue
        name = geometry.props[1].split(b"\0")[0].decode().removesuffix(".001")
        if name not in rows:
            continue
        props = {v.id: v.props[0] for v in geometry.elems if v.id in (b"Vertices", b"PolygonVertexIndex")}
        points = np.asarray(props[b"Vertices"]).reshape(-1, 3) * [100, -100, 100] + rows[name]["origin"]
        flat = np.array(props[b"PolygonVertexIndex"], dtype=int)
        ends = np.flatnonzero(flat < 0)
        flat[ends] = -flat[ends] - 1
        faces = np.split(flat, ends[:-1]+1) if len(ends) else []
        yield name, (points, faces)


def select_geometry(after):
    manifest = read(ROOT / "SourceData/import-manifest.json")
    rows = {r["id"]:r for r in manifest["parts"]+manifest["labels"]}
    nearby = {n:r for n,r in rows.items() if np.all(np.asarray(r["boundsMax"]) >= [65,-320,60])
              and np.all(np.asarray(r["boundsMin"]) <= [365,-115,270])}
    mesh = {}
    for file in sorted({r["fbx"] for r in nearby.values()}):
        mesh.update(raw_fbx(ROOT/"SourceData/FBX"/file, nearby))
    layers = ["turned-back-b/pillow-b-fit", "bedside-wall-b", "shelf-and-ceiling-a",
              "living-service-wall-b/r2-stock-face", "living-service-wall-b/b3-long-sweep",
              "living-service-wall-b/b4-continuous-liner/r1-clock-fit", "living-service-wall-b/a1-flush-panels",
              "berth-reading-lamp-c/reference-fit", "berth-postcard-c"]
    for layer in layers:
        for file in sorted((STUDY/layer/"fbx").glob("*.fbx")):
            mesh.update(raw_fbx(file, nearby))
    candidate = {}
    if after:
        for file in sorted((OUT/"fbx").glob("*.fbx")):
            parts = dict(raw_fbx(file, rows))
            assert len(parts) == 1, file
            candidate.update(parts)
        assert candidate and "part_02638" in candidate, "expected revised lens in candidate"
        mesh.update(candidate)
    return mesh, candidate


class Scene:
    def __init__(self, parts):
        verts, faces, owners = [], [], []
        for name, (points, polygons) in parts.items():
            start = len(verts)
            verts.extend(points.tolist())
            faces.extend((poly+start).tolist() for poly in polygons)
            owners.extend([name]*len(polygons))
        self.tree = BVHTree.FromPolygons(verts, faces)
        self.owners = owners

    def cast(self, eye, target):
        delta = target-eye
        dist = np.linalg.norm(delta)
        axis = Vector(delta/dist)
        hit, _, index, length = self.tree.ray_cast(Vector(eye)+axis*.002, axis, float(dist+.048))
        if hit is None:
            return None, None, None
        return self.owners[index], float(length)+.002, np.array(hit)


def optical_targets(chart, plate):
    texture = OPTICS/"projection-focus/T_K01_BerthStarSlide.png"
    assert digest(texture) == plate["sha256"]
    image = bpy.data.images.load(str(texture))
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    rgba = np.empty(w*h*4, dtype=np.float32)
    image.pixels.foreach_get(rgba)
    rgb = np.flipud(rgba.reshape(h, w, 4))[:,:,:3]
    y, x = np.nonzero(rgb.max(axis=2) > 0)
    points = (np.array(chart["centre"]) + (((x+.5)/w-.5)*plate["span"][0])[:,None]*chart["axisU"]
              + (((y+.5)/h-.5)*plate["span"][1])[:,None]*chart["axisV"])
    return points


def coverage(scene, origin, targets):
    blocked = Counter()
    worst = 0.
    seen = []
    for pos in targets:
        name, _, hit = scene.cast(origin, pos)
        ok = name == "part_02253" and np.linalg.norm(hit-pos) <= .03
        if ok:
            worst = max(worst, abs(float(hit[2]-pos[2])))
        else:
            blocked[name or "miss"] += 1
        seen.append(ok)
    return dict(visible=int(sum(seen)), total=len(seen), otherFirstHits=dict(blocked),
                maxRoofPlaneErrorCm=round(worst,6)), np.array(seen)


def station_trace(scene, shift):
    centre = BASE_SCREEN+shift
    direction = (centre-CREW_EYE)/np.linalg.norm(centre-CREW_EYE)
    normal = np.array([0,1,0])
    face = scene.cast(CREW_EYE, centre-direction*2)[0]
    return dict(eyeCm=CREW_EYE.tolist(), targetCm=centre.tolist(), rangeCm=round(float(np.linalg.norm(centre-CREW_EYE)),3),
                frontCosine=round(float(normal@(-direction)),3), visualMeshBeforeStop=face,
                visibilityTraceEndOffsetCm=2)


def headroom(mesh, candidate, roof):
    pillow = Scene({"part_01297":mesh["part_01297"]})
    structure = Scene(candidate)
    p = mesh["part_01297"][0]
    nearest, _, idx, d = structure.tree.find_nearest(Vector(PILLOW_EYE))
    pillow_columns = 0
    above = Counter()
    minimum_headspace = float("inf")
    for x in np.arange(np.ceil(p[:,0].min()),p[:,0].max(),1):
        for y in np.arange(np.ceil(p[:,1].min()),p[:,1].max(),1):
            name, _, start = pillow.cast(np.array([x,y,120]),np.array([x,y,55]))
            if name:
                pillow_columns += 1
                name, distance, _ = structure.cast(start, np.array([x,y,roof]))
                if name:
                    above[name] += 1
                    minimum_headspace = min(minimum_headspace,distance)
    return dict(pillowId="part_01297", verticalGridStepCm=1, columnsOnPillow=pillow_columns,
                candidateOverhead=dict(above), minGapToCandidateIfOverheadCm=round(minimum_headspace,3) if above else None,
                eyeCm=PILLOW_EYE.tolist(), closestNewAssetToEye=structure.owners[idx], distanceCm=round(d,3),
                pointCm=np.round(np.asarray(nearest),3).tolist())


def main():
    addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(addon.parent))
    chart = read(OPTICS/"optics.json")
    plate = read(OPTICS/"projection-focus/plate.json")
    targets = optical_targets(chart, plate)
    baseline, _ = select_geometry(False)
    before = Scene(baseline)
    old_lens = np.array(chart["lens"])
    old_lit, old_lit_mask = coverage(before, old_lens, targets)
    old_eye, old_eye_mask = coverage(before, PILLOW_EYE, targets)
    base = dict(projector=old_lit, pillowEye=old_eye, logStation=station_trace(before, np.zeros(3)))
    print("Installed geometry:",base, flush=True)
    if "--before-only" in sys.argv:
        return
    mesh, changed = select_geometry(True)
    report = read(OUT/"geometry.json")
    new_lens = np.array(report["newLensCm"])
    after = Scene(mesh)
    new_lit, new_lit_mask = coverage(after, new_lens, targets)
    new_eye, new_eye_mask = coverage(after, PILLOW_EYE, targets)
    screen = station_trace(after, SHIFT)
    near = headroom(mesh, changed, chart["centre"][2])
    results = dict(baseline=base, candidate=dict(projector=new_lit, pillowEye=new_eye, logStation=screen,
                   pillowHeadroom=near), activeSlideTexelCentres=len(targets),
                   newlyOccludedFromLens=int(np.sum(old_lit_mask & ~new_lit_mask)),
                   newlyOccludedFromPillow=int(np.sum(old_eye_mask & ~new_eye_mask)),
                   receiver=chart["receiver"], targetSpanCm=plate["span"], oldLensCm=old_lens.tolist(),
                   newLensCm=new_lens.tolist(), privateFBX={f.name:digest(f) for f in (OUT/"fbx").glob("*.fbx")})
    (OUT/"clearance.json").write_text(json.dumps(results,indent=2)+"\n", encoding="utf8")
    print(json.dumps(results,indent=2), flush=True)


if __name__ == "__main__":
    main()
