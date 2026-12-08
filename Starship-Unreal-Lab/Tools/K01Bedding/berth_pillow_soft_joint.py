"""Shape the pillow end of the existing Reading B upholstery; dimensions are ship cm."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import berth_b_column_joints as column
import berth_reading_b_joints_niche as prior

g = prior.g
src = prior.OUT
dest = g.STUDY / "berth-reading-zone-b-pillow-joint/soft"


def load(folder, name):
    path, = (g.STUDY / folder).glob("*.blend")
    with bpy.data.libraries.load(str(path), link=False) as (_, data):
        data.objects = [name]
    return data.objects[0]


def dot(v):
    return np.array(v) * g.MIRROR


def meshes():
    return {name: load(folder, name) for name, folder in (
        ("part_00156", "berth-reading-zone-b-joints/left/final"),
        ("part_00147", "turned-back-b/mattress-and-deck-r1"),
        ("part_00146", "underbunk-fronts/sliding-e"),
        ("part_01297", "turned-back-b/pillow-b-finish"),
        ("part_01298", "turned-back-b/pillow-b-finish"),
        ("part_01296", "turned-back-b/blanket-wool-finish"),
        ("part_01301", "berth-reading-zone-b-joints/backing"),
    )}


def inspect():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = meshes()
    for name, o in obs.items():
        if o is None: continue
        xyz = np.array([dot(v.co) for v in o.data.vertices])
        print(name, xyz.min(axis=0).round(2), xyz.max(axis=0).round(2))
    for tag in ("part_00147", "part_00146", "part_01297", "part_01296"):
        if not obs[tag]: continue
        tree = column.surface(obs[tag])
        for x in (143., 151., 165., 184., 200.):
            result = []
            for y in (-305., -298., -292., -290., -286., -282., -276.):
                hit = tree.ray_cast(Vector((x, -y, 155.)), Vector((0., 0., -1.)))
                result.append(round(hit[0].z, 2) if hit[0] else None)
            print(tag, x, result)


def reshape(x, y, z):
    if x >= 201.0:
        return x, y, z
    edge = 1.0-prior.b.ease((x-prior.b.X0)/5.0)
    # Leave 2.3 mm between the live steel and the textile return along the
    # whole shared edge, including the short section above the new tuck.
    end_x = x + .43*edge
    if z >= 113.0:
        return end_x, y, z
    bottom, _ = prior.b.outer(max(x, prior.b.X0))
    from_hem = max(z-bottom, 0.0)
    # The duvet's folded end rises above the mattress at station 166. The
    # tighter first roll clears that end; the finer second roll dies into the rail.
    taper = .82*(1.0-prior.b.ease((x-150.0)/22.0)) + .18*(1.0-prior.b.ease((x-150.0)/51.0))
    height = 1.0-prior.b.ease((z-90.5)/22.5)
    # The upholstery drops behind the pillow. Its leading face curls back
    # underneath and the rear wall seam sits higher than the visible fold.
    roll = math.exp(-(from_hem / 5.2)**2)
    towards_rear = prior.b.ease((-y-295.0)/10.5)
    inset = (1.0-edge)*(1.0-towards_rear)*2.6*roll*taper
    tuck = taper*height*(7.55 + edge*2.15 - 1.55*towards_rear*roll)
    return end_x, y-inset, z-tuck


def finish():
    before = json.loads((src / "geometry.json").read_bytes())
    blend, = src.glob("*.blend")
    assert g.digest(blend) == before["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    bpy.context.preferences.filepaths.save_version = 0
    pad = bpy.data.objects["part_00153"]
    dest.mkdir(exist_ok=True, parents=True)
    original = np.array([v.co[:] for v in pad.data.vertices])
    revised = original.copy()
    for i, coord in enumerate(original):
        revised[i] = np.asarray(reshape(*(coord*g.MIRROR))) * g.MIRROR
    revised = revised.astype(np.float32)
    changed = np.flatnonzero(np.any(original!=revised, axis=1))
    assert len(changed) and np.all(original[changed,0]<201.01)
    assert np.all((original[changed,2]<113.01)|(original[changed,0]<147.81))
    # Keep the texel scale on the extended cloth. Reuse the projection of each
    # existing face so that no seam or UV moves on the rest of the cushion.
    for face in pad.data.polygons:
        indices = np.array(face.vertices[:])
        if not np.any(np.abs(original[indices]-revised[indices])>0.0):
            continue
        for layer, cm in zip(pad.data.uv_layers, (prior.b.old.SWATCH_CM, 100.0), strict=True):
            coords = np.array([layer.data[k].uv[:] for k in face.loop_indices])
            axes = min(((0,1),(0,2),(1,2)),key=lambda ab: np.max(np.abs(original[indices][:,ab]/cm-coords)))
            assert np.max(np.abs(original[indices][:,axes]/cm-coords))<.0001
            for k,uv in zip(face.loop_indices, revised[indices][:,axes]/cm):
                layer.data[k].uv = uv
    for i in changed:
        pad.data.vertices[int(i)].co = revised[i]
    pad.data.update()
    fbx = Path(before["assets"]["part_00153"]["asset"]).name+".fbx"
    assert g.digest(src/"fbx"/fbx) == before["assets"]["part_00153"]["sha256"]
    dest_blend = dest/"K01-B-Pillow-Upholstery-Return.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(dest_blend))
    neigh = meshes()
    pad_tree = column.surface(pad)
    intersections = {}
    old_neigh = {"part_01301"}
    region = [p for p in pad.data.polygons if any(i in set_changed for i in p.vertices)] if (set_changed:=set(changed)) else []
    pad.data.calc_loop_triangles()
    touched_ids = {p.index for p in region}
    from mathutils.bvhtree import BVHTree
    triangles = [t.vertices[:] for t in pad.data.loop_triangles if t.polygon_index in touched_ids]
    def partial_tree(points):
        return BVHTree.FromPolygons(points, triangles, all_triangles=True)
    old_t, new_t = partial_tree(original), partial_tree(revised)
    for tag, obj in neigh.items():
        assert obj, tag
        tree = column.surface(obj)
        old_hits, new_hits = old_t.overlap(tree),new_t.overlap(tree)
        intersections[tag] = {"changedZoneBefore":len(old_hits), "changedZoneAfter":len(new_hits),
            "fullAfter":len(pad_tree.overlap(tree))}
        if tag not in old_neigh:
            if new_hits:
                hits = revised[[i for ti,_ in new_hits for i in triangles[ti]]]*g.MIRROR
                print("Overlap bounds",tag,hits.min(0),hits.max(0), flush=True)
            assert not new_hits, (tag, intersections[tag])
        else:
            assert len(new_hits)<=len(old_hits), (tag,intersections[tag])
    measurements = []
    for x in (143.,147.,151.,158.,168.,177.,190.,201.):
        z = prior.b.outer(x)[0]
        y = prior.cloth_point((x,prior.b.pad_y(x,z),z))[1]
        xx,yy,zz = reshape(x,y,z)
        measurements.append(dict(original=[x,y,z], revised=[xx,yy,zz]))
    check = dict(changedVertices=len(changed),totalVertices=len(revised), unchangedElsewhere=True,
            sampledBottomSeamCm=measurements, intersections=intersections)
    g.OUT=dest
    assets = g.export([pad])
    row=assets["part_00153"]
    row["bindings"] = before["assets"]["part_00153"]["bindings"]
    row["sha256"] = g.digest(dest/"fbx"/fbx)
    assert row["slots"]==before["assets"]["part_00153"]["slots"] and row["triangles"]==before["assets"]["part_00153"]["triangles"]
    report=dict(assets=assets,sourceRelative=blend.relative_to(g.STUDY).as_posix(),sourceBlendSha256=before["blendSha256"],
        blendSha256=g.digest(dest_blend),physical=check,testOnly=True,addCollision=False,desktopInstalled=False)
    (dest/"geometry.json").write_text(json.dumps(report, indent=2),encoding="utf8")
    print(json.dumps(check, indent=2))


if __name__ == "__main__":
    inspect() if "--inspect" in sys.argv else finish()
