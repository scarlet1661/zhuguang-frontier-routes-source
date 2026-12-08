"""Identify old surfaces from the real capture rays and find exposed stock left in front of the model."""
import importlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stock_parts import EVIDENCE, LAB, SOURCE, emit

sys.path.insert(0, str(Path(bpy.utils.resource_path("LOCAL")) / "scripts/addons_core/io_scene_fbx"))
import fbx2json


def stock_trees(rows):
    """Manifest batch geometry is local; produce trees in authoring-space centimetres."""
    verts, polys, names, oldmask, retiredmask = [], [], [], [], []
    keep_rows, fallback_rows = [], []
    retired = set(json.loads((EVIDENCE / "retired.json").read_bytes()))
    retired.update(json.loads((EVIDENCE / "runtime-retired.json").read_bytes()))
    by_name = {r["id"]: r for r in rows}
    native = LAB / "Automation/Evidence/Console603/native-r2/reload.json"
    shell_sections = next(m for m in json.loads(native.read_bytes())["meshes"]["part_00076"]["lods"]
                          if m["kind"] == "candidate" and m["lod"] == 0)["sections"]
    for batch in sorted({r["fbx"] for r in rows}):
        importlib.reload(fbx2json)
        tree, _ = fbx2json.parse(str(SOURCE / "FBX" / batch), use_namedtuple=True)
        for geo in next(x for x in tree.elems if x.id == b"Objects").elems:
            if geo.id != b"Geometry":
                continue
            name = geo.props[1].split(b"\0")[0].decode()
            if name not in by_name:
                continue
            r = by_name[name]
            origin = np.asarray(r["origin"])
            if name == "part_00076":
                s, = shell_sections
                v = (np.asarray(s["positions"]) + origin) * (1, -1, 1)
                f = np.asarray(s["indices"]).reshape(-1, 3)
            else:
                v = np.asarray(next(i for i in geo.elems if i.id == b"Vertices").props[0]).reshape(-1,3) * 100 + origin * (1,-1,1)
                idx = np.asarray(next(i for i in geo.elems if i.id == b"PolygonVertexIndex").props[0])
                f = np.where(idx < 0, -1 - idx, idx).reshape(-1, 3)
            if "/FlightPressureDoor/" in r["sourcePath"]:
                # Old halves have an animated offset; no camera probe across the entry relies on them.
                continue
            centre = (v.max(0) + v.min(0)) / 2
            extent = (v.max(0) - v.min(0)) / 2
            previous_hide = (755 <= centre[0] <= 920 and abs(centre[1]) <= 105
                             and 35 <= centre[2] <= 158 and extent.max() < 115)
            offset = len(verts)
            verts.extend(v.tolist())
            polys.extend((f + offset).tolist())
            names.extend([name] * len(f))
            oldmask.extend([not previous_hide] * len(f))
            retiredmask.extend([name not in retired] * len(f))
            (fallback_rows if name in retired else keep_rows).append(name)
    def make(mask):
        faces = [f for f, k in zip(polys, mask) if k]
        ids = [n for n, k in zip(names, mask) if k]
        return BVHTree.FromPolygons(verts, faces, all_triangles=True), ids
    return make(oldmask), make(retiredmask), make([True]*len(polys))


def first(tree, eye, ray):
    point, normal, i, dist = tree[0].ray_cast(eye, ray, 1100.)
    return (tree[1][i], float(dist)) if i is not None else ("", 1100.)


def scene_depth(scene, deps, eye, ray):
    pos = eye
    for _ in range(16):
        hit, point, _, _, obj, _ = scene.ray_cast(deps, pos, ray, distance=1100.)
        if not hit:
            return "", 1100.
        if obj.hide_render or not obj.visible_camera:
            pos = point + ray * .012
            continue
        return obj.name, (point-eye).length
    return "", 1100.


def ray_at(cam, x, y):
    m = np.asarray(cam["matrix"])
    tan = np.tan(np.radians(cam["horizontalFov"] / 2))
    local = np.array([(2*(x+.5)/1280 - 1)*tan, (1-2*(y+.5)/720)*tan*720/1280, -1.])
    ray = Vector(m[:3,:3] @ local)
    return ray.normalized()


