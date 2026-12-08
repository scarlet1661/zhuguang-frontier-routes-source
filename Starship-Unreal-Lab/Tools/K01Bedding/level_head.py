"""Level the pillow-end tray rim, keeping the R1 seat, berth cabinet and bedding."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mattress_deck import world_mesh
from mattress_deck import BASE, CLOTH, DECK, MIRROR, outline, write_json


R1 = BASE / "mattress-and-deck-r1"
OUT = BASE / "level-head-r2"


def head_directions(inner, start, stop):
    """Outward normals on the tray opening's two quarters and its straight head."""
    xmin = inner[:, 0].min()
    r = inner[start, 0] - xmin
    ymin, ymax = inner[:, 1].min(), inner[:, 1].max()
    cx = xmin + r
    values = []
    for x, y in inner[start:stop, :2]:
        cy = np.clip(y, ymin + r, ymax - r)
        values.append(((x - cx) / r, (y - cy) / r))
    values = np.array(values)
    assert np.max(np.abs(np.linalg.norm(values, axis=1) - 1)) < 5e-5
    return values


def upper_contacts(deck, mattress):
    points, faces, tree = world_mesh(deck)
    pairs = tree.overlap(mattress)
    # The R1 mattress presses into the seating surface by 1.1 mm. Count only the lip.
    return sum(min(points[faces[i], 2]) > 59.65 for i, _ in pairs)


def main():
    meta = json.loads((R1 / "geometry.json").read_bytes())
    source = R1 / "K01-Bunk-Mattress-Deck-R1.blend"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == meta["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    board = bpy.data.objects[DECK]
    mesh = board.data
    original, faces, _ = world_mesh(board)
    points = original.copy()
    _, _, mattress = world_mesh(bpy.data.objects[CLOTH])
    prior_contacts = upper_contacts(board, mattress)

    # The R1 source stores closed loops from the cabinet top up the outer fold,
    # over the rolled lip, then down into the socket. The last vertex is the fan centre.
    first = int(np.flatnonzero(original[:, 2] > 53.02)[0])
    count = len(outline(0, 100, 0, 50, 5, long_edge=1, head_edge=25, foot_edge=1))
    rings = np.arange(first, len(points)-1).reshape(-1, count)
    rings_z = original[rings, 2].max(axis=1)
    top = rings_z.max()
    outer_id, inner_id = np.flatnonzero(np.isclose(rings_z, top, atol=.001))
    assert inner_id == outer_id+1 and abs(top-62.62) < .003
    inner = original[rings[inner_id]]
    # From the start of the aisle-side head quarter through the end of the wall-side quarter.
    start, stop = 1, 41
    head = slice(start, stop)
    n = head_directions(inner, start, stop)
    before = original[rings[outer_id]]
    old_drop = float(np.ptp(before[head, 2]))
    assert 1.8 < old_drop < 2.0

    def offsets(ring):
        end = inner[:, 0].min() - ring[:, 0].min()
        aisle = ring[:, 1].max() - inner[:, 1].max()
        wall = inner[:, 1].min() - ring[:, 1].min()
        return np.column_stack((end*n[:, 0], np.where(n[:, 1] >= 0, aisle, wall)*n[:, 1]))

    for level, ids in enumerate(rings):
        z = rings_z[level]
        # Remove the old lifting scoop from the exposed head only, including its folded return.
        points[ids[head], 2] = z
        if level <= outer_id:
            # Follow the same corner centres as the opening. Vary the width from the
            # head to the two already fitted long rails, without a corner flare.
            xy = original[ids]
            target = inner[head, :2] + offsets(xy)
            t = np.clip((z-53.)/(top-53.), 0., 1.)
            t = t*t*(3.-2.*t)
            points[ids[head], :2] = xy[head, :2] + t*(target-xy[head, :2])

    outer = points[rings[outer_id]]
    new_drop = float(np.ptp(outer[head, 2]))
    template = offsets(before)
    def band_error(ring):
        excess = ((ring[head, :2]-inner[head, :2]-template)*n).sum(axis=1)
        return float(max(abs(excess)))
    old_band_error, new_band_error = band_error(before), band_error(outer)
    assert new_drop < .005 and new_band_error < .015
    assert np.array_equal(points[:first], original[:first])
    assert np.array_equal(points[rings[-1]], original[rings[-1]])
    assert np.array_equal(points[original[:, 0] > 117], original[original[:, 0] > 117])
    new_head = points[rings[outer_id], 0].min()
    straight_width = inner[:, 0].min() - new_head
    assert abs(straight_width-6.15) < .005

    for i in np.flatnonzero(np.any(original!=points, axis=1)):
        mesh.vertices[int(i)].co = tuple(points[i]*MIRROR)
    mesh.update()
    # The flat metal between the two rolled edges gets a single plane normal at
    # the head. The bevels share those tangents and the other normals stay automatic.
    normals = np.zeros_like(points)
    normals[rings[outer_id][head], 2] = 1.
    normals[rings[inner_id][head], 2] = 1.
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    mesh.update()
    current, final_faces, final_tree = world_mesh(board)
    assert final_faces == faces and min(t.area for t in mesh.loop_triangles) > 1.e-8
    assert upper_contacts(board, mattress) == prior_contacts == 0
    for p in meta["supportPoints"]:
        x, y = p["xyCm"]
        hit = final_tree.ray_cast((x,y,68.), (0,0,-1.), 20.)[0]
        assert hit is not None and abs(hit.z-p["seatZ"]) < .005

    asset = dict(meta["assets"][DECK])
    local = current - asset["pivot"]
    asset["bounds"] = [local.min(axis=0).tolist(), local.max(axis=0).tolist()]
    OUT.mkdir(exist_ok=True)
    scene = OUT / "K01-Bunk-Level-Head-R2.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    check = dict(sourceBlendSha256=meta["blendSha256"], blendSha256=hashlib.sha256(scene.read_bytes()).hexdigest(),
                 assets={DECK:asset}, changedVertices=int(np.count_nonzero(np.any(original!=points,axis=1))),
                 headTopBeforeRangeCm=round(old_drop,4),headTopAfterRangeCm=round(new_drop,4),
                 headStraightWidthCm=round(straight_width,3),
                 maxCornerFlareVsTaperCm=[round(old_band_error,3),round(new_band_error,3)],
                 mattressLipIntersections=0, seatedContactsReused=len(meta["supportPoints"]),
                 desktopInstalled=False)
    write_json(OUT/"geometry.json",check)
    folder = OUT/"fbx"
    folder.mkdir(exist_ok=True)
    origin = np.array(asset["pivot"])*MIRROR
    for v in mesh.vertices:
        v.co = (np.array(v.co)-origin)/100.
    bpy.ops.object.select_all(action="DESELECT")
    board.select_set(True)
    bpy.context.view_layer.objects.active = board
    bpy.ops.export_scene.fbx(filepath=str(folder/(Path(asset["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("K-01 level head:", old_drop, new_drop, old_band_error, new_band_error, flush=True)


if __name__ == "__main__":
    main()
