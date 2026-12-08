"""Map the lower-right foreground of the existing 734 m photograph back to site triangles."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parent
sys.path[:0] = [str(folder),str(folder.parent/'Foundation574')]
from transfer659_sight import evidence, read, site
from check_views import xyz, ue_basis

out = evidence/'Foreground660'
out.mkdir(exist_ok=True)
photo_folder = evidence/'BerthContact641/terminal/shipping/720'
shot = next(s for s in read(photo_folder/'phase-108.json')['presentationMetrics']['samples']
            if s['file']=='approach-near.png')
photo = photo_folder/shot['file']
photo_hash = hashlib.sha256(photo.read_bytes()).hexdigest()
assert photo_hash==read(photo_folder/'originals.json')[photo.name]
scene, bridge_lo, bridge_hi = site()
keys = list(scene)
tri = np.concatenate(list(scene.values()))
starts = np.cumsum([0]+[len(scene[k]) for k in keys])
points = tri.reshape(-1,3)
tree = BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)
eye = xyz(shot['siteCameraCm'])/100
axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
focal = 640/np.tan(np.deg2rad(shot['fov']/2))
# Exclude the ship above and the berth display below; retain the adjoining side of the rock.
x0,x1,y0,y1 = 605,1120,492,698
faces = np.full((y1-y0,x1-x0),-1,int)
max_depth = 0
for y in range(y0,y1):
    for x in range(x0,x1):
        if y>=609 and x<=835:
            continue
        ray = axes[0]+((x+.5-640)*axes[1]-(y+.5-360)*axes[2])/focal
        point,normal,face,depth = tree.ray_cast(Vector(eye),Vector(ray).normalized())
        if face is not None:
            # The new south bridge is outside this interval along X.
            assert min(point.x,eye[0])>bridge_hi[0] or min(point.y,eye[1])>bridge_hi[1]
            faces[y-y0,x-x0]=face
            max_depth=max(max_depth,depth)
np.savez_compressed(out/'near-faces.npz',faces=faces,tri=tri[np.unique(faces[faces>=0])],
                    ids=np.unique(faces[faces>=0]),starts=starts,keys=keys,roi=[x0,x1,y0,y1])
v,c=np.unique(faces[faces>=0],return_counts=True)
owners={}
for face,n in zip(v,c):
    owner=keys[np.searchsorted(starts,face,side='right')-1]
    owners[owner]=owners.get(owner,0)+int(n)
print(owners,'largest depth',round(max_depth,2))
(out/'source.json').write_text(json.dumps(dict(photo=str(photo),photoSHA=photo_hash,shot=shot,
    surfaces=owners,scope='Nearest two-sided source triangles, HUD and ship excluded from sampled foreground.'),ensure_ascii=False,indent=2),encoding='utf8')
