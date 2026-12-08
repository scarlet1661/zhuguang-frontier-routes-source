"""Select whole-hull controls before observing the isolated client, in original photograph coordinates."""
import numpy as np
from notch680_paths import swept_box
from notch669_compare import game, out, pack, unpack, xyz, ue_basis


def prepare():
    result=out/'contact-fit'
    old_paths=game.read(out/'manual-clearance/paths.json')
    geometry=game.read(pack/'data/build-report.json')
    row=next(r for r in game.read(out/'environment-candidate.json')['instances'] if r['id']=='C00')
    shot=next(s for s in game.read(out/'terminal/shipping/720/phase-108.json')['presentationMetrics']['samples'] if s['file']=='approach-far.png')
    eye=xyz(shot['siteCameraCm'])
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.radians(shot['fov']/2))
    centre=np.array(row['locationUeCm'])
    axes=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
    meshes=[game.lab.parent/geometry['source']['path'],game.read(out/'admission.json')['fbx']]
    tris=[unpack(p)['tris'][...,[1,0,2]]@axes*row['scale']+centre for p in meshes]
    half=np.array(game.read(out/'manual-clearance/mesh-sweep.json')['hullHalfCm'])
    x,y=old_paths['pixel720']
    def case(u,v):
        direction=basis[0]+(u+.5-640)/focal*basis[1]-(v+.5-360)/focal*basis[2]
        direction/=np.linalg.norm(direction)
        midpoint=eye+((centre-eye)@direction)*direction
        a,b=midpoint-50000*direction,midpoint+50000*direction
        old,new=[swept_box(t,a,b,half) for t in tris]
        return dict(pixel=[u,v],a=a.tolist(),b=b.tolist(),old=old,new=new)
    sky=case(x,y)
    assert sky['old'] is not None and sky['new'] is None
    def rim(u):
        for v in range(y,y+22):
            r=case(u,v)
            if r['new'] is not None and r['old'] is not None and abs(r['new']-r['old'])<.01:
                return r
        raise ValueError(('missing uncut rim',u))
    # Target a real changed back face, where a full hull can enter and must then stop.
    choices=(case(u,v) for v in range(y-2,y+14) for u in range(x-7,x+9))
    back=next(r for r in choices if r['old'] is not None and r['new'] is not None and r['new']-r['old']>10)
    result.mkdir(exist_ok=True)
    game.write(result/'cases.json',dict(throughSky=sky,leftWall=rim(x-14),rightWall=rim(x+12),backWall=back))

if __name__=='__main__':
    prepare()
