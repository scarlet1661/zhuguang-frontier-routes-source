"""Image-only study. One skewed fracture tapering into the existing rock."""
import json

import numpy as np
from PIL import Image

from right_wall_control import control_surfaces, evidence, scene


def fracture_depth(points):
    x,y,z = points.T
    u, h = -y-210, z-100
    # Curved joint strike with two changes of dip. The toe dies into the same rock.
    strike = .36*h + .14*np.abs(h+4) - .27*np.abs(h-19) + 8
    side = u-strike + 1.6*np.sin((h+.18*u)/10)
    inside = np.clip((11-side)/15,0,1)
    along = np.maximum(0,1-((h-.27*u-3)/71)**2)
    inner = np.clip((u+59+.18*h)/29,0,1)
    inner = inner*inner*(3-2*inner)
    exposure = np.clip((x-188)/88,0,1)
    breakage = 4*np.sin((h+.5*u)/15) + 2.7*np.cos((u-.7*h)/9)
    return inside*inner*along**1.35*exposure*(48+breakage+.12*h)


def reshape(mesh):
    # Subdivide only the bounded front wall for the projection. Equal subdivision
    # along contacting edges; vertices outside the fracture retain their positions.
    lo,hi = mesh.min(1),mesh.max(1)
    # Include all possible support of fracture_depth(), even with long crossing faces.
    selected = (hi[:,0]>188)&(hi[:,1]>-310)&(lo[:,1]<-115)&(hi[:,2]>-5)&(lo[:,2]<205)
    part = mesh[selected]
    weights = []
    steps=12
    for i in range(steps):
        for j in range(steps-i):
            weights.append([(i,j),(i+1,j),(i,j+1)])
            if i+j+1<steps:
                weights.append([(i+1,j),(i+1,j+1),(i,j+1)])
    w=np.array(weights)/steps
    pieces=(part[:,None,None,0]+w[None,:,:,0,None]*(part[:,None,None,1]-part[:,None,None,0])
            +w[None,:,:,1,None]*(part[:,None,None,2]-part[:,None,None,0]))
    shifts=fracture_depth(pieces.reshape(-1,3)).reshape(pieces.shape[:-1])
    moving=(shifts>0).any(axis=(1,2))
    pieces[:,:,:,0]-=shifts
    return np.concatenate([mesh[~selected],part[~moving],pieces[moving].reshape(-1,3,3)]),float(shifts.max())


def study(cam, mesh):
    depth,owner,face = scene.raster(cam,[mesh])
    n = np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
    n /= np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True))
    n[((cam['eye']-mesh[:,0])*n).sum(axis=1)<0] *= -1
    tones = 46+143*np.maximum(0,n@np.array([.9254165784,-.1631759112,.3420201433]))
    shade=np.full(depth.shape,10,dtype=np.uint8)
    shade[owner==0]=tones[face[owner==0]]
    return shade,depth


def main():
    stock,common,current,restored,_ = control_surfaces()
    root = evidence/'DriftCut719/right-wall'
    folder = root/'shoulder-design'
    folder.mkdir(exist_ok=True)
    stations = json.loads((root/'transit/projection.json').read_bytes())['views']
    design,cut_depth = reshape(np.concatenate([common,restored]))
    report = dict(stockSHA=stock['sha256'],greatestRetreatAlongSiteXM=cut_depth,views={},
                  method='CPU composition, same site-space fracture in all views. One receding wall, oblique joint and tapering ends. Flat diffuse clay, no cast shadows or original textures; no exported model.')
    for label,station in zip(('far','transit','near'),stations):
        cam = dict(eye=np.array(station['siteEyeM']),basis=np.array(station['basis']),fov=station['fov'])
        clay,depth = study(cam,design)
        before,old_depth = study(cam,np.concatenate([common,current]))
        changed = clay!=before
        sky_change = np.isfinite(depth)!=np.isfinite(old_depth)
        delta = np.zeros_like(depth)
        both = np.isfinite(depth)&np.isfinite(old_depth)
        delta[both] = depth[both]-old_depth[both]
        ys,xs=np.where(changed)
        report['views'][label]=dict(changedPixels=len(xs),skyChanged=int(sky_change.sum()),maxDeeperAlongRayM=float(delta.max()),
            box=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None)
        if label!='near':
            for tag,img in [('installed',before),('design',clay)]:
                Image.fromarray(img).save(folder/f'{label}-{tag}.png')
    (folder/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(report['views'])


if __name__ == '__main__':
    main()
