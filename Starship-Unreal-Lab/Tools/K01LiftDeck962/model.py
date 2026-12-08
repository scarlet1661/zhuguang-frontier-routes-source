"""Remove the six folding-rail feet from the accepted bed, using the original feet as the selection."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from K01LiftDeck961 import trim

base, io, pivot, key = trim.base, trim.io, trim.pivot, trim.key
out = trim.out.parents[1] / "K01LiftDeck962/model"


def signature(face, slot):
    return (slot, tuple(sorted(tuple(np.round(p[:3], 3)) for p in face)))


def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True, exist_ok=True)
    parent = json.loads((trim.out / "manifest.json").read_bytes())["parts"][key]
    source = trim.out / parent["fbx"]
    assert base.side.sha256(source.read_bytes()).hexdigest() == parent["sha256"]
    raw, mesh = base.side.read(source)
    mounts_file = base.d.previous / base.d.old["fbx"]
    _, mounts = base.side.read(mounts_file)
    targets = Counter(signature(f, s) for f, s in zip(mounts.faces, mounts.slots) if s != base.d.steel)
    count = sum(targets.values())
    kept = io.Surface()
    for face, slot in zip(mesh.faces, mesh.slots):
        sig = signature(face, slot)
        if targets[sig]:
            targets[sig] -= 1
        else:
            kept.faces.append(face)
            kept.slots.append(slot)
    assert count > 0 and not +targets, (count, sum((+targets).values()))
    io.HERE, io.ASSET, io.ORIGINS[key] = out, "/Game/Wayfarer", pivot
    row = io.register(key, kept, parent["slotAssets"], list(raw["UV"]), parent["sha256"],
                      dict(sourcePivotCm=pivot.tolist()))
    _, saved = base.side.read(out / row["fbx"])
    assert saved.slots == kept.slots and row["slots"] == parent["slots"]
    np.testing.assert_allclose(saved.faces, kept.faces, rtol=0, atol=.00025)
    points = np.asarray(saved.faces)[:, :, :3] - pivot
    tree = BVHTree.FromPolygons(points.reshape(-1, 3).tolist(),
                                np.arange(points.shape[0]*3).reshape(-1, 3).tolist(), all_triangles=True)
    levels = [float(tree.ray_cast((x, y, 35), (0,0,-1))[0].z)
              for x in (-92, 92) for y in (-76, 62.4, 71)]
    assert max(abs(z - 1.) for z in levels) < .01 and points[:,:,2].max() < 1.01
    (out/"manifest.json").write_text(json.dumps({"parts": {key: row}}, indent=2))
    (out.parent/"geometry.json").write_text(json.dumps(dict(beforeTriangles=parent["triangles"],
        removedFootTriangles=count, afterTriangles=row["triangles"], exposedDeckHeightsCm=levels,
        maxBedLocalZcm=float(points[:,:,2].max()), base=parent["sha256"], result=row["sha256"]),indent=2))


if __name__ == "__main__":
    make()
