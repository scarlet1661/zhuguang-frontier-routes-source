"""Screen the normal docked orbit for a view of the mine's two loading ends."""
from itertools import product
from pathlib import Path
import hashlib
import json

import numpy as np

from left_face699 import evidence, mine_rows, read, site, ue_basis, xyz
from workface_inbound693 import sight


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = evidence / 'RockFront703'
    base = evidence / 'Access698/normal/shipping/720/mine'
    shot, = [s for s in read(base/'captures.json')['samples'] if s['file']=='berth-wide.png']
    fov, half_width, half_height = shot['fov'], 640, 360
    focal = half_width / np.tan(np.deg2rad(fov/2))
    eye = xyz(shot['siteCameraCm']) / 100
    initial_forward = ue_basis(xyz(shot['rotation']))[0]
    center = eye + initial_forward*160
    np.testing.assert_allclose(center,[0,0,1],atol=.01)
    assert shot['siteRoot'].split('|')[0]=='0.000000,0.000000,0.000000'
    scene, _, _ = site()
    reference = read(evidence/'Boulder019/inbound-sight.json')
    targets = np.array(list(reference['targetSiteM'].values()))
    assert list(reference['targetSiteM'])==['cut','receiver','crusher']

    # Do not assume an empty, free camera. A real player changes direction and
    # radius while still looking at the vessel. Drop off-screen samples first.
    samples = []
    for radius, pitch, yaw in product([22,43,80,120,160],range(0,71,5),range(-180,180,3)):
        basis = ue_basis([pitch,yaw,0])
        position = center + radius*basis[0]
        forward, right, up = -basis[0], -basis[1], basis[2]
        directions = targets-position
        depth = directions@forward
        if min(depth)<=0:
            continue
        x = half_width + focal*(directions@right)/depth
        y = half_height - focal*(directions@up)/depth
        if np.all((x>=0)&(x<1280)&(y>=0)&(y<720)):
            samples.append((radius,pitch,yaw,position,x,y))

    positions = np.array([s[3] for s in samples])
    blockers = {}
    # In the current ordinary assembly the installed 000,001,002 and rock cut
    # are the same as in the existing distance-matched sight-line analysis.
    authority = mine_rows('Access698')
    for key in ('000','001','002','004'):
        assert authority['belt_mine/'+key]==mine_rows('Foreground665')['belt_mine/'+key]
    for index, key in enumerate(reference['targetSiteM']):
        blockers[key] = sight(scene,targets[index],positions)
    clear = np.array([[blockers[k][i] is None for k in blockers] for i in range(len(samples))],bool).reshape(-1,3)
    n_clear = clear.sum(axis=1)
    examples = []
    for i in np.flatnonzero(n_clear==3)[:12]:
        radius,pitch,yaw,pos,x,y=samples[i]
        examples.append(dict(distanceM=radius,elevation=pitch,azimuth=yaw,eye=pos.tolist(),x=x.tolist(),y=y.tolist()))
    record = dict(photoSHA=file_hash(base/'berth-wide.png'),pointsSiteM=reference['targetSiteM'],
                  cameraModel='WayfarerCharacter::ZoomOrbit, ApplyLookDelta and UpdateOrbit; stable manually rotated docked K01 orbit, FOV 52',
                  grid=dict(radiusM=[22,43,80,120,160],pitchDeg=[0,70,5],yawDeg=[-180,177,3]),
                  total=5*15*120,allInFrame=len(samples),rayVisibleWithinFramed=dict(zip(blockers,map(int,clear.sum(axis=0)))),
                  clearThree=int(np.sum(n_clear==3)),examples=examples,
                  limits='Sampled above-deck viewpoints and centre rays only. No camera sweep, player hull, HUD or later added site geometry in occlusion; optimistic screen, not playtest.')
    (out/'berth-manual-sight.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(record['total'],len(samples),record['rayVisibleWithinFramed'],record['clearThree'])


if __name__=='__main__':
    main()
