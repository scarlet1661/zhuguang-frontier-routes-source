"""Test all new overhead pieces against their actual neighbours in the combined cabin."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
sys.path.insert(0, str(Path(__file__).parent))
from fixture1064_probe import bvh, world

zone = Path(bpy.data.filepath).parent
meta = json.loads((zone/'changes.json').read_bytes())
rows = {r['object']: r for r in meta['changes']}
add = {n for n in rows if n.startswith('H24 | Alcove ')}
assert len(add) == 23
retired = set(meta['retire'])
meshes = {}
for o in bpy.context.scene.objects:
    stock = o.name.partition(' | ')[0]
    if o.type != 'MESH' or (o.name not in rows and not stock.startswith('part_')) or stock in retired:
        continue
    corners = [o.matrix_world @ Vector(v) for v in o.bound_box]
    lo, hi = ([f(v[i] for v in corners) for i in range(3)] for f in (min,max))
    meshes[o.name] = (lo, hi)
trees = {}
coords = {}
def tree(k):
    if k not in trees:
        trees[k] = bvh(bpy.data.objects[k])
        coords[k] = world(bpy.data.objects[k])
    return trees[k]
def triangle(name, index):
    mesh = bpy.data.objects[name].data
    return [coords[name][i] for i in mesh.loop_triangles[index].vertices]
def signed_range(points, plane):
    axis = (plane[1]-plane[0]).cross(plane[2]-plane[0]).normalized()
    values = [(v-plane[0]).dot(axis) for v in points]
    return min(values), max(values)
overlaps = []
tested = 0
for a in sorted(add):
    l,h = meshes[a]
    for b,(lo,hi) in meshes.items():
        if a == b or b in add and b < a:
            continue
        if any(h[i] + .0001 < lo[i] or hi[i] + .0001 < l[i] for i in range(3)):
            continue
        tested += 1
        hits = tree(a).overlap(tree(b))
        if hits:
            crossings = 0
            points = []
            for ia,ib in hits:
                ta,tb = triangle(a,ia),triangle(b,ib)
                limits = (signed_range(ta,tb),signed_range(tb,ta))
                if all(low < -.001 and high > .001 for low,high in limits):
                    crossings += 1
                    for tri, other in ((ta,tb),(tb,ta)):
                        for i,start in enumerate(tri):
                            direction = tri[(i+1)%3]-start
                            pt = intersect_ray_tri(*other, direction.normalized(), start)
                            if pt is not None and (pt-start).length<=direction.length+.0001:
                                points.append((pt.x,-pt.y,pt.z))
            bounds = [[round(fn(v[i] for v in points),4) for i in range(3)] for fn in (min,max)] if points else []
            overlaps.append(dict(a=a,b=b,pairs=len(hits),crossingPlanePairs=crossings,crossingBoundsShipCm=bounds))
out = dict(model=meta['modelSHA256'], testedPairs=tested, contacts=overlaps,
           lowestCm=min(min(p.z for p in world(bpy.data.objects[a])) for a in add))
(zone/'alcove-contact-audit.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print('minimum Z',out['lowestCm'],'tested',tested,'contacts',len(overlaps))
print('contacts with retained structure',[(r['a'],r['b'],r['pairs']) for r in overlaps if r['b'] not in add])
