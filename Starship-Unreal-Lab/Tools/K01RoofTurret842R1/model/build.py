"""One display-mesh replacement for K-01: the far cheek of the approved C arm."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842.model import build as stock
from model import split, norm

KEY = 'SM_K01Def_arm'
OLD = '7e8c4feeda482b1fea7e004f1446c8afa590e57c80d1ed8e9d85b57e83f904eb'


def far_shell_indices(mesh):
    """Follow only the connected shell at the far foot; the two axle ends stay."""
    triangles = np.asarray(mesh.faces)[:, :, :3]
    rounded = triangles.round(5)
    by_vertex = defaultdict(list)
    for idx, tri in enumerate(rounded):
        for pt in tri:
            by_vertex[tuple(pt)].append(idx)
    seed = np.flatnonzero((triangles[:, :, 1].max(1) < 0)
                          & (triangles[:, :, 2].min(1) < -11.1))[0]
    pending, found = [seed], {seed}
    while pending:
        for vertex in rounded[pending.pop()]:
            for idx in by_vertex[tuple(vertex)]:
                if idx not in found:
                    found.add(idx)
                    pending.append(idx)
    assert {mesh.slots[i] for i in found} == {stock.DARK}
    assert np.all(triangles[list(found), :, 1] <= -24.79)
    return found


def formed_cheek():
    # X/Z stamped outline. The top lug stays on the old axle. Offset its web
    # forward underneath the upper housing; the knee then turns down onto the
    # rotating cap, with a rectangular foot visible at the normal roof eye.
    curve = [(8*np.cos(a), 70+8*np.sin(a)) for a in np.linspace(np.pi/2, np.pi, 14)]
    outline = [(46.2,-11.15), (63.2,-11.15), (63.2,10.7),
               (62.,13.4), (59.6,16.4), (52.4,24.4),
               (50.8,26.6), (50.3,29.2), (50.3,66.3), (49.1,70.6),
               (45.5,74.2), (39.7,76.2), (8.,76.2), (4.,77.65), *curve,
               (-7.90,65.0), (-6.15,61.7), (-2.6,60.2), (30.4,59.3),
               (34.1,57.5), (35.2,54.5), (35.2,26.8), (35.7,23.6),
               (37.7,20.5), (45.1,9.15), (46.2,5.15)]
    flat = stock.Part()
    q = np.asarray(outline, float)
    edges = np.roll(q,-1,axis=0)-q
    winding = np.sign(np.sum(q[:,0]*edges[:,1]-q[:,1]*edges[:,0]))
    sides = [stock.xz(stock.inset(q,1.15),-24.8), stock.xz(q,-26.05),
             stock.xz(q,-30.35), stock.xz(stock.inset(q,1.45),-32.0)]
    # A vector from the centroid points into the solid at a re-entrant
    # corner. Use each directed edge to orient its side and both bevels.
    for a,b in zip(sides,sides[1:]):
        for i,(dx,dz) in enumerate(edges):
            j=(i+1)%len(q)
            outward=winding*np.array([dz,0.,-dx])
            flat.skin([a[i],a[j],b[j],b[i]],outward,stock.DARK)
    for row, sign in ((sides[0],1.),(sides[-1],-1.)):
        for ids in tessellate_polygon([[Vector(p) for p in row[:,[0,2]]]]):
            flat.skin(row[list(ids)], [0.,sign,0.], stock.DARK)
    # Lateral returns are necessary as well as the side elevation: the
    # camera's ray for the concept's foot meets the disk near Y=+1 cm.
    # Split triangles at the actual bend stations so no triangle shortcuts
    # the bends with a diagonal or departs from the pressed side surfaces.
    stations = [(-11.15,35.1),(10.7,35.1),(13.0,33.9),
                (24.4,3.6),(26.6,0.5),(29.2,0.0),(78.,0.0)]
    levels, shift = np.array(stations).T
    formed = stock.Part()
    for tri in flat.faces:
        pieces = [tri]
        for height in levels[1:-1]:
            clipped = []
            for piece in pieces:
                top, bottom = split(piece, np.array([0.,height]), np.array([1.,height]))
                for polygon in (top,bottom):
                    if polygon is not None and len(polygon) >= 3:
                        clipped.append(polygon)
            pieces = clipped
        for piece in pieces:
            pts = piece[:,:3].copy()
            offset = np.interp(pts[:,2], levels, shift)
            pts[:,1] += offset
            for j in range(1,len(pts)-1):
                tri_now = pts[[0,j,j+1]]
                cross = np.cross(tri_now[1]-tri_now[0],tri_now[2]-tri_now[0])
                if np.linalg.norm(cross) > 1e-5:
                    formed.skin(tri_now,norm(cross),stock.DARK)
    return formed


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    original = json.loads((stock.HERE/'manifest.json').read_bytes())['parts'][KEY]
    assert original['sha256'] == sha256((stock.HERE/original['fbx']).read_bytes()).hexdigest() == OLD
    mesh = stock.arm()
    removed = far_shell_indices(mesh)
    assert len(mesh.faces) == original['triangles']
    revised = stock.Part()
    for i, (tri, material) in enumerate(zip(mesh.faces,mesh.slots,strict=True)):
        if i not in removed:
            revised.faces.append(tri)
            revised.slots.append(material)
    cheek = formed_cheek()
    revised.faces += cheek.faces
    revised.slots += cheek.slots
    counts = Counter(revised.slots)
    slots = original['slots']
    revised.slots = [slots.index(s) for s in revised.slots]
    dest = HERE / original['fbx']
    row = stock.export_surface(KEY,revised,np.zeros(3),slots,['UVMap','UV1'],dest)
    fbx = stock.source.batch_models(dest,{KEY})[KEY]
    local = fbx['V']*[100.,-100.,100.]
    witnesses = [local[(local@d).argmax()].round(6).tolist()
                 for d in ([-.7,.5,.68],[.9,-.67,.38],[-.21,-.43,-.78])]
    row = dict(original,**row,sectionTriangles=dict(counts),orientationWitnessesLocalCm=witnesses)
    assert len(stock.source.triangles(fbx)) == row['triangles'] and fbx['slots']==slots
    manifest = dict(parts={KEY:row},baselineArmSHA256=OLD,removedFarCheekTriangles=len(removed),
                    newFarCheekTriangles=len(cheek.faces),retainedTriangles=len(mesh.faces)-len(removed),
                    units='UE component-local centimetres')
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(row['sha256'], row['triangles'], flush=True)


if __name__ == '__main__':
    main()
