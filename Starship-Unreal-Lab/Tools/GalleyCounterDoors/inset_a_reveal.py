"""Reduce the closed A doors' reveals on their existing carcass, in ship centimetres."""
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from GalleyCounterDoors import inset_a as a
from GalleyCounterDoors.doors_c import export_meshes
from forms import MIRROR

OUT = a.OUT / 'narrow-reveal'
MODEL = OUT / 'K01-Galley-Inset-A-Narrow.blend'
GAP = .20
OUTER_EXTENSION = a.EDGE_GAP - GAP
CENTRE_EXTENSION = (a.LEAVES[1][2] - a.LEAVES[0][3] - GAP) / 2
MEETING_RADIUS = .30


def outline(x0, x1, inset, splits):
    left_leaf = x0 == a.LEAVES[0][2]
    lo = x0 - (OUTER_EXTENSION if left_leaf else CENTRE_EXTENSION)
    hi = x1 + (CENTRE_EXTENSION if left_leaf else OUTER_EXTENSION)
    bounds = (lo+inset, hi-inset, a.Z0-OUTER_EXTENSION+inset, a.Z1+OUTER_EXTENSION-inset)
    # The two outside corners follow the metal rebate. The two meeting corners
    # take a smaller bend so the centre line ends cleanly against the top and sill.
    outer = a.sample_outline(*bounds, 1.15+OUTER_EXTENSION-inset, splits)
    inner = a.sample_outline(*bounds, MEETING_RADIUS-inset, splits)
    mid = (x0+x1)/2
    return [inside if (outside[0]>mid)==left_leaf else outside
            for outside,inside in zip(outer,inner,strict=True)]


def metal_tree(obj, inverse):
    verts = [inverse @ vert.co for vert in obj.data.vertices]
    return BVHTree.FromPolygons(verts, [poly.vertices[:] for poly in obj.data.polygons])


def gap_at(origin, direction, first, second):
    direction = Vector(direction)
    spans = [tree.ray_cast(Vector(origin), way, 4.)[3]
             for tree,way in ((first,-direction),(second,direction))]
    assert None not in spans, (origin,spans)
    return round(10 * sum(spans), 3)


def reveals(body, left, right, top):
    y = -a.JAMB + .8
    along, up = (1,0,0), (0,0,1)
    centre = (a.LEAVES[0][3] + a.LEAVES[1][2]) / 2
    out = {'centre_mm':[gap_at((centre,y,z),along,left,right) for z in (28.,55.,80.)]}
    outer = [gap_at((-136.26,y,55.),along,body,left), gap_at((8.26,y,55.),along,right,body)]
    for x,leaf in ((-99.,left),(-35.,right)):
        outer += [gap_at((x,y,a.Z0-.26),up,body,leaf), gap_at((x,y,a.Z1+.26),up,leaf,body)]
    out['perimeter_mm'] = outer
    out['centre_width_0_3mm_from_top_mm'] = gap_at((centre,y,top-.03),along,left,right)
    return out


def build():
    baseline = json.loads((a.OUT/'geometry.json').read_bytes())
    assert hashlib.sha256(a.MODEL.read_bytes()).hexdigest() == baseline['blendSha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.MODEL))
    bpy.context.preferences.filepaths.save_version = 0
    body = bpy.data.objects['part_00162']
    def front_y(z):
        return a.trace(body,(-138.,-150.,z),(0,-1,0))[1]
    pitch = math.atan((front_y(80.)-front_y(28.))/52.)
    fit = (Matrix.Translation((0,-front_y(55.),55.)) @ Matrix.Rotation(pitch,4,'X')
           @ Matrix.Translation((0,a.JAMB,-55.)))
    inverse = fit.inverted()
    cabinet = metal_tree(body,inverse)
    old_leaves = [metal_tree(bpy.data.objects[key],inverse) for key,*_ in a.LEAVES]
    before = reveals(cabinet,*old_leaves,a.Z1)
    objects, assets, hinge_clearances = {}, {}, {}
    for key,_,x0,x1 in a.LEAVES:
        old = bpy.data.objects[key]
        old_bores = sorted(tuple(round(v,3) for v in point.co) for point in old.data.vertices
                           if abs(point.co.x-(x1-4.5)) < .29)
        obj = a.door(key+'_narrow',x0,x1,perimeter=outline,face_edge=(.10,.04))
        # Against the cabinet side (left leaf) or the other closed leaf (right),
        # bound every vertex over 0..90 degrees about the existing concealed pin.
        pin_x, pin_y = x0+a.PIN_INSET, -(a.LAND-a.PIN_DEPTH)
        stop = x0-a.EDGE_GAP if key==a.DRY else a.LEAVES[0][3]+CENTRE_EXTENSION
        limit = float('inf')
        for vertex in obj.data.vertices:
            dx,dy = vertex.co.x-pin_x, vertex.co.y-pin_y
            lateral = -math.hypot(dx,dy) if dx<=0 and dy<=0 else min(dx,dy)
            limit = min(limit,pin_x+lateral-stop)
        assert limit > .04, (key,limit)
        hinge_clearances[key] = round(10*limit,3)
        obj.data.transform(fit)
        obj.data.update()
        bores = sorted(tuple(round(v,3) for v in point.co) for point in obj.data.vertices
                       if abs(point.co.x-(x1-4.5)) < .29)
        assert len(bores) == len(old_bores) >= 96
        assert np.allclose(bores,old_bores,rtol=0,atol=.0011), key
        bpy.data.objects.remove(old,do_unlink=True)
        obj.name = obj.data.name = key
        objects[key] = obj
        spec = baseline['assets'][key].copy()
        obj.data.calc_loop_triangles()
        tris = obj.data.loop_triangles
        assert len(obj.data.uv_layers)==spec['uvChannels'] and min(t.area for t in tris)>1e-9
        assert [m.name for m in obj.data.materials]==spec['slots']
        xyz = np.array([v.co[:] for v in obj.data.vertices])*MIRROR-np.array(spec['pivot'])
        spec.update(triangles=len(tris),bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
        assets[key] = spec
    after = reveals(cabinet,*(metal_tree(obj,inverse) for obj in objects.values()),a.Z1+OUTER_EXTENSION)
    assert all(abs(v-4)<.02 for v in before['centre_mm'])
    assert all(abs(v-3.6)<.02 for v in before['perimeter_mm'])
    assert all(abs(v-2)<.02 for v in after['centre_mm']+after['perimeter_mm'])
    assert after['centre_width_0_3mm_from_top_mm'] < before['centre_width_0_3mm_from_top_mm']*.4
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL))
    (OUT/'fit.json').write_text(json.dumps(dict(before=before,after=after,
        hinge_side_clearance_mm=hinge_clearances,corner_radius_mm=MEETING_RADIUS*10),indent=2),encoding='utf8')
    folder=OUT/'fbx'
    folder.mkdir(exist_ok=True)
    export_meshes(folder,objects,assets)
    (OUT/'geometry.json').write_text(json.dumps(dict(assets=assets,
        blendSha256=hashlib.sha256(MODEL.read_bytes()).hexdigest()),indent=2),encoding='utf8')
    print('Closed gap and hinge checks',before,after,hinge_clearances,flush=True)


if __name__ == '__main__':
    build()
