"""Measure the MAIN624 quarry patch in each recorded camera before repeating captures.

Background Blender, no renderer. Counts are pixel centres on scene geometry,
before the ship and HUD. Only an inward cut with its perimeter locked is covered.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import read, write, sha, xyz, ue_basis

base = lab/'Automation/Evidence/Mouth624'
out = base/'workface-study'
scope = read(base/'workface-source.json')
spec = read(Path(scope['geometry']['path']))
contract = read(lab/'Docs/ArtContracts/ART-WORLD-14-berth-workface-main624.json')
assert sha(Path(scope['geometry']['path'])) == scope['geometry']['sha256']
assert sha(base/'workface-source.json') == contract['faceSelection']['sha256']
target = np.array([row['faceInClearBlockout'] for row in scope['faces']])
vertices = np.array(spec['vertices'])
faces = np.array(spec['faces'])
cloud = vertices[faces[target]].reshape(-1,3)
with np.load(spec['siteFile']) as site:
    solids = [site[name] for name in site if name != 'foundation574/rock00']
solids.append(np.load(base.parent/'Rim621/candidate-rim.npy'))
solid_verts = np.concatenate(solids).reshape(-1,3)
indices = np.arange(len(solid_verts)).reshape(-1,3)
solid = BVHTree.FromPolygons(solid_verts.tolist(),indices.tolist(),all_triangles=True)
wall = BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)
selected = set(target)
rows = []
visual = read(base/'visual-decision.json')['reviewedImages']
for height in (720,1080):
    folder = base/'terminal/shipping'/str(height)
    width = height*16//9
    for camera in read(folder/'phase-108.json')['presentationMetrics']['samples']:
        frame = folder/camera['file']
        assert sha(frame) == visual[str(frame)]
        forward,right,up = ue_basis(xyz(camera['rotation'])) @ ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
        eye = xyz(camera['siteCameraCm'])/100
        q = cloud-eye
        axis = q@forward
        assert axis.min()>0, 'Patch crosses the camera near plane'
        f = width/2/np.tan(np.deg2rad(camera['fov'])/2)
        px = width/2+f*(q@right)/axis
        py = height/2-f*(q@up)/axis
        left,top = max(0,int(np.floor(px.min()))),max(0,int(np.floor(py.min())))
        end,bottom = min(width,int(np.ceil(px.max()))),min(height,int(np.ceil(py.max())))
        mask = np.zeros((height,width),bool)
        blocked = 0
        origin = Vector(eye)
        for y in range(top,bottom):
            vertical = forward-(y+.5-height/2)*up/f
            for x in range(left,end):
                ray = Vector(vertical+(x+.5-width/2)*right/f).normalized()
                _,_,idx,d = wall.ray_cast(origin,ray)
                if idx in selected:
                    if solid.ray_cast(origin,ray,max(0.,d-.0001))[2] is None:
                        mask[y,x] = True
                    else:
                        blocked += 1
        if frame.stem=='berth-wide' and height==720:
            a,b,c,d = scope['roi720']
            exact = np.load(out/'visible-cut-mask.npy')[b:d,a:c]>0
            # Selection came from a three-pixel grid. There may be visible slivers
            # of other cut triangles between its samples.
            assert not (mask[b:d,a:c] & ~exact).any()
            assert mask[b:d,a:c].sum() >= .99*exact.sum()
        yp,xp = np.nonzero(mask)
        rect = [int(xp.min()),int(yp.min()),int(xp.max()+1),int(yp.max()+1)] if xp.size else None
        np.savez_compressed(out/f'{frame.stem}-{height}-footprint.npz',mask=mask)
        rows.append(dict(frame=frame.stem,height=height,visible=int(xp.size),bounds=rect,
            obscuredAfterFirstWallHit=blocked,sourceSha=sha(frame)))
write(out/'camera-footprints.json',dict(sourceFaces=len(target),views=rows,
    scope='Potentially affected pixel centres on the current rock for an inward cut. Omits HUD, cockpit and post-processing; not a candidate comparison.'))
print(rows)
