"""Restore the original R19 liner skin up to the existing formed R20 service opening."""
from collections import Counter

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


HOST = 'Hull lining | CockpitWallReturnRight'
OUTER = (102, 104, 103)  # R19 wall face 32, original front-facing winding.
MOUTH = tuple(range(120, 164))  # Swage in R20. Reuse all its boundary vertices.


def edge_loop(indices):
    return [(indices[i-1], indices[i]) for i in range(len(indices))]


def inside(point, loop):
    x,y = point
    crossings = 0
    for a,b in edge_loop(loop):
        if (a.y > y) != (b.y > y) and x < (b.x-a.x)*(y-a.y)/(b.y-a.y) + a.x:
            crossings += 1
    return crossings % 2


def surface_data(mesh):
    ids = OUTER + MOUTH
    points = [mesh.vertices[i].co.copy() for i in ids]
    root = points[0]
    normal = (points[1]-root).cross(points[2]-root).normalized()
    xaxis = (points[1]-root).normalized()
    yaxis = normal.cross(xaxis)
    flat = [Vector(((v-root).dot(xaxis), (v-root).dot(yaxis))) for v in points]
    if max(abs((v-root).dot(normal)) for v in points) > .001:
        raise ValueError('Existing perimeter has left the original wall plane')
    # An unconstrained convex hull is not sufficient; use the entire swage loop
    # as constraint edges and classify the resulting triangles geometrically.
    edges = edge_loop(tuple(range(3))) + edge_loop(tuple(range(3, len(ids))))
    coords, _, faces, input_ids, _, _ = delaunay_2d_cdt(flat, edges, [], 0, 1e-6)
    triangles = []
    for face in faces:
        center = sum((coords[i] for i in face), Vector((0., 0.))) / 3
        if inside(center, flat[3:]):
            continue
        if len(face) != 3 or any(len(input_ids[i]) != 1 for i in face):
            raise ValueError('Unexpected split on service opening or outer wall')
        a,b,c = [input_ids[i][0] for i in face]
        if (points[b]-points[a]).cross(points[c]-points[a]).dot(normal) < 0:
            b,c = c,b
        triangles.append((ids[a], ids[b], ids[c]))
    links = Counter(tuple(sorted(e)) for tri in triangles for e in edge_loop(tri))
    expected = set(tuple(sorted(e)) for e in edge_loop(OUTER) + edge_loop(MOUTH))
    if len(triangles) != 47 or {e for e,n in links.items() if n == 1} != expected or max(links.values()) != 2:
        raise ValueError('Repair does not close the original 3 edges and all 44 lip edges')
    outer_area = (points[1]-root).cross(points[2]-root).length/2
    mouth_area = abs(sum(flat[a].cross(flat[b]) for a,b in edge_loop(tuple(range(3,len(ids))))))/2
    areas = []
    for i,j,k in triangles:
        a,b,c = (mesh.vertices[n].co for n in (i,j,k))
        areas.append((b-a).cross(c-a).dot(normal)/2)
    if min(areas) <= 0 or abs(sum(areas) - (outer_area-mouth_area)) > .004:
        raise ValueError('Liner does not cover the precise original front plane')
    return triangles, dict(outerAreaCm2=outer_area, holeAreaCm2=mouth_area, addedAreaCm2=sum(areas),
                           areaErrorCm2=abs(sum(areas) - (outer_area-mouth_area)),
                           minTriangleAreaCm2=min(areas), restoredTriangles=len(triangles),
                           outerEdges=len(OUTER), openingEdges=len(MOUTH), frontNormal=list(normal))


def apply():
    obj = bpy.data.objects[HOST]
    mesh = obj.data
    triangles, _ = surface_data(mesh)
    if any(set(OUTER).intersection(p.vertices) and set(MOUTH).intersection(p.vertices) for p in mesh.polygons):
        raise ValueError('Exterior skin already joins the swaged opening')
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        for tri in triangles:
            face = bm.faces.new([bm.verts[i] for i in tri])
            face.material_index = 0
            face.smooth = False
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    return [HOST]
