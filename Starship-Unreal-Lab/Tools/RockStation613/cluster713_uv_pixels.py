"""Read the P2/P3 Shipping pair at the pixels actually owned by each foreground fragment."""
from pathlib import Path
import numpy as np
from PIL import Image
from cluster713_native import family, game, out
from rock_group_sky import raster, xyz, ue_basis, unpack


def measure(height):
    trial=out/'uv3'
    shot_dir=trial/'shipping'/str(height)
    obs=game.read(shot_dir/'captures.json')
    shot=next(s for s in obs['samples'] if s['file']=='approach-far.png')
    control=out/'uv2/shipping'/str(height)
    baseline=next(s for s in game.read(control/'captures.json')['samples'] if s['file']==shot['file'])
    assert all(shot[k]==baseline[k] for k in ('rotation','siteRoot','siteCameraCm','fov','exposure'))
    def pixels(folder):
        file=folder/shot['file']
        assert game.digest(file)==game.read(folder/'captures.json')['images'][shot['file']]
        with Image.open(file) as im:
            return np.array(im.convert('RGB'),dtype=np.int16)
    left,top,right,bottom=[v*height//720 for v in (240,0,480,200)]
    change=np.abs(pixels(shot_dir)-pixels(control))[top:bottom,left:right].max(axis=2)
    parts=game.read(family/'analysis-c00-cluster-p0/data/cluster.json')['nativeGeometry']
    file=Path(parts['path'])
    assert game.digest(file)==parts['sha256']
    native={p['asset']:np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1,3)]
                                     for s in p['sections']]) for p in game.read(file)['parts']}
    assets=game.read(trial/'admission.json')['assets']
    table=game.read(trial/'environment-candidate.json')['instances']
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye=xyz(shot['siteCameraCm'])
    centre=np.array([height*8/9,height/2])
    focal=centre[0]/np.tan(np.deg2rad(shot['fov']/2))
    z=np.full(change.shape,np.inf)
    owner=np.full(change.shape,-1)
    for i,row in enumerate(table):
        k=row['id']
        if k in assets:
            f=Path(assets[k]['fbx'])
            assert game.digest(f)==assets[k]['sha256']
            local=unpack(f)['tris'][...,[1,0,2]]
        else:
            local=native[row['asset']][...,[1,0,2]]*[-1,1,1]
        axes=np.array([row[a+'AxisUe'] for a in 'xyz'])
        tri=local@axes*row['scale']+row['locationUeCm']
        old=z.copy()
        raster(z,(tri-eye)@basis.T,focal,centre,np.array([left,top]))
        owner[z<old]=i
    results={}
    for i,row in enumerate(table):
        if row['id'] not in assets:
            continue
        vals=change[owner==i]
        if not vals.size:
            results[row['id']]=dict(visible=0)
            continue
        results[row['id']]=dict(visible=int(vals.size),medianMaxChannelDelta=float(np.median(vals)),
                                changedOver12=int(np.count_nonzero(vals>12)))
    return results


if __name__=='__main__':
    values={h:measure(h) for h in (720,1080)}
    game.write(out/'uv3/fragment-deltas.json',dict(projectedPixelCentres=values,
               scope='Observed P2 vs P3 photo differences on geometrically visible fragments; rendering noise and antialiasing included.'))
    print(values)
