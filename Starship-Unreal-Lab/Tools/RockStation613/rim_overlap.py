"""Project the frozen rim and the cleared working wall on the same station-space rays."""
import json
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
ev = lab/'Automation/Evidence'
out = ev/'Rim621'
load = lambda path: json.loads(path.read_bytes())
spec = load(ev/'Transfer622/clear/blockout.json')
record = load(out/'admission.json')
changes = load(Path(record['fbx']).parents[1]/'data/changed-faces.json')
roi = {'left':(533,130,623,177),'right':(750,113,891,186)}


def tree(tris):
    vertices,indices = np.unique(tris.reshape(-1,3), axis=0, return_inverse=True)
    return BVHTree.FromPolygons(vertices.tolist(),indices.reshape(-1,3).tolist(),all_triangles=True)


with np.load(spec['siteFile']) as site:
    key = 'foundation574/rock00'
    before = tree(site[key])
    fixed = tree(np.concatenate([site[name] for name in site if name!=key]))
after = tree(np.load(out/'candidate-rim.npy'))
wall = tree(np.asarray(spec['vertices'])[spec['faces']])
changed = {i for group in changes['byKind'].values() for i in group['ordinals']}
changed.update(changes['neighbourTrianglesNormalsOnly']['ordinals'])
changed.update(range(14272,14336))
camera = spec['cameras']['approach-far']
eye = Vector(camera['eye'])
forward,right,up = np.asarray(camera['basis'])
focal = 640/np.tan(np.deg2rad(camera['fov']/2))


def ray(x,y):
    return Vector(forward+(x+.5-640)*right/focal-(y+.5-360)*up/focal).normalized()


def hit(mesh, direction):
    _,_,ordinal,distance = mesh.ray_cast(eye,direction)
    return ordinal, float('inf') if distance is None else distance


probes = load(ev/'Approach619/rim/samples.json')['triangles']
for point, expected in probes.items():
    x,y = map(int,point.split(','))
    face,_ = hit(before,ray(x,y))
    assert face==expected['index'], (point,face,expected['index'])

# A face changed in the FBX does not guarantee a visible shading difference.
# This map measures only which candidate faces the camera can still see.
mask = np.zeros((720,1280),np.uint8)
counts = {}
for key,(x0,y0,x1,y1) in roi.items():
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            direction = ray(x,y)
            face,z = hit(after,direction)
            if face not in changed or hit(fixed,direction)[1]<z:
                continue
            mask[y,x] = 2 if hit(wall,direction)[1]<z else 1
    region=mask[y0:y1+1,x0:x1+1]
    counts[key] = dict(visible=int((region==1).sum()),coveredByNewWall=int((region==2).sum()))
np.savez_compressed(out/'rim-wall-coverage.npz',mask=mask)
(out/'rim-wall-coverage.json').write_text(json.dumps(dict(source=record['fbxSHA'],view=camera,rois=roi,
    validatedOriginalPixels=len(probes),counts=counts,meaning='Nearest face at the pixel centre, including normal-only edits. No shading or postprocessing.'),indent=2),'utf8')
