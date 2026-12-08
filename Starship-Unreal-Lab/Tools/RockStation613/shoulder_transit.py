"""Unmasked route views of the authored F1-F3 study, using the existing triangle cache."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
art = lab.parent / 'Starship-Interior/artifacts/gameplay-art'
sys.path.insert(0, str(art / 'ART-WORLD-11-belt-mine-worksite-v1/stopped-drift-depth-p0/source'))
import g1_scene as scene


def main(cache):
    folder = evidence / 'DriftCut719/right-wall/transit'
    folder.mkdir(parents=True, exist_ok=True)
    with np.load(cache, allow_pickle=False) as data:
        model = [data[name] for name in ('rock_mod', 'shoulder', 'rear')]
    inputs = json.loads((evidence / 'Bench706/north-wall710-review.json').read_bytes())['basis']
    stock = inputs['foundation574/rock00']
    original = scene.loadfbx(stock['file'], stock['sha256'])
    cameras = scene.cameras()
    far, near = [cameras[key] for key in ('approach-far', 'approach-near')]
    sun = np.array([.9254165784, -.1631759112, .3420201433])
    results = []
    for t in (0., .5, 1.):
        eye = (1-t)*far['eye'] + t*near['eye']
        u, _, vh = np.linalg.svd((1-t)*far['basis'] + t*near['basis'])
        cam = dict(eye=eye, basis=u@vh, fov=far['fov'])
        assert np.linalg.det(cam['basis']) > .9999
        depth, owner, face = scene.raster(cam, model)
        old_depth, _, _ = scene.raster(cam, [original])
        rear_alone, _, _ = scene.raster(cam, model[2:])
        hidden = (owner==1) & np.isfinite(rear_alone) & (depth < rear_alone-.01)
        record = dict(fraction=t, siteEyeM=eye.tolist(), basis=cam['basis'].tolist(),
                      fov=cam['fov'], visibleShoulderPx=int(np.sum(owner==1)),
                      visibleRearPx=int(np.sum(owner==2)), rearHiddenByShoulderPx=int(hidden.sum()),
                      newRockOverOldSkyPx=int(np.sum(np.isfinite(depth)&~np.isfinite(old_depth))),
                      newSkyOverOldRockPx=int(np.sum(~np.isfinite(depth)&np.isfinite(old_depth))))
        if t<1:
            rgb = np.full((720,1280), 10, dtype=np.uint8)
            for i,tris in enumerate(model):
                mask = owner==i
                normals = np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0])
                normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
                facing = ((eye-tris[:,0])*normals).sum(axis=1)
                normals[facing<0] *= -1
                tones = 46 + 143*np.maximum(0,normals@sun)
                rgb[mask] = tones[face[mask]]
            Image.fromarray(rgb).save(folder/f'clay-{round(t*100)}.png')
        results.append(record)
    report = dict(sourceCacheSHA=hashlib.sha256(cache.read_bytes()).hexdigest(), sourceRockSHA=stock['sha256'],
                  basis='CPU mesh projection, two-sided flat diffuse, no image mask or feather; mother rock and its two new pieces only. Midpoint eye and orientation are interpolated between Shipping cameras.', views=results)
    (folder/'projection.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps(results))


if __name__=='__main__':
    main(Path(sys.argv[1]))
