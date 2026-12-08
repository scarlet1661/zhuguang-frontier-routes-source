"""Project the released four swept hulls against the three selected island silhouettes."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from rock_group_sky import game, out, pack, raster, ue_basis, unpack, xyz


def swept_interval(eye, rays, start, end, half):
    travel = end - start
    forward = travel / np.linalg.norm(travel)
    right = np.cross([0., 0., 1.], forward)
    right /= np.linalg.norm(right)
    axes = np.array([forward, right, np.cross(forward, right)])
    # The hull never turns during one control. Its swept volume is one longer box.
    extents = half + [np.linalg.norm(travel)/2, 0., 0.]
    origin = (eye - (start+end)/2) @ axes.T
    local = rays @ axes.T
    fixed = np.abs(local) < 1e-12
    denom = np.where(fixed, 1., local)
    a, b = (-extents-origin)/denom, (extents-origin)/denom
    enter = np.maximum(0., np.where(fixed, -np.inf, np.minimum(a,b)).max(axis=-1))
    leave = np.where(fixed, np.inf, np.maximum(a,b)).min(axis=-1)
    valid = (enter <= leave) & ~np.any(fixed & (np.abs(origin)>extents),axis=-1)
    return np.where(valid, enter, np.inf), np.where(valid, leave, -np.inf)


def main():
    dest = out.parent/'Notch713/rock-group'
    controls = game.read(dest/'contact-constraints.json')
    cluster = game.read(pack.parent/'analysis-c00-cluster-p0/data/cluster.json')
    photo = Path(cluster['image']['path'])
    selected = dest/'selected-placement-720.png'
    assert game.digest(photo)==cluster['image']['sha256']
    assert game.digest(selected)==controls['selectedImageSHA']
    assert game.digest(Path(cluster['layout']['path']))==cluster['layout']['sha256']
    shot = cluster['camera']
    eye = xyz(shot['siteCameraCm'])
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = 640/np.tan(np.deg2rad(shot['fov']/2))
    box = (250, 40, 456, 174)
    left,top,right,bottom = box
    y,x = np.mgrid[top:bottom,left:right]+.5
    rays = basis[0]+(x-640)[...,None]/focal*basis[1]-(y-360)[...,None]/focal*basis[2]
    intervals = {}
    for name,c in controls['cases'].items():
        entry,exit = swept_interval(eye,rays,np.array(c['startSiteCm']),np.array(c['endSiteCm']),
                                    np.array(controls['hullHalfCm']))
        u,v = c['pixel720']
        start_depth = (np.array(c['startSiteCm'])-eye)@basis[0]
        end_depth = (np.array(c['endSiteCm'])-eye)@basis[0]
        assert entry[v-top,u-left] < start_depth < end_depth < exit[v-top,u-left]
        intervals[name]=(entry,exit)

    inputs = {k:Path(cluster[k]['path']) for k in ('nativeGeometry','c00Display')}
    for k,p in inputs.items():
        assert game.digest(p)==cluster[k]['sha256']
    native = {p['asset']:np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1,3)]
                                          for s in p['sections']])
              for p in game.read(inputs['nativeGeometry'])['parts']}
    current = np.full(x.shape,np.inf)
    depth_ranges={}
    for row in game.read(Path(cluster['layout']['path']))['instances']:
        axes = np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        if row.get('visualAsset'):
            assert row['id']=='C00' and row['visualAsset'].endswith('C00Notch')
            local=unpack(inputs['c00Display'])['tris'][:,:,[1,0,2]]
        else:
            local=native[row['asset']][:,:,[1,0,2]]*[-1,1,1]
        view=(local@axes*row['scale']+row['locationUeCm']-eye)@basis.T
        raster(current,view,focal,np.array([640,360]),np.array([left,top]))
        depth_ranges[row['id']]=(float(view[:,:,0].min()),float(view[:,:,0].max()))

    reference=Image.open(selected).convert('RGB').crop(box)
    binary=Image.fromarray((np.asarray(reference).max(axis=2)>5).astype('uint8'))
    overlay=np.array(reference)
    rows={}
    for iid,(px,py) in {'C00':(375,92),'C01':(295,76),'C09':(281,130)}.items():
        seed=(px-left,py-top)
        island=binary.copy()
        assert island.getpixel(seed)==1
        ImageDraw.floodfill(island,seed,2)
        mask=np.asarray(island)==2
        new=mask & ~np.isfinite(current)
        lo,hi=depth_ranges[iid]
        possible=np.zeros(x.shape,dtype=bool)
        by_path={}
        intersections=[]
        for name,(entry,exit) in intervals.items():
            overlaps=(entry<=hi)&(exit>=lo)
            by_path[name]=int(np.count_nonzero(new & overlaps))
            for v,u in np.argwhere(new & overlaps):
                intersections.append(dict(path=name,pixel720=[int(u)+left,int(v)+top],
                                          minCameraDepthM=round(max(entry[v,u],lo)/100,3),
                                          maxCameraDepthM=round(min(exit[v,u],hi)/100,3)))
            possible |= overlaps
        assert new.any()
        overlay[new & ~possible]=(71,208,177)
        overlay[new & possible]=(255,154,81)
        rows[iid]=dict(referenceComponentPx=int(mask.sum()),desiredOnCurrentSkyPx=int(new.sum()),
                       overlappingPathDepthPx=int((possible&new).sum()),byPath=by_path,intersections=intersections,
                       currentCameraDepthRangeM=[round(lo/100,2),round(hi/100,2)])
    board=Image.new('RGB',(reference.width*3+4,reference.height+18),'#151b20')
    for i,(label,img) in enumerate([('Current Shipping',Image.open(photo).convert('RGB').crop(box)),
                                    ('Selected layout',reference),('Proposed additions over sky',Image.fromarray(overlay))]):
        u=i*(reference.width+2)
        board.paste(img,(u,18))
        ImageDraw.Draw(board).text((u+3,2),label,fill='white')
    board.save(dest/'expansion-sweeps-720.png')
    game.write(dest/'expansion-sweeps.json',dict(referenceSHA=controls['selectedImageSHA'],
               currentScreenshotSHA=cluster['image']['sha256'],controlSHA=game.digest(dest/'contact-constraints.json'),
               crop720=box,rows=rows,measure='4-connected selected RGB max >5; existing sky = no current belt rock on pixel-centre ray. '
               'Tested against the full swept oriented hull along all four released segments within the original camera-depth range of each rock. '
               'Orange = depth may overlap a sweep. Teal = no overlap in that depth range for that pixel-centre ray. '
               'Pixel rays do not certify intervening triangles, existing notch faces, other rocks or the full approach route.'))
    print(rows)


if __name__=='__main__':
    main()
