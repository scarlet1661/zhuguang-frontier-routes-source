"""Identify first visible final FBX groups in the actual boarding camera rays."""
import json
from pathlib import Path

import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'Automation/Evidence/K01Roof839/review'


def projected_groups(tree,hull_start,ranges,sample,fbx_sha):
    """The assembly tree contains the cumulative ship, with its hull as the last mesh."""
    names = list(ranges)
    labels = np.full(max(v['firstTriangle']+v['triangles'] for v in ranges.values()),-1,dtype=np.int16)
    for i,(name,block) in enumerate(ranges.items()):
        first = block['firstTriangle']
        labels[first:first+block['triangles']] = i
    vector = lambda s:[float(axis.split('=')[1]) for axis in s.split()]
    eye = Vector(vector(sample['camera']))
    pitch,yaw,roll = np.deg2rad(vector(sample['rotation']))
    assert abs(roll)<.001
    f = np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    r = np.array([-np.sin(yaw),np.cos(yaw),0.])
    u = np.cross(f,r)
    focal = 960./np.tan(np.radians(sample['fov']/2.))
    box = (690,370,1350,513)
    mask = np.full((box[3]-box[1],box[2]-box[0]),-1,dtype=np.int16)
    dx = (np.arange(box[0],box[2])+.5-960)/focal
    for y in range(box[1],box[3]):
        directions = f[None,:]+dx[:,None]*r-((y+.5-540)/focal)*u
        for ix,ray in enumerate(directions):
            loc,_,idx,_ = tree.ray_cast(eye,Vector(ray))
            if idx is not None and hull_start<=idx<hull_start+len(labels) and loc.y>0:
                mask[y-box[1],ix] = labels[idx-hull_start]
    hits = {}
    for i,name in enumerate(names):
        ys,xs = np.where(mask==i)
        hits[name] = dict(firstHitPixels=len(xs),bounds=([int(xs.min()+box[0]),int(ys.min()+box[1]),
                          int(xs.max()+box[0]),int(ys.max()+box[1])] if len(xs) else None))
    OUT.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(OUT/'boarding-groups.npz',mask=mask,origin=box[:2],names=names)
    (OUT/'boarding-groups.json').write_text(json.dumps(dict(camera=sample['camera'],resolution=[1920,1080],fbxSHA256=fbx_sha,
        scope='All assembled ship meshes in the source geometry guide; first hit on the starboard side',
        groups=hits),indent=2),encoding='utf-8')
    return hits
