"""Hand off real cameras plus projections of existing hub geometry in their site frame."""
from itertools import product
from pathlib import Path
import re

import numpy as np
from PIL import Image

from diagnose import L, read, ref, write


def projected_bounds(row, bounds, size):
    # Clip the box edges at the eye. Rectangles enclose projections; they include occluded pixels.
    width,height=size
    vertices=np.array(list(product(*zip(*bounds))))
    axes=np.array([row[k] for k in ('frontInSite','rightInSite','upInSite')])
    assert np.allclose(axes@axes.T,np.eye(3),atol=1.e-4)
    camera=(vertices-np.array(row['eyeInSiteCm']))@axes.T
    clipped=list(camera[camera[:,0]>=1])
    for i,a in enumerate(camera):
        for axis in (1,2,4):
            j=i^axis
            if i>=j:
                continue
            b=camera[j]
            if (a[0]<1)!=(b[0]<1):
                clipped.append(a+(b-a)*((1-a[0])/(b[0]-a[0])))
    if not clipped:
        return None
    v=np.array(clipped)
    focal=width/(2*np.tan(np.deg2rad(row['fov']/2)))
    xy=v[:,1:]/v[:,0,None]*[focal,-focal]+[width/2,height/2]
    lo=np.maximum(xy.min(0),[0,0])
    hi=np.minimum(xy.max(0),size)
    if np.any(hi<=lo):
        return None
    return [np.floor(lo).astype(int).tolist(),np.ceil(hi).astype(int).tolist()]


def main():
    evidence=L/'Automation/Evidence'
    root=evidence/'Hub645'
    folder=root/'720'
    assert read(folder/'status.json')['passed']
    packaged=read(evidence/'BerthContact641/normal/packaged-world/review.json')['actual']
    table=Path(packaged['path'])
    assert ref(table)==packaged
    pieces={p['id']:p for p in read(table)['pieces']}
    folders=[folder]
    near=root/'local/720'
    if (near/'status.json').is_file() and read(near/'status.json')['passed']:
        folders.append(near)
    records=[(f,r) for f in folders for r in read(f/'phase-108.json')['presentationMetrics']['samples']]
    images=[]
    for source,row in records:
        photo=source/row['file']
        image=ref(photo)
        assert image['sha256']==read(source/'originals.json')[photo.name]
        with Image.open(photo) as im:
            size=im.size
        # Angular offset of the S0 mouth from the player's view, measured before screen clipping.
        toward=np.array([0,6000,0])-np.array(row['eyeInSiteCm'])
        ahead=toward@row['frontInSite']
        across=toward@row['rightInSite']
        images.append(dict(**row,original=image,size=size,take='local' if source==near else 'first',
            s0HorizontalBearingDeg=round(float(np.rad2deg(np.arctan2(across,ahead))),2),projectedBoxPx={
            key:projected_bounds(row,pieces[key]['boundsUeCm'],size) for key in ('outer_hub/005','outer_hub/006')}))
    hull_log=evidence/'BerthContact641/native/20261118-184048/full-client.log'
    raw=hull_log.read_bytes().decode('utf-8',errors='replace')
    rows=set(re.findall(r'SURFACE_HULL min=X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+) max=X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)',raw))
    assert len(rows)==1,rows
    k01=np.array(list(rows.pop()),dtype=float).reshape(2,3)/100
    installed=L/'Content/Vessels/C03/bindings.json'
    c03=np.asarray(read(installed)['scene']['outerSkin']['vertices'],dtype=float)/100
    footprint=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-LAYOUT-634-port-berths/candidate-yard-markings-p0/data/c03-footprint.json'
    plan=read(footprint)
    assert plan['source']['sha256']==ref(installed)['sha256']
    order=('seat-800.png','seat-300.png','seat-95.png','berth-seat.png','berth-orbit-toward-hall.png')
    images.sort(key=lambda item:order.index(item['file']))
    write(root/'views-for-claude.json',dict(testOnly=True,base=read(root/'inputs.json')['base'],assembly=packaged,
        siteFrame='UE centimetres in the installed outer_hub root. X forward, Y starboard, Z up. Horizontal FOV in degrees.',
        photos=images,shipReferences=dict(k01=dict(extentM=(k01[1]-k01[0]).round(3).tolist(),source=ref(hull_log),
            scope='Native ground-clearance box of installed K01 visuals and enabled contacts; no bay operation assumed.'),
            c03=dict(skinExtentM=np.ptp(c03,axis=0).round(3).tolist(),source=ref(installed),operatingXY=plan['loadingExtentSiteM'],
            operatingSource=ref(footprint),scope='Skin alone excludes landing gear; XY operating extent includes open loading parts at their endpoints.')),
        scope='Isolated K01 last leg from silent_relay. Both takes use the same seed; each has its own clock. Normal seat/drag controls. S0 bearing uses site (0, 60, 0) m; positive angles are to camera right. Rectangles only enclose source bounds; visibility and occlusion must be judged on the originals. No new bay is present.'))
    for item in images:
        print(item['file'],round(item['rangeM'],1),item['projectedBoxPx'])


if __name__=='__main__':
    main()
