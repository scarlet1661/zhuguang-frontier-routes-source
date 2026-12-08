"""Seat the two lower ends, cheek returns and mullion feet of the mounted MAIN864 pressing."""
from pathlib import Path
import json
import sys

import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Retainer855.model import build as source
from K01Brow852 import lip
from K01Recess854.visibility import overlay

BASE = TOOLS / 'K01Rim864/model'
EVIDENCE = TOOLS.parent / 'Automation/Evidence'
OUT = EVIDENCE / 'K01Joints865/review'


def transition(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3.-2.*t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


def rebuild_normals(data, before, positions, indices):
    # Transport each original split normal with its own local surface. This
    # keeps smooth metal round and preserves the authored breaks at the seals.
    old = before[indices]
    new = positions[indices]
    old_area = np.cross(old[:, 1]-old[:, 0], old[:, 2]-old[:, 0])
    new_area = np.cross(new[:, 1]-new[:, 0], new[:, 2]-new[:, 0])
    normal = data[:, :, 3:6]
    keys = np.concatenate((old, normal[indices]), axis=2).reshape(-1, 6)
    _, groups = np.unique(np.round(keys, 4), axis=0, return_inverse=True)
    groups = groups.ravel()
    vectors = []
    for areas in (old_area, new_area):
        sums = np.zeros((groups.max()+1, 3))
        np.add.at(sums, groups, np.repeat(areas, 3, axis=0))
        vectors.append(unit(sums[groups]))
    a, b = vectors
    v = np.cross(a, b)
    n = normal[indices].reshape(-1, 3)
    dot = np.sum(a*b, axis=1)[:, None]
    out = n + np.cross(v,n) + np.cross(v,np.cross(v,n))/np.maximum(1.+dot,1.e-8)
    out[dot[:,0] < -.999] = b[dot[:,0] < -.999]
    normal[indices] = unit(out).reshape(-1,3,3)


def main():
    mesh, spec, uv, _ = source.old.door.load_mesh(BASE, source.KEY, np.zeros(3))
    data = np.array(mesh.faces)
    before = data[:, :, :3].copy()
    points, inv = np.unique(before.reshape(-1,3), axis=0, return_inverse=True)
    ids = inv.reshape(-1,3)
    updated = points.copy()
    lookup = KDTree(len(points))
    for i, p in enumerate(points):
        lookup.insert(Vector(p), i)
    lookup.balance()
    def lookup_id(p):
        _, i, distance = lookup.find(Vector(p))
        if distance > .003:
            raise ValueError(('Section does not match mounted FBX',distance))
        return i

    stock = lip.parts()
    overlay(stock, source.old.HERE)
    stock[source.KEY] = before[:10882]
    tree = source.old.geom.tre(list(stock.values()))
    sections = np.load(EVIDENCE/'K01Rim864/review/sections.npz')
    grid, arc = sections['after'], sections['arc']
    q = np.minimum(arc,arc[-1]-arc)
    foot_gaps = []
    cheek_gaps = []
    for row in np.flatnonzero(q<24.):
        alpha = transition(1.-q[row]/24.)
        targets = [.30,.40,.48,.54,.57,.60,.58,.54,.50,.45,.39,.30]
        for j, target in enumerate(targets):
            idx = lookup_id(grid[row,j])
            p = points[idx]
            hit, _, _, distance = tree.find_nearest(Vector(p))
            updated[idx] = p + max(0.,distance-target)*alpha*unit(np.array(hit)-p)
            if q[row]<.001:
                foot_gaps.append([round(distance,3),round(tree.find_nearest(Vector(updated[idx]))[3],3)])

    # Keep the already fair cheek edge in place. Set only its folded underside
    # on the supporting cheek so the return cannot appear as a raised wedge.
    n = len(grid)-1
    first = len(ids)-48-4*n
    outer_ids = [lookup_id(x) for x in grid[:,0]]
    for i in np.flatnonzero((q>118.) & (q<193.)):
        prev_quad = set(ids[first+2*i-2:first+2*i].ravel())
        next_quad = set(ids[first+2*i:first+2*i+2].ravel())
        lower, = (prev_quad & next_quad)-{outer_ids[i]}
        top = points[outer_ids[i]]
        hit, _, _, _ = tree.find_nearest(Vector(top))
        p = np.array(hit)
        inner = p-.24*unit(top-p)
        alpha = transition((q[i]-118.)/19.)*transition((193.-q[i])/20.)
        updated[lower] += alpha*(inner-points[lower])
        cheek_gaps.append([round(tree.find_nearest(Vector(points[lower]))[3],3),
                           round(tree.find_nearest(Vector(updated[lower]))[3],3)])

    # Each cut face has a measured top and an older buried underside. Pair the
    # shared underside vertices across adjoining quads and tuck each under its
    # own top station. The side strips share the first and last vertices.
    for side, row in enumerate((0,len(grid)-1)):
        start = len(ids)-48+24*side
        tops = [lookup_id(x) for x in grid[row]]
        quads = [set(ids[start+2*j:start+2*j+2].ravel()) for j in range(12)]
        for j in range(1,12):
            lower, = (quads[j-1] & quads[j]) - {tops[j]}
            top = updated[tops[j]]
            original = points[tops[j]]
            hit, n, _, _ = tree.find_nearest(Vector(original))
            direction = unit(original-np.array(hit))
            updated[lower] = top - .75*direction

    # The two existing glazing bars are slightly asymmetric; fit each end to
    # its own rigid sill and preserve their upper ends and glass opening.
    rigid = source.old.geom.tre([stock[name] for name in
        ('part_02462','part_01838','part_01839','part_02460','part_02463')])
    mullions = []
    for start, end in ((2838,3384),(6506,7056)):
        local = np.unique(ids[start:end])
        pts = points[local]
        assert 777.<pts[:,0].min()<778. and abs(pts[:,0].max()-904.)<.01
        face_axis = unit(np.array([.57,np.sign(pts[0,1])*.22,.79]))
        shifts = []
        for idx in local[pts[:,0]>892.]:
            p = points[idx]
            hit = rigid.ray_cast(Vector(p+16.*face_axis),Vector(-face_axis),35.)[0]
            if hit is None:
                continue
            gap = (p-np.array(hit))@face_axis
            shift = transition((p[0]-892.)/12.)*np.clip(gap-.33,0.,2.7)
            updated[idx] -= shift*face_axis
            shifts.append(shift)
        mullions.append(float(max(shifts,default=0.)))

    positions = updated[ids]
    changed = np.linalg.norm(positions-before,axis=2).max(axis=1)>.0001
    affected_vertices = np.unique(ids[changed])
    smooth_faces = np.flatnonzero(np.isin(ids,affected_vertices).any(axis=1))
    rebuild_normals(data,before,positions,smooth_faces)
    data[:, :, :3] = positions
    mesh.faces = list(data)
    io = source.old.io
    io.HERE = HERE
    io.ORIGINS[source.KEY] = np.zeros(3)
    io.ASSET = spec['asset'].rsplit('/Meshes/',1)[0]
    row = io.register(source.KEY,mesh,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=[0,0,0]))
    assert row['sectionTriangles']==spec['sectionTriangles']
    check = dict(reference=spec['sha256'],trianglesMoved=int(changed.sum()),totalTriangles=len(ids),
                 cheekOuterEdgeHeld=True,footBeforeAfterCm=foot_gaps,cheekBackingOffsetsBeforeAfterCm=cheek_gaps,
                 mullionMaxSeatTravelCm=mullions)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={source.KEY:row},joints=check),indent=2),encoding='utf8')
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'joints.json').write_text(json.dumps(check,indent=2),encoding='utf8')
    print('Mating surfaces:',int(changed.sum()),mullions)

if __name__=='__main__':
    main()
