"""Measure a C02 inward cut at native pixel centres against the approved P2 silhouette."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from cluster713_native import game, family, base, out
from rock_group_sky import raster, selected_gaps, xyz, ue_basis, unpack
from notch680_paths import swept_box

root=out/'uv2'
folder=out/'shoulder'
box=(240,0,480,200)


def contact_witness(old, new, neighbours, delta, polygon, eye, basis, focal, half):
    """Find a hull approach that would distinguish a stale C02 query at the edited face."""
    region = Image.new('1', (box[2]-box[0], box[3]-box[1]))
    ImageDraw.Draw(region).polygon([(x-box[0], y-box[1]) for x,y in polygon], fill=1)
    scores = np.where(np.asarray(region), np.abs(delta), 0.)
    half = np.asarray(half)
    margin = np.linalg.norm(half)
    bounds = {k:(v.min((0,1)),v.max((0,1))) for k,v in neighbours.items()}
    best = None
    while scores.max() > .01:
        y,x = np.unravel_index(scores.argmax(),scores.shape)
        # Adjacent rays hit nearly the same patch with a ship-sized box.
        scores[max(0,y-3):y+4,max(0,x-3):x+4] = 0
        px,py = int(x+box[0]),int(y+box[1])
        vec = basis[0]+(px+.5-640)/focal*basis[1]-(py+.5-360)/focal*basis[2]
        vec /= np.linalg.norm(vec)
        depths = (np.concatenate((old,new)).reshape(-1,3)-eye)@vec
        a = eye + vec*(depths.min()-2*margin)
        b = eye + vec*(depths.max()+2*margin)
        previous,following = [swept_box(v,a,b,half) for v in (old,new)]
        if previous is None or following is None or min(previous,following)<=0:
            continue
        difference = abs(previous-following)
        if best and difference <= best['separationM']:
            continue
        lo,hi = np.minimum(a,b)-margin,np.maximum(a,b)+margin
        earliest = min((t for k,(mn,mx) in bounds.items() if (mx>=lo).all() and (mn<=hi).all()
                        if (t:=swept_box(neighbours[k],a,b,half)) is not None),default=None)
        if earliest is not None and earliest<=max(previous,following):
            continue
        best = dict(pixel720=[px,py],startSiteCm=a.tolist(),endSiteCm=b.tolist(),
                    baselineContactM=previous,newContactM=following,
                    separationM=difference,nextOtherRockM=earliest)
    return best


def prepare(candidate, contact_control=False):
    folder.mkdir(exist_ok=True)
    src=game.read(root/'admission.json')['assets']
    table=game.read(root/'environment-candidate.json')['instances']
    obs=game.read(root/'shipping/720/captures.json')
    shot=next(s for s in obs['samples'] if s['file']=='approach-far.png')
    assert game.digest(root/'shipping/720'/shot['file'])==obs['images'][shot['file']]
    hand=game.read(family/'analysis-c00-cluster-p0/data/cluster.json')
    geo=Path(hand['nativeGeometry']['path'])
    assert game.digest(geo)==hand['nativeGeometry']['sha256']
    originals={p['asset']:np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1,3)]
                                         for s in p['sections']])
               for p in game.read(geo)['parts']}
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye=xyz(shot['siteCameraCm'])
    focal=640/np.tan(np.radians(shot['fov']/2))
    centre=np.array([640,360])
    offset=np.array(box[:2])
    def placed(local,row):
        axes=np.array([row[k+'AxisUe'] for k in 'xyz'])
        return local@axes*row['scale']+row['locationUeCm']
    def depth(site):
        z=np.full((box[3]-box[1],box[2]-box[0]),np.inf)
        raster(z,(site-eye)@basis.T,focal,centre,offset)
        return z
    other=np.full((box[3]-box[1],box[2]-box[0]),np.inf)
    row02=next(r for r in table if r['id']=='C02')
    neighbours={}
    for row in table:
        k=row['id']
        if k in src:
            record=src[k]
            f=Path(record['fbx'])
            assert game.digest(f)==record['sha256']
            local=unpack(f)['tris'][...,[1,0,2]]
        else:
            local=originals[row['asset']][...,[1,0,2]]*[-1,1,1]
        points=placed(local,row)
        z=depth(points)
        if k=='C02':
            before=z
            before_points=points
        else:
            neighbours[k]=points
            np.minimum(other,z,out=other)
    reference=base/'rock-group/selected-placement-720.png'
    assert game.digest(reference)==game.read(base/'rock-group/contact-constraints.json')['selectedImageSHA']
    gaps=selected_gaps(np.array(Image.open(reference).convert('RGB')))
    def masks(z):
        own=z<other
        sky=~np.isfinite(np.minimum(other,z))
        return own,sky
    own,sky=masks(before)
    def sky_count(mask,gap):
        return sum(bool(mask[y-box[1],x-box[0]]) for x,y in gap)
    result=dict(controlPhoto=obs['images'][shot['file']],approvedC02=src['C02']['sha256'],
                crop720=box,rows=len(table),visibleC02Pixels=int(own.sum()),
                skyOnSelectedGaps=[sky_count(sky,g) for g in gaps],sampledGapPixels=list(map(len,gaps)),
                scope='Pixel-centre triangle projection of 61 environment instances; no AA, scene lighting or HUD.')
    if candidate or contact_control:
        if contact_control:
            # Deliberately substitute the published shared shape on this row only.
            site=before_points
            before_points=placed(originals[row02['asset']][...,[1,0,2]]*[-1,1,1],row02)
            before=depth(before_points)
            own,sky=masks(before)
        else:
            site=placed(unpack(candidate)['tris'][...,[1,0,2]],row02)
        view=(site-eye)@basis.T
        assert (view[...,0]>0).all()
        xy=centre+view[...,1:]*[focal,-focal]/view[...,0,None]
        assert (xy.min(axis=(0,1))>=offset).all() and (xy.max(axis=(0,1))<=box[2:]).all()
        new=depth(site)
        own_new,sky_new=masks(new)
        shared=own&own_new
        recession=(new[shared]-before[shared])/100
        limits=game.read(base/'rock-group/contact-constraints.json')
        result.update(candidate=src['C02']['sha256'] if contact_control else game.digest(candidate),c02OnlySilhouetteChangedPx=int(
            np.count_nonzero(np.isfinite(before)!=np.isfinite(new))),skyChangedPx=int((sky!=sky_new).sum()),
            layerOwnershipChangedPx=int((own!=own_new).sum()),gapSkyFlips=[sky_count(sky!=sky_new,g) for g in gaps],
            visibleRecessionRangeM=[float(recession.min()),float(recession.max())],
            c02FirstContactM={key:swept_box(site,c['startSiteCm'],c['endSiteCm'],limits['hullHalfCm'])
                              for key,c in limits['cases'].items()})
        delta=np.zeros_like(before)
        delta[shared]=new[shared]-before[shared]
        probe=game.read(root/'bright-face-scope.json')
        assert probe['photoSHA']==result['controlPhoto']
        result['faceApproach']=contact_witness(before_points,site,neighbours,delta,probe['pixelCentreProbe720'],
                                               eye,basis,focal,limits['hullHalfCm'])
        if contact_control:
            result['substitution']=dict(old=row02['asset'],new=src['C02']['asset'],
                                        purpose='Deliberately stale source geometry, CPU hull sweep. Other 60 environment rocks screened.')
    game.write(folder/('stale-query-control.json' if contact_control else 'candidate-geometry.json' if candidate else 'control-geometry.json'),result)
    print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs=p.add_mutually_exclusive_group()
    inputs.add_argument('--candidate',type=Path)
    inputs.add_argument('--contact-control',action='store_true')
    args=p.parse_args()
    prepare(args.candidate,args.contact_control)
