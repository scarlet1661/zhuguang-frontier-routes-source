"""Find equipment surfaces in both unmodified MAIN624 player frames, at 720p."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / 'Tools/Foundation574'))
from check_views import ue_basis, xyz

ev = lab / 'Automation/Evidence'
photos = ev / 'Mouth624/terminal/shipping/720'
out = ev / 'Equipment630'
out.mkdir(exist_ok=True)
def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert digest(lab / 'Content/World428/Data/assembly.json') == read(ev / 'Mouth624/desktop-installation.json')['installedAssemblySHA']
spec = read(ev / 'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as file:
    scene = {key: file[key] for key in file}
scene['foundation574/rock00'] = np.load(ev / 'Rim621/candidate-rim.npy')
scene['northWall'] = np.asarray(spec['vertices'])[spec['faces']]
scene['berth'][:, :, 2] = -1.655
owners = np.repeat(list(scene), [len(tris) for tris in scene.values()])
tri = np.concatenate(list(scene.values())).reshape(-1, 3)
world = BVHTree.FromPolygons(tri.tolist(), np.arange(len(tri)).reshape(-1, 3).tolist(), all_triangles=True)
cameras = {}
for cam in read(photos / 'phase-108.json')['presentationMetrics']['samples']:
    assert digest(photos / cam['file']) == read(photos / 'originals.json')[cam['file']]
    cameras[Path(cam['file']).stem] = (xyz(cam['siteCameraCm']) / 100,
        ue_basis(xyz(cam['rotation'])) @ ue_basis(xyz(cam['siteRoot'].split('|')[1])).T,
        640 / np.tan(np.deg2rad(cam['fov'] / 2)))

# Survey from the nearer approach, where the equipment is small. The two ROIs
# omit the ship, HUD and empty floor. Reproject each world-space hit into berth.
near, orient, focal = cameras['approach-near']
berth, rot, zoom = cameras['berth-wide']
seen, both = Counter(), Counter()
points = []
for y in range(56, 199, 2):
    for x in range(450, 1095, 2):
        ray = Vector(orient[0] + ((x + .5 - 640)*orient[1] - (y + .5 - 360)*orient[2])/focal).normalized()
        hit, normal, face, distance = world.ray_cast(Vector(near), ray)
        if face is None:
            continue
        key = str(owners[face])
        if not (key.isdecimal() or key.startswith('reuse')):
            continue
        seen[key] += 1
        delta = np.asarray(hit) - berth
        c = rot @ delta
        if c[0] <= 0:
            continue
        u, v = np.array([640, 360]) + [zoom*c[1]/c[0], -zoom*c[2]/c[0]]
        if not (0 <= u < 1280 and 72 <= v < 610) or (530 <= u <= 770 and 313 <= v <= 407):
            continue
        if world.ray_cast(Vector(berth), Vector(delta).normalized(), np.linalg.norm(delta) - .01)[2] is not None:
            continue
        both[key] += 1
        points.append([key, x, y, round(u, 1), round(v, 1)])
report = dict(nearSampleStridePx=2, nearROI=[450,56,1094,198], berthUsable=[0,72,1279,609],
    berthShipExcluded=[530,313,770,407], nearHits=seen, sameSurfaceVisibleInBerth=both,
    photoSHA={k:digest(photos / (k+'.png')) for k in ('approach-near','berth-wide')},
    limitation='Geometry sample counts in selected image regions. No material, lighting or player readability measurement.')
(out / 'survey.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
(out / 'points.json').write_text(json.dumps(points,separators=(',',':')), encoding='utf-8')
print(both.most_common(10))
