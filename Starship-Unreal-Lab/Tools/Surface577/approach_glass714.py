"""Locate reflected belt-rock silhouettes on the K01 panes using the installed near-approach pose."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from mine_glass_self713 import L, hull_hits, read, ref, ship_geometry, ue_basis, visible_reflections, write, xyz

sys.path.insert(0, str(L/'Tools/RockStation613'))
from left_face699 import unpack

evidence = L/'Automation/Evidence'
out = evidence/'Cluster714/glass'


def environment():
    family = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
    source = read(family/'analysis-c00-cluster-p0/data/cluster.json')['nativeGeometry']
    native_path = Path(source['path'])
    assert ref(native_path)['sha256'] == source['sha256']
    native = {p['asset']: np.concatenate([np.asarray(s['vertices'])[np.asarray(s['indices']).reshape(-1,3)]
              for s in p['sections']]) for p in read(native_path)['parts']}
    layout = L/'Content/World428/Data/environment571.json'
    assert ref(layout)['sha256'] == read(evidence/'Cluster714/normal/layout-delta.json')['releaseSHA']
    private = read(evidence/'Notch713/rock-group/isolated/uv3/admission.json')['assets']
    scene = {}
    sources = [ref(layout),ref(native_path)]
    for row in read(layout)['instances']:
        key = row['id']
        if row.get('visualAsset'):
            entry = private[key]
            src = Path(entry['fbx'])
            assert row['visualAsset'] == entry['asset'] and ref(src)['sha256'] == entry['sha256']
            sources.append(ref(src))
            local = unpack(src)['tris'][..., [1,0,2]]
        else:
            local = native[row['asset']][..., [1,0,2]]*[-1,1,1]
        axes = np.array([row[k+'AxisUe'] for k in 'xyz'])
        scene[key] = local@axes*row['scale'] + row['locationUeCm']
    main = evidence/'Foreground660/SM_MineRock_Foreground.fbx'
    assert ref(main)['sha256'] == read(evidence/'Foreground660/reopen.json')['fbxSHA']
    sources.append(ref(main))
    scene['mother'] = unpack(main)['tris'][..., [1,0,2]]
    gallery = read(evidence/'Mouth624/admission.json')
    mesh = Path(gallery['fbx'])
    assert ref(mesh)['sha256'] == read(evidence/'Mouth624/reopen.json')['fbxSHA']
    sources.append(ref(mesh))
    scene['gallery'] = unpack(mesh)['tris'][..., [1,0,2]]
    v = scene['gallery']
    assert np.allclose([v.min((0,1)),v.max((0,1))],gallery['siteBoundsCm'],atol=.04)
    return np.concatenate(list(scene.values())),np.repeat(list(scene),[len(t) for t in scene.values()]),sources


def main():
    out.mkdir(exist_ok=True)
    panes,hull,ship_ids,_ = ship_geometry()
    rocks,rock_ids,sources = environment()
    assembly = L/'Content/World428/Data/assembly.json'
    pieces = [r for r in read(assembly)['pieces'] if r['site']=='belt_mine'
              and r['id'] not in ('belt_mine/foundation574/rock00','belt_mine/north-wall624')]
    for row in pieces:
        if 'boundsUeCm' in row:
            continue
        assert row['id'] in ('belt_mine/pad577/baseN','belt_mine/pad577/baseS')
        folder = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-pad-supports-p0-r1'
        mesh = folder/'fbx'/(row['asset'].split('/')[-1]+'.fbx')
        xyz_local = unpack(mesh)['tris'][..., [1,0,2]]
        axes = np.array([row[k+'AxisUe'] for k in 'xyz'])
        placed = xyz_local@axes*row['scale']+row['locationUeCm']
        row['boundsUeCm'] = [placed.min((0,1)),placed.max((0,1))]
        sources.append(ref(mesh))
    sources.append(ref(assembly))
    views = {}
    for h in (720,1080):
        folder = evidence/f'Cluster714/normal/shipping/{h}'
        for state in ('approach-near','berth-wide'):
            views[f'{state}-{h}'] = measure(folder,state,panes,hull,ship_ids,rocks,rock_ids,pieces)
    write(out/'paths.json',dict(views=views, geometry=sources,scope=
        'Ideal two-sided mirror rays at visible source pane pixel centres. Includes ship exterior, '
        'mother rock, north gallery and 61 environment rocks. Remaining station objects use assembly bounds only. '
        'Glass material response, rendered luminance and roughness excluded. Amber = rock; blue = clear; '
        'pink = ship. Station bounds reported separately.'))
    for key,view in views.items(): print(key,view['counts'],view['possibleStationBounds'])


def measure(folder,state,panes,hull,ship_ids,rocks,rock_ids,pieces):
    filename = state+'.png'
    shot,photo,box,y,x,points,mirror,panes_hit = visible_reflections(folder,filename,panes,hull)
    location,rotation,scale = map(xyz,shot['siteRoot'].split('|'))
    assert np.allclose(scale,1)
    site = ue_basis(rotation).T
    # Independent pose readback protects against a transposed root rotation.
    assert np.allclose((xyz(shot['camera'])-location)@site,xyz(shot['siteCameraCm']),atol=.08,rtol=0)
    origins,directions = (points-location)@site, mirror@site
    rock_d, ids = hull_hits(origins, directions, rocks, rock_ids)
    ship_d,_ = hull_hits(points,mirror,hull,ship_ids)
    parallel = np.abs(directions)<1e-12
    divisor = np.where(parallel,1.,directions)
    possible = {}
    for row in pieces:
        lo,hi = np.array(row['boundsUeCm'])
        a,b = (lo-origins)/divisor,(hi-origins)/divisor
        enter = np.maximum(0,np.where(parallel,-np.inf,np.minimum(a,b)).max(1))
        leave = np.where(parallel,np.inf,np.maximum(a,b)).min(1)
        outside = (parallel & ((origins<lo)|(origins>hi))).any(1)
        n = np.count_nonzero(~outside & (leave>=enter) & (enter<np.minimum(rock_d,ship_d)))
        if n: possible[row['id']] = int(n)
    ids[ship_d < rock_d] = 'self'
    ids[ids==''] = 'clear'
    image = photo.copy()
    image[y,x] = [58,102,132]
    hit = (ids!='clear') & (ids!='self')
    image[y[hit],x[hit]] = [242,168,69]
    image[y[ids=='self'],x[ids=='self']] = [192,88,155]
    l,t,r,b = box
    crop = (l-9,t-9,r+9,b+9)
    original, overlay = [Image.fromarray(a).crop(crop) for a in (photo,image)]
    plate = Image.new('RGB',(original.width*2+2,original.height),'white')
    plate.paste(original); plate.paste(overlay,(original.width+2,0))
    plate.save(out/f'{state}-{folder.name}.png')
    return dict(frame=ref(folder/filename),camera=shot,possibleStationBounds=possible, counts={
        k:dict(Counter(ids[panes_hit==k]).most_common()) for k,_,*rest in panes})


if __name__ == '__main__':
    main()
