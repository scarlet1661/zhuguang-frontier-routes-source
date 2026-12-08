"""Form a shallow closed die impression in each existing side of the MAIN958 deck."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from K01Nozzle832.model import build as io

base = lab / "Automation/Evidence/K01LiftDeck958/model"
out = base.parents[1] / "K01LiftDeck959/model"
key = "batch_002_part_00494"
parent = json.loads((base / "manifest.json").read_bytes())["parts"][key]
pivot = np.array(parent["sourcePivotCm"])


def side_faces(points, sign):
    return (np.max(abs(points[:, :, 0] - sign * 95), axis=1) < .001) & (points[:, :, 2].max(1) < pivot[2] + 1)


def press(mesh, yz, side):
    # All surviving boundary vertices (including collinear stations) remain welded.
    perimeter = np.unique(yz.reshape(-1, 2), axis=0)
    centre = (perimeter.max(0) + perimeter.min(0)) / 2
    rel = perimeter - centre
    perimeter = perimeter[np.argsort(np.arctan2(rel[:, 1], rel[:, 0]))]
    outward = np.array([side, 0., 0.])
    def point(p, depth):
        return np.array([side * (95 - depth), *p])

    # Elliptical runouts: the rim is broadest; the central floor ends earlier.
    angle = np.linspace(-np.pi/2, np.pi/2, 13)
    rings = []
    for radius, height, depth in [(13.5, 3.13, 0), (12.7, 2.91, .13), (11.1, 2.44, .76),
                                  (8.1, 1.75, 1.70), (6.0, 1.35, 2.08), (5.2, 1.18, 2.14)]:
        arc = np.stack([57.5 + radius * np.cos(angle), height * np.sin(angle)], axis=1)
        yz_ring = np.vstack((arc, -arc)) + centre
        rings.append(np.array([point(p, depth) for p in yz_ring]))
    io.stern.cap(mesh, perimeter, [rings[0][:, 1:]], point, 0., outward, 0)
    io.stern.cap(mesh, rings[-1][:, 1:], [], point, 2.14, outward, 0)
    for i, ring in enumerate(rings):
        tangent = np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0)
        if i == 0 or i == len(rings)-1:
            normals = np.tile(outward, (len(ring), 1))
        else:
            normals = io.norm(np.cross(tangent, rings[i+1]-rings[i-1]))
            normals[normals[:, 0]*side < 0] *= -1
        uv = ring[:, 1:] / 70.
        row = np.column_stack((ring, normals, uv, uv))
        if i:
            for j in range(len(row)):
                k = (j+1) % len(row)
                mesh.add([previous[j], previous[k], row[k], row[j]], 0)
        previous = row


def read(path):
    raw = io.source.batch_models(path, {key})[key]
    return raw, io.read_surface(raw, 100, pivot)


def keyface(face, slot):
    return (slot, tuple(sorted(tuple(v) for v in face[:,:3].round(4))))


def main():
    out.mkdir(parents=True, exist_ok=True)
    src = base / parent["fbx"]
    assert sha256(src.read_bytes()).hexdigest() == parent["sha256"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    raw, original = read(src)
    faces = np.asarray(original.faces)
    masks = [side_faces(faces[:, :, :3], s) for s in (-1, 1)]
    assert [int(m.sum()) for m in masks] == [6, 6], [m.sum() for m in masks]
    mesh = io.Surface()
    kept = Counter()
    for i, (face,slot) in enumerate(zip(original.faces, original.slots)):
        if not (masks[0][i] or masks[1][i]):
            mesh.faces.append(face)
            mesh.slots.append(slot)
            kept[keyface(face, slot)] += 1
    for mask, side in zip(masks, (-1, 1)):
        press(mesh, faces[mask, :, 1:3], side)
    io.HERE, io.ASSET, io.ORIGINS[key] = out, "/Game/Wayfarer", pivot
    row = io.register(key, mesh, parent["slotAssets"], list(raw["UV"]), parent["sha256"],
                      dict(sourcePivotCm=pivot.tolist()))
    _, saved = read(out / row["fbx"])
    actual = Counter(keyface(f,s) for f,s in zip(saved.faces,saved.slots))
    assert not kept - actual, f"{sum((kept-actual).values())} original faces changed"
    payload = {keyface(f,s): f for f,s in zip(saved.faces,saved.slots)}
    largest_normal_delta = 0.
    for i, (f, s) in enumerate(zip(original.faces, original.slots)):
        if not (masks[0][i] or masks[1][i]):
            again = payload[keyface(f,s)]
            order = np.argmin(np.linalg.norm(f[:,None,:3]-again[None,:,:3],axis=2),axis=1)
            assert np.array_equal(f[:,:3], again[order,:3]) and np.array_equal(f[:,6:], again[order,6:])
            delta = np.linalg.norm(io.norm(f[:,3:6])-io.norm(again[order,3:6]), axis=1).max()
            largest_normal_delta = max(largest_normal_delta, float(delta))
    normal_degrees = float(np.degrees(2*np.arcsin(largest_normal_delta/2)))
    assert normal_degrees < .02, normal_degrees
    # The replacement must have exactly the same open boundary as the faces it removes.
    def boundary(tris):
        edges = Counter(tuple(sorted((tuple(a), tuple(b)))) for tri in tris.round(3)
                        for a,b in zip(tri,np.roll(tri,-1,axis=0)))
        assert max(edges.values()) == 2
        return {edge for edge,n in edges.items() if n == 1}
    changed = np.array([f[:,:3] for f,s in zip(saved.faces,saved.slots) if keyface(f,s) not in kept])
    assert boundary(faces[masks[0]|masks[1],:,:3]) == boundary(changed)
    pts = np.array(saved.faces)[:,:,:3]
    tree = BVHTree.FromPolygons(pts.reshape(-1,3).tolist(),
                                np.arange(len(pts)*3).reshape(-1,3).tolist(), all_triangles=True)
    distances = {}
    for side in (-1,1):
        values = []
        for y in (0.,60.,65.,68.,70.,71.1,75.,78.):
            hit = tree.ray_cast((side*101,pivot[1]+y,pivot[2]-3.9),(-side,0,0))[0]
            values.append(round(95-side*hit.x,3))
        assert 2.13 < values[0] < 2.15 and values[1]>=values[2]>values[3]>values[4]>0
        assert max(abs(v) for v in values[-3:]) < .001
        distances[str(side)] = values
    assert row["boundsLocalCm"] == parent["boundsLocalCm"] and row["slots"] == parent["slots"]
    (out / "manifest.json").write_text(json.dumps({"parts":{key:row}},indent=2))
    (out.parent / "geometry.json").write_text(json.dumps(dict(
        preservedTriangles=sum(kept.values()), preservedNormalMaxDegrees=normal_degrees,
        sideFacesReplaced=12, newTriangles=row["triangles"],
        sectionIsClosedAgainstOriginal=True, originalDeckAndLoadingLip=True,
        recessDepthCmAtY=distances, atLocalYcm=[0,60,65,68,70,71.1,75,78],
        unpressedLengthBeforeCornerCm=8.35, footprintAndSlotsMatch=True),indent=2))

if __name__ == "__main__":
    main()