def main():
    manifest = json.loads((SOURCE / "import-manifest.json").read_bytes())
    raw = manifest["parts"] + manifest["labels"]
    rows = [r for r in raw if r["boundsMax"][0] >= 415 and r["boundsMin"][0] <= 1100
            and r["boundsMin"][2] <= 300 and r["boundsMax"][2] >= -35
            and r["boundsMax"][1] >= -245 and r["boundsMin"][1] <= 245]
    old, claimed, baseline = stock_trees(rows)
    cameras = json.loads((LAB / "Automation/Evidence/K01HelmClayOptions/k01-line-cockpit/day/cameras.json").read_bytes())
    pilot = cameras["pilot-workspace"]
    eye = Vector(pilot["eye"])
    witnesses = []
    for y in (398, 431, 460):
        for x in (430, 502, 575, 646, 715):
            name, distance = first(old, eye, ray_at(pilot, x, y))
            witnesses.append({"pixel": [x,y], "firstRemainingStock": name, "depthCm": round(distance,2)})
    # Inventory acceleration uses authored render visibility, not viewport helper objects.
    scene = bpy.context.scene
    for obj in scene.objects:
        if obj.hide_render or not obj.visible_camera:
            obj.hide_set(True)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    samples = {}
    for camera in ("pilot-workspace", "heels", "over-shoulder", "knee-service", "demist-service"):
        cam = cameras[camera]
        eye = Vector(cam["eye"])
        unexpected = Counter()
        example = {}
        for y in range(6,720,12):
            for x in range(6,1280,12):
                direction = ray_at(cam, x, y)
                ident, d = first(claimed,eye,direction)
                if not ident:
                    continue
                target, z = scene_depth(scene,deps,eye,direction)
                if d < z - .35:
                    unexpected[ident] += 1
                    if ident not in example:
                        example[ident] = {"pixel":[x,y],"stockDepth":round(d,2),"authored":target,"authoredDepth":round(z,2)}
        samples[camera] = [{"id":n, "samples":v, **example[n]} for n,v in unexpected.most_common()]
    ids = {r["id"]:r["name"] for r in raw}
    for results in samples.values():
        for r in results:
            r["name"] = ids.get(r["id"])
    # Compare against the ORIGINAL game cabin itself at its real seated neutral
    # orientation. A grounded installation can affect sight through the original
    # glass even if its two Blender revisions have identical aperture masks.
    neutral = {"horizontalFov":76., "matrix":[[0,0,-1,725],[-1,0,0,0],[0,1,0,187],[0,0,0,1]]}
    eye=Vector((725.,0.,187.))
    glass_ids={"part_01821","part_01822","part_01823"}
    for ob in scene.objects:
        if ob.name.startswith(("Transparency |", "Side transparency |", "Canopy |")):
            ob.hide_set(True)
    bpy.context.view_layer.update()
    window_samples=Counter()
    added=Counter()
    hit_bounds=defaultdict(list)
    # Precompute constant camera basis without allocating an ndarray on each ray.
    tangent=float(np.tan(np.radians(76/2)))
    step=3
    for y in range(1,720,step):
        vertical=(1-2*(y+.5)/720)*tangent*720/1280
        for x in range(1,1280,step):
            horizontal=(2*(x+.5)/1280-1)*tangent
            direction=Vector((1.,-horizontal,vertical)).normalized()
            ident,d=first(baseline,eye,direction)
            if ident not in glass_ids:continue
            window_samples[ident]+=1
            hit,point,_,_,obj,_=scene.ray_cast(deps,eye,direction,distance=d-.35)
            if hit:
                added[obj.name]+=1
                hit_bounds[obj.name].append((x,y))
    apertures={"raysTested":len(range(1,720,step))*len(range(1,1280,step)),
               "pixelsBetweenRays":step,"eyeCm":list(eye),"fov":neutral["horizontalFov"],
               "originalGlassFirstHits":dict(window_samples),
               "newHitsBeforeOriginalGlass":[{"name":k,"samples":v,
                 "pixelBounds":[np.min(hit_bounds[k],axis=0).tolist(),np.max(hit_bounds[k],axis=0).tolist()]}
                      for k,v in added.most_common()]}
    emit("stock-forward-visibility.json",apertures)
    emit("sight-intersections.json", {"input":bpy.data.filepath, "sampledSourceParts":len(rows),
         "oldDeckPatch":"native restored mesh read from Console603, LOD0", "oldDeckWitnesses":witnesses,
         "apparentForeground":samples,
         "method":"Dense 12 px grid at 1280x720. Source FBX and native Console603 triangles vs evaluated authored-camera first surfaces. 0.35 cm tolerance. Candidate overlaps are reviewed with source IDs; maps also include exterior surfaces seen outside windows."})
    print("stock witnesses:", Counter(w["firstRemainingStock"] for w in witnesses))
    print({k: [(r["id"], r["samples"]) for r in v[:6]] for k,v in samples.items()})


if __name__ == '__main__':
    main()
