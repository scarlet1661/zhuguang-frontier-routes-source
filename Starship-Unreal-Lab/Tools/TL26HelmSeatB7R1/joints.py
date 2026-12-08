"""Measure both mounting feet on the reopened LOD0, in native ship centimetres."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from TL26HelmSeatB7R1.scope import ART, BASE, OUT, PACK, PART, read, sha, write

sys.path.insert(0, str(HERE.parent / "TL26HelmSeatB7"))
from geometry import label_triangles, triangles, native_function
from measure import ray


def groups(selection, native):
    data = np.load(ART / selection["pack"] / "data/pieces.npz", allow_pickle=False)
    offset = np.r_[0, np.cumsum(data["n"])]
    polys = [(str(data["piece"][i]), data["pts"][offset[i]:offset[i + 1]])
             for i in np.flatnonzero(data["part"] == PART)]
    surfaces = triangles(native)
    labels = label_triangles(surfaces, polys)
    assert labels.all() and not any("+" in x for x in labels)
    return surfaces, labels


def signatures(faces):
    def signature(face):
        start = min(range(len(face)), key=lambda i: tuple(face[i]))
        return tuple(np.roll(face, -start, axis=0).flatten())
    return Counter(signature(face) for face in faces)


def measure_foot(neck, shell, zmin, zmax):
    zone = neck[(neck[:, :, 2].min(1) >= zmin - .001) & (neck[:, :, 2].max(1) <= zmax + .001)]
    face_normals = np.cross(zone[:, 1] - zone[:, 0], zone[:, 2] - zone[:, 0])
    front = []
    for tri in zone[np.abs(face_normals[:, 0]) > .9 * np.linalg.norm(face_normals, axis=1)]:
        centre = tri.mean(0)
        hits = ray(neck, centre + [0.005, 0, 0], [1., 0, 0])
        if not len(hits):
            front.append(tri)
    front = np.asarray(front)
    assert len(front) == 24, (zmin, len(front))
    cross = np.cross(front[:, 1] - front[:, 0], front[:, 2] - front[:, 0])
    area = np.linalg.norm(cross, axis=1).sum() / 2
    depths, remaining = [], []
    for tri in front:
        centre = tri.mean(0)
        points = np.concatenate(([centre], centre + .9 * (tri - centre),
                                  centre + .45 * (tri + np.roll(tri, -1, axis=0) - 2 * centre)))
        for point in points:
            back = ray(shell, point, [-1., 0, 0])
            forward = ray(shell, point, [1., 0, 0])
            assert len(back) and len(forward), point
            depths.append(back.min())
            remaining.append(forward.min())

    distance, _, _ = native_function()(neck, shell)
    return dict(surfaceDistanceCm=distance, frontTriangles=len(front),
                contactFaceAreaCm2=round(float(area), 4), nativeInteriorSamples=len(depths),
                embedCm=[float(min(depths)), float(max(depths))],
                remainingShellCm=[float(min(remaining)), float(max(remaining))])


def run():
    selection = read(OUT / "selection.json")
    new_spec, old_spec = selection["after"][PART], selection["before"][PART]
    new, new_labels = groups(new_spec, read(OUT / "native-delta.json")[new_spec["asset"]])
    old, old_labels = groups(old_spec, read(BASE / "native-delta.json")[old_spec["asset"]])
    same = signatures(new[new_labels != "neck_plate"]) == signatures(old[old_labels != "neck_plate"])
    assert same
    sys.path.insert(0, str(ART / PACK / "source"))
    from b2_kit import read_fbx
    new_fbx, metadata, _ = read_fbx(str(ART / new_spec["file"]))
    old_fbx, old_metadata, _ = read_fbx(str(ART / old_spec["file"]))
    shared = sum((signatures(new_fbx) & signatures(old_fbx)).values())
    assert shared == 840 and metadata == old_metadata
    neck = np.ascontiguousarray(new[new_labels == "neck_plate"])
    former = read(BASE / "geometry/neck-plate-connections.json")["results"]
    result = {}
    for key, label, zspan in (("neckToBackShell", "back_shell_rnd", (92.5, 99.)),
                              ("neckToHeadShell", "headrest_shell_rnd", (115., 121.5))):
        result[key] = measure_foot(neck, np.ascontiguousarray(new[new_labels == label]), *zspan)
        result[key]["baselineSurfaceDistanceCm"] = former[key]["cm"]
    ok = all(r["surfaceDistanceCm"] < 1e-7 and .08 <= r["embedCm"][0] <= r["embedCm"][1] <= .12
             and r["remainingShellCm"][0] > .70 for r in result.values())
    unchanged = [k for k in selection["before"] if selection["before"][k] == selection["after"][k]]
    assert len(unchanged) == 48
    report = dict(source="Reopened UE LOD0 only; source geometry used for group names. Same compiled "
                         "triangle-surface distance function as B7. Each native foot cap measured with "
                         "7 interior samples per triangle along +/-X. Area is the sum of cap triangle areas.",
                  nativeDeltaSHA256=sha(OUT / "native-delta.json"),
                  results=result, unchangedShipMeshes=len(unchanged),
                  unchangedNonNeckNativeTriangles=int(sum(new_labels != "neck_plate")),
                  exactNativeNonNeckMatch=same, identicalFbxPolygonsWithNormalsAndBothUVs=shared,
                  identicalNodeMaterialAndUVMetadata=True, passed=ok)
    write(OUT / "geometry/neck-plate-connections.json", report)
    print(report)
    assert ok


if __name__ == "__main__":
    run()
