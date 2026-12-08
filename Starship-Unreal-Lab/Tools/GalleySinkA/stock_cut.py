"""Open the two stock horizontal sheets while carrying their original corner UVs and normals."""
import importlib
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector, geometry


def triangulate(points, loops, extra_edges=()):
    constraints = set(tuple(sorted(e)) for e in extra_edges)
    for loop in loops:
        constraints.update(tuple(sorted((a, b))) for a, b in zip(loop, loop[1:] + loop[:1]))
    verts, _, triangles, *_ = geometry.delaunay_2d_cdt(
        [Vector(p) for p in points], sorted(constraints), [], 0, 0.00001)
    return np.asarray([tuple(p) for p in verts]), triangles


def inside_convex(p, loop):
    delta = np.roll(loop, -1, axis=0) - loop
    offset = p - loop
    cross = delta[:, 0]*offset[:, 1] - delta[:, 1]*offset[:, 0]
    return np.all(cross >= -1e-5) or np.all(cross <= 1e-5)


def source_surface(lab, row):
    addon = Path(bpy.utils.resource_path("LOCAL")) / "scripts/addons_core/io_scene_fbx"
    sys.path.insert(0, str(addon))
    import fbx2json
    importlib.reload(fbx2json)
    tree, _ = fbx2json.parse(str(lab / "SourceData/FBX" / row["fbx"]), use_namedtuple=True)
    objects = next(e for e in tree.elems if e.id == b"Objects")
    node = next(e for e in objects.elems if e.id == b"Geometry" and
                e.props[1].split(b"\0")[0].decode() == row["id"])

    def array(parent, name):
        return np.asarray(next(e for e in parent.elems if e.id == name).props[0])

    v = array(node, b"Vertices").reshape(-1, 3)*100 + np.asarray(row["origin"])*(1, -1, 1)
    idx = array(node, b"PolygonVertexIndex")
    assert np.array_equal(np.flatnonzero(idx < 0), np.arange(2, len(idx), 3))
    geom = v[np.where(idx < 0, -1-idx, idx)].reshape(-1, 3, 3)
    normals = next(e for e in node.elems if e.id == b"LayerElementNormal")
    normal_values = array(normals, b"Normals").reshape(-1, 3)[array(normals, b"NormalsIndex")]
    uv = []
    for layer in (e for e in node.elems if e.id == b"LayerElementUV"):
        uv.append(array(layer, b"UV").reshape(-1, 2)[array(layer, b"UVIndex")].reshape(-1, 3, 2))
    assert len(uv) == 2
    return geom, normal_values.reshape(-1, 3, 3), uv


def open_sheet(lab, row, z_level, hole_ship_xy, inner_depth):
    faces, normals, uvs = source_surface(lab, row)
    top = np.flatnonzero(np.max(np.abs(faces[:, :, 2] - z_level), axis=1) < .003)
    assert len(top) >= 8
    is_top = set(top)
    out_points, out_faces, new_normals, new_uv = [], [], [], [[], []]
    point_index = {}

    def add_face(pts, ns, uv):
        ids = []
        for p in pts:
            key = tuple(round(float(v), 5) for v in p)
            if key not in point_index:
                point_index[key] = len(out_points)
                out_points.append(list(p))
            ids.append(point_index[key])
        out_faces.append(ids)
        new_normals.extend(ns)
        for i in range(2):
            new_uv[i].extend(uv[i])

    for i, f in enumerate(faces):
        if i not in is_top:
            add_face(f, normals[i], [u[i] for u in uvs])

    planar = {}
    coords, edges = [], []
    for tri in faces[top]:
        ids = []
        for px, py, _ in tri:
            key = (round(px, 5), round(py, 5))
            if key not in planar:
                planar[key] = len(coords)
                coords.append(key)
            ids.append(planar[key])
        edges.extend(zip(ids, ids[1:] + ids[:1]))
    hole = np.asarray(hole_ship_xy) * (1, -1)
    start = len(coords)
    coords.extend(hole.tolist())
    cdt, triangles = triangulate(coords, [list(range(start, len(coords)))], edges)
    xy = faces[top, :, :2]
    inverses = np.linalg.inv(np.concatenate([xy, np.ones((*xy.shape[:2], 1))], axis=2))
    winding = np.sign(np.cross(faces[top[0],1]-faces[top[0],0], faces[top[0],2]-faces[top[0],0])[2])
    hole_edges = {}
    for indices in triangles:
        ids = list(indices)
        pts = cdt[ids]
        center = pts.mean(axis=0)
        if inside_convex(center, hole):
            continue
        weights = np.einsum("k,nkj->nj", [*center, 1], inverses)
        local = int(np.argmax(weights.min(axis=1)))
        assert weights[local].min() > -.0001
        direction = np.linalg.det(np.stack((pts[1]-pts[0], pts[2]-pts[0])))
        if direction*winding < 0:
            ids.reverse()
            pts = cdt[ids]
        src = top[local]
        bary = np.column_stack((pts, np.ones(3))) @ inverses[local]
        ns = bary @ normals[src]
        ns /= np.maximum(np.linalg.norm(ns, axis=1)[:,None], 1e-12)
        add_face(np.column_stack((pts, np.full(3, faces[top[0],0,2]))), ns, [bary @ u[src] for u in uvs])
        for a, b in zip(ids, ids[1:] + ids[:1]):
            key = tuple(sorted((a,b)))
            hole_edges[key] = hole_edges.get(key, 0)+1

    # The back of the cabinet pocket is below the original bowl. The basin has a short drain throat.
    center = hole.mean(axis=0)
    inner = set()
    for (a,b), count in hole_edges.items():
        midpoint = (cdt[a] + cdt[b])*.5
        if count == 1 and inside_convex(midpoint, hole * 1.0001 - center * .0001):
            inner.update((a,b))
    assert len(inner) >= len(hole)
    loop = sorted(inner, key=lambda i: math.atan2(*(cdt[i]-center)[::-1]))
    z = float(faces[top[0],0,2])
    for a,b in zip(loop, loop[1:] + loop[:1]):
        pa, pb = cdt[a], cdt[b]
        pts = np.array([[*pa,z],[*pb,z],[*pb,z-inner_depth],[*pa,z-inner_depth]])
        n = np.cross(pts[1]-pts[0],pts[2]-pts[0])
        n /= np.linalg.norm(n)
        tex = [[0,0],[np.linalg.norm(pb-pa)/8,0],[np.linalg.norm(pb-pa)/8,inner_depth/8],[0,inner_depth/8]]
        add_face(pts,[n]*4,[tex,tex])
    if row["id"] == "part_00162":
        pts = [[*cdt[i], z-inner_depth] for i in loop]
        tex = [(p[0]/8,p[1]/8) for p in pts]
        add_face(pts,[(0,0,1)]*len(pts),[tex,tex])
    m=bpy.data.meshes.new(row["id"])
    m.from_pydata(out_points, [], out_faces)
    m.update()
    mat=row["slots"][0]
    m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    for i, channel in enumerate(("UVMap","SurfaceUV")):
        layer=m.uv_layers.new(name=channel)
        layer.data.foreach_set("uv",np.asarray(new_uv[i],dtype="f").ravel())
    m.uv_layers.active_index=0
    for poly in m.polygons:
        poly.use_smooth=True
    m.normals_split_custom_set(np.asarray(new_normals).tolist())
    ob=bpy.data.objects.new(row["id"],m)
    bpy.context.collection.objects.link(ob)
    return ob, len(faces)-len(top)
