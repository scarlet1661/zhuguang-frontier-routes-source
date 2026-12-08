"""Fit a seated hull sightline inside the photographed opening, plus intact-rock controls."""
from pathlib import Path
import numpy as np
from notch669_compare import game, out, pack, unpack, xyz, ue_basis, mask


def swept_box(triangles,start,end,half):
    """Earliest overlap of a translating oriented box with any triangle (continuous SAT)."""
    start,end=np.asarray(start),np.asarray(end)
    forward=end-start
    length=np.linalg.norm(forward)
    forward=forward/length
    right=np.cross([0.,0.,1.],forward)
    right/=np.linalg.norm(right)
    basis=np.array([forward,right,np.cross(forward,right)])
    local=(triangles-start)@basis.T
    edges=np.roll(local,-1,axis=1)-local
    xyz_axes=np.broadcast_to(np.eye(3),(len(local),3,3))
    normals=np.cross(edges[:,0],edges[:,1])[:,None,:]
    cross=np.cross(edges[:,:,None,:],np.eye(3)[None,None,:,:]).reshape(len(local),9,3)
    axes=np.concatenate([xyz_axes,normals,cross],axis=1)
    magnitudes=np.linalg.norm(axes,axis=2,keepdims=True)
    axes=axes/np.where(magnitudes>1e-12,magnitudes,1.)
    projected=np.einsum('nvc,nac->nva',local,axes)
    radius=np.abs(axes)@half
    lo=projected.min(axis=1)-radius
    hi=projected.max(axis=1)+radius
    velocity=axes[:,:,0]
    stationary=np.abs(velocity)<1e-10
    valid=np.all(~stationary|((lo<=0)&(hi>=0)),axis=1)
    v=np.where(stationary,1.,velocity)
    entry=np.maximum(0,np.where(stationary,-np.inf,np.minimum(lo/v,hi/v)).max(axis=1))
    exit=np.minimum(length,np.where(stationary,np.inf,np.maximum(lo/v,hi/v)).min(axis=1))
    hit=valid&(entry<=exit)
    if hit.any():
        return round(float(entry[hit].min())/100,4)
    return None


def prepare():
    assets = game.read(out/'admission.json')
    report = game.read(pack/'data/build-report.json')
    row, = (r for r in game.read(out/'environment-candidate.json')['instances'] if r['id']=='C00')
    shot, = (s for s in game.read(out/'terminal/shipping/720/phase-108.json')['presentationMetrics']['samples']
             if s['file']=='approach-far.png')
    box = (395,25,450,78)
    stock=unpack(game.lab.parent/report['source']['path'])
    candidate=unpack(Path(assets['fbx']))
    old,_ = mask(stock,row,shot,720,box)
    new,_ = mask(candidate,row,shot,720,box)
    opened = old & ~new
    # Find the pixel furthest inside the opening. Break ties near column 422.
    cells = np.argwhere(opened)
    others = np.argwhere(~opened)
    gap = np.min(np.sum((cells[:,None]-others[None,:])**2,axis=2),axis=1)
    peak = cells[gap==gap.max()]
    y,x = peak[np.argmin(abs(peak[:,1]+box[0]-422))]+[box[1],box[0]]
    basis = ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye = xyz(shot['siteCameraCm'])
    focal = 640/np.tan(np.radians(shot['fov']/2))
    centre = np.array(row['locationUeCm'])
    def segment(u,v):
        direction = basis[0]+(u+.5-640)/focal*basis[1]-(v+.5-360)/focal*basis[2]
        direction /= np.linalg.norm(direction)
        mid = (centre-eye)@direction
        return [(eye+(mid+d)*direction).tolist() for d in (-50000,50000)]
    assert old[y-box[1],x-box[0]] and not new[y-box[1],x-box[0]]
    assert old[y+12-box[1],x-box[0]] and new[y+12-box[1],x-box[0]]
    result = dict(sourceImage=shot['file'],pixel720=[int(x),int(y)],originalSkyMarginPx=float(np.sqrt(gap.max())),
                  boxCentrePathsSiteCm={'throughSky':segment(x,y),'adjacentRim':segment(x,y+12)})
    dest=out/'manual-clearance'
    dest.mkdir(exist_ok=True)
    game.write(dest/'paths.json',result)
    metrics=game.read(out/'terminal/shipping/720/phase-108.json')['presentationMetrics']
    half=(xyz(metrics['hullMax'])-xyz(metrics['hullMin']))/2
    # A plane perpendicular to travel is reached one half-length before the centre ray.
    plane=np.array([[[1000.,-500,-500],[1000.,500,-500],[1000.,0,500]]])
    assert swept_box(plane,[0,0,0],[2000,0,0],[100,80,30])==9
    assert swept_box(plane,[0,1000,0],[2000,1000,0],[100,80,30]) is None
    rotation=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
    predicted={}
    for role,m in [('old',stock),('visible',candidate)]:
        triangles=m['tris'][...,[1,0,2]]@rotation*row['scale']+centre
        predicted[role]={name:swept_box(triangles,a,b,half) for name,(a,b) in result['boxCentrePathsSiteCm'].items()}
    game.write(dest/'mesh-sweep.json',dict(hullHalfCm=half.tolist(),firstContactAlongCentrePathM=predicted,
              scope='Source triangles, continuously translated fixed-orientation box, no other rocks.'))
    print(result,predicted)


if __name__=='__main__':
    prepare()
